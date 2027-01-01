/*---------------------------------------------------------------------------*\
  =========                 |
  \\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\    /   O peration     |
    \\  /    A nd           | Copyright held by original author
     \\/     M anipulation  |
-------------------------------------------------------------------------------
License
    This file is part of OpenFOAM.

    OpenFOAM is free software: you can redistribute it and/or modify it
    under the terms of the GNU General Public License as published by
    the Free Software Foundation, either version 3 of the License, or
    (at your option) any later version.

    OpenFOAM is distributed in the hope that it will be useful, but WITHOUT
    ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or
    FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public License
    for more details.

    You should have received a copy of the GNU General Public License
    along with OpenFOAM.  If not, see <http://www.gnu.org/licenses/>.

\*---------------------------------------------------------------------------*/

#include "solidFluxLimiter.H"

#include "fvcFlux.H"
#include "surfaceInterpolate.H"
#include "upwind.H"
#include "slicedSurfaceFields.H"
#include "syncTools.H"
#include "profiling.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
namespace heterogeneousPyrolysisModels
{

// * * * * * * * * * * * * * Private Member Functions  * * * * * * * * * * * //

tmp<surfaceScalarField> SolidFluxLimiter::solidVolFlux() const
{
    tmp<surfaceScalarField> tSolidVolFlux
    (
        new surfaceScalarField
        (
            IOobject
            (
                "solidVolFlux",
                time_.timeName(),
                mesh_,
                IOobject::NO_READ,
                IOobject::NO_WRITE
            ),
            mesh_,
            dimensionedScalar("zero", dimVolume/dimTime, 0.0)
        )
    );

    if (advectSolidFields_ && prescribedFlux_)
    {
        tSolidVolFlux.ref() = *prescribedFlux_;
    }
    else if (advectSolidFields_)
    {
        tSolidVolFlux.ref() = mesh_.Sf() & fvc::interpolate(Us_, "Us");
    }

    return tSolidVolFlux;
}


void SolidFluxLimiter::accumulateFaceFlux
(
    const surfaceScalarField& phiSolid,
    const surfaceScalarField& phi,
    const surfaceScalarField& fluxScale,
    scalarField& sumOut,
    scalarField& sumIn
) const
{
    sumOut = 0.0;
    sumIn = 0.0;

    const labelUList& owner = mesh_.owner();
    const labelUList& neighbour = mesh_.neighbour();

    // The side comes from phiSolid, not phi: a round-off negative Ym* in
    // the donor must not turn into outflow from its receiver.
    forAll(phi, faceI)
    {
        const scalar faceFlux = fluxScale[faceI]*phi[faceI];

        if (phiSolid[faceI] > 0.0)
        {
            sumOut[owner[faceI]] += faceFlux;
            sumIn[neighbour[faceI]] += faceFlux;
        }
        else
        {
            sumIn[owner[faceI]] -= faceFlux;
            sumOut[neighbour[faceI]] -= faceFlux;
        }
    }

    forAll(phi.boundaryField(), patchI)
    {
        const fvsPatchScalarField& phiSolidP =
            phiSolid.boundaryField()[patchI];
        const fvsPatchScalarField& phiP = phi.boundaryField()[patchI];
        const fvsPatchScalarField& fluxScaleP = fluxScale.boundaryField()[patchI];
        const labelUList& faceCells = mesh_.boundary()[patchI].faceCells();

        forAll(phiP, i)
        {
            const scalar faceFlux = fluxScaleP[i]*phiP[i];

            if (phiSolidP[i] > 0.0)
            {
                sumOut[faceCells[i]] += faceFlux;
            }
            else
            {
                sumIn[faceCells[i]] -= faceFlux;
            }
        }
    }
}


void SolidFluxLimiter::solidFluxBudgets
(
    const surfaceScalarField& phiSolid,
    const PtrList<volScalarField>& YmAfterChemistry,
    PtrList<surfaceScalarField>& phiYm,
    PtrList<VolumeBudget>& volumes
) const
{
    const dimensionedScalar rhoSolidFloor
    (
        "rhoSolidFloor",
        dimDensity,
        SMALL
    );

    phiYm.setSize(Ym_.size());

    // The faces carry the mass chemistry leaves, as transport will.
    forAll(Ym_, i)
    {
        phiYm.set
        (
            i,
            fvc::flux(phiSolid, YmAfterChemistry[i], "div(phiSolid)").ptr()
        );
    }

    volScalarField totalYm(Ym_[0]);

    surfaceScalarField phiYmTotal(phiYm[0]);

    for (label i = 1; i < Ym_.size(); ++i)
    {
        totalYm += Ym_[i];
        phiYmTotal += phiYm[i];
    }

    const volScalarField alphaS(totalYm/max(rho_, rhoSolidFloor));

    // RRpor = -sum_i RRs_i/rho_i = d(porosity)/dt, so -RRpor is
    // d(alphaS)/dt: chemistry densifying a cell leaves it that much
    // less room for incoming flux.
    const volScalarField RRpor(chemistry_.RRpor(T_));

    // Arriving mass takes the specific volume of where it came from,
    // so it's interpolated upwind of the flux (exact if species share
    // a density, second-order otherwise).
    const surfaceScalarField phiSolidVol
    (
        phiYmTotal
       *upwind<scalar>(mesh_, phiSolid).interpolate
        (
            1.0/max(rho_, rhoSolidFloor)
        )
    );

    volumes.setSize(packing_.capped() ? 2 : 1);

    volumes.set
    (
        0,
        new VolumeBudget
        (
            "skeletal",
            solidState_.maxSkeletalVolumeFraction(),
            alphaS.primitiveField(),
            -RRpor.primitiveField(),
            phiSolidVol
        )
    );

    if (packing_.capped())
    {
        // Per specie, so exact: sum_i phiYm_i/rhoApparent_i. Ym* already
        // holds what chemistry freed, so the rate is zero.
        const scalarList& vPerM = packing_.apparentVolumePerMass();

        surfaceScalarField phiAppVol(vPerM[0]*phiYm[0]);
        for (label i = 1; i < Ym_.size(); ++i)
        {
            phiAppVol += vPerM[i]*phiYm[i];
        }

        volumes.set
        (
            1,
            new VolumeBudget
            (
                "apparent",
                packing_.maxApparentVolumeFraction(),
                packing_.apparentFraction(YmAfterChemistry)().primitiveField(),
                scalarField(mesh_.nCells(), Zero),
                phiAppVol
            )
        );
    }
}


scalar SolidFluxLimiter::budgetFactor
(
    const scalar budget,
    const scalar demand
)
{
    // Nothing to give or no room passes nothing (a negative budget is caught
    // where it arises); dividing only when budget < demand cannot overflow.
    if (budget >= demand) return 1.0;
    return budget > 0.0 ? budget/demand : 0.0;
}


void SolidFluxLimiter::solidDonorLimit
(
    const surfaceScalarField& phiSolid,
    const PtrList<volScalarField>& YmAfterChemistry,
    const PtrList<surfaceScalarField>& phiYm,
    const surfaceScalarField& fluxScale,
    const bool credit,
    scalarField& donorScale
) const
{
    const scalarField& V = mesh_.V();
    const scalar rDeltaT = 1.0/time_.deltaTValue();

    scalarField sumOut(mesh_.nCells(), Zero);
    scalarField sumIn(mesh_.nCells(), Zero);

    donorScale = 1.0;

    scalarField solidMass(mesh_.nCells(), Zero);
    forAll(Ym_, i)
    {
        solidMass += Ym_[i].primitiveField();
    }

    forAll(YmAfterChemistry, i)
    {
        accumulateFaceFlux(phiSolid, phiYm[i], fluxScale, sumOut, sumIn);

        forAll(donorScale, cellI)
        {
            // Only a specie that leaves can limit. Chemistry has acted,
            // so one it used up carries no outflow and holds nothing.
            const scalar canLeave =
                YmAfterChemistry[i][cellI]*rDeltaT*V[cellI]
              + (credit ? sumIn[cellI] : 0.0);

            // A shortfall within round-off of the budget, or of the cell's whole
            // solid mass, is no shortfall: the remains of a used-up specie are
            // round-off, often negative, and must not hold the rest (#602).
            const scalar roundOff =
                SMALL
               *max(mag(canLeave), solidMass[cellI]*rDeltaT*V[cellI]);

            if (sumOut[cellI] > 0.0 && sumOut[cellI] - canLeave > roundOff)
            {
                donorScale[cellI] = min
                (
                    donorScale[cellI],
                    budgetFactor(canLeave, sumOut[cellI])
                );
            }
        }
    }
}


void SolidFluxLimiter::solidReceiverLimit
(
    const surfaceScalarField& phiSolid,
    const PtrList<VolumeBudget>& volumes,
    const surfaceScalarField& fluxScale,
    const bool credit,
    scalarField& receiverScale
) const
{
    const scalarField& V = mesh_.V();
    const scalar rDeltaT = 1.0/time_.deltaTValue();

    scalarField sumOut(mesh_.nCells(), Zero);
    scalarField sumIn(mesh_.nCells(), Zero);

    receiverScale = 1.0;

    forAll(volumes, b)
    {
        const VolumeBudget& vol = volumes[b];

        accumulateFaceFlux(phiSolid, vol.phiVol, fluxScale, sumOut, sumIn);

        forAll(receiverScale, cellI)
        {
            // Volume this cell still has room for, after chemistry has
            // taken (or freed) its own share of it.
            const scalar room =
                ((vol.cap - vol.alpha[cellI])*rDeltaT - vol.rate[cellI])
               *V[cellI]
              + (credit ? sumOut[cellI] : 0.0);

            // A shortfall within round-off of a full cell is no shortfall:
            // a packed cell's room is 0 only to round-off (T2, #506).
            if (sumIn[cellI] - room > SMALL*V[cellI]*rDeltaT)
            {
                receiverScale[cellI] = min
                (
                    receiverScale[cellI],
                    budgetFactor(room, sumIn[cellI])
                );
            }
        }
    }
}


void SolidFluxLimiter::applySolidFaceLimit
(
    const surfaceScalarField& phiSolid,
    const scalarField& donorScale,
    const scalarField& receiverScale,
    scalarField& allFluxScale,
    surfaceScalarField& fluxScale
) const
{
    const labelUList& owner = mesh_.owner();
    const labelUList& neighbour = mesh_.neighbour();

    scalarField& fluxScaleIn = fluxScale;
    surfaceScalarField::Boundary& fluxScaleBf = fluxScale.boundaryFieldRef();

    forAll(fluxScaleIn, faceI)
    {
        const label own = owner[faceI];
        const label nei = neighbour[faceI];

        if (phiSolid[faceI] > 0.0)
        {
            fluxScaleIn[faceI] *= min(donorScale[own], receiverScale[nei]);
        }
        else
        {
            fluxScaleIn[faceI] *= min(donorScale[nei], receiverScale[own]);
        }
    }

    forAll(fluxScaleBf, patchI)
    {
        fvsPatchScalarField& fluxScaleP = fluxScaleBf[patchI];
        const fvsPatchScalarField& phiP =
            phiSolid.boundaryField()[patchI];
        const labelUList& faceCells =
            mesh_.boundary()[patchI].faceCells();

        forAll(fluxScaleP, i)
        {
            // Only this side is visible here; a coupled patch gets the
            // other side's factor from the sync below. On a real
            // boundary: inflow held by room, outflow by mass alone.
            fluxScaleP[i] *=
                phiP[i] > 0.0
                ? donorScale[faceCells[i]]
                : receiverScale[faceCells[i]];
        }
    }

    // fluxScale slices allFluxScale (patch faces included), so both sides
    // of a coupled face meet here and keep the tighter factor.
    syncTools::syncFaceList(mesh_, allFluxScale, minEqOp<scalar>());
}


label SolidFluxLimiter::sweepFluxScale
(
    const surfaceScalarField& phiSolid,
    const PtrList<volScalarField>& YmAfterChemistry,
    const PtrList<surfaceScalarField>& phiYm,
    const PtrList<VolumeBudget>& volumes,
    scalarField& allFluxScale,
    surfaceScalarField& fluxScale
) const
{
    scalarField donorScale(mesh_.nCells(), 1.0);
    scalarField receiverScale(mesh_.nCells(), 1.0);

    // Net budgets (#509): out - in <= have, in - out <= room. Each sweep
    // shrinks only the faces of cells whose net budget fails.
    for (label sweep = 0; sweep < nSolidFluxLimiterCorrectors_; ++sweep)
    {
        addProfiling(sweepTimer, "pgf::solid::fluxLimiter::sweep");
        solidDonorLimit
        (
            phiSolid, YmAfterChemistry, phiYm, fluxScale, true, donorScale
        );
        solidReceiverLimit
        (
            phiSolid, volumes, fluxScale, true,
            receiverScale
        );
        applySolidFaceLimit
        (
            phiSolid, donorScale, receiverScale, allFluxScale, fluxScale
        );
    }

    addProfiling(fallbackTimer, "pgf::solid::fluxLimiter::fallback");
    return uncreditedFallback
    (
        phiSolid,
        YmAfterChemistry,
        phiYm,
        volumes,
        allFluxScale,
        fluxScale
    );
}


label SolidFluxLimiter::uncreditedFallback
(
    const surfaceScalarField& phiSolid,
    const PtrList<volScalarField>& YmAfterChemistry,
    const PtrList<surfaceScalarField>& phiYm,
    const PtrList<VolumeBudget>& volumes,
    scalarField& allFluxScale,
    surfaceScalarField& fluxScale
) const
{
    const label nCells = mesh_.nCells();
    scalarField donorNet(nCells), receiverNet(nCells);
    scalarField donorScale(nCells), receiverScale(nCells);
    boolList donorFellBack(nCells, false);
    boolList receiverFellBack(nCells, false);

    // A cell whose net budget still fails takes that budget's uncredited
    // bound (out <= have or in <= room), which no later shrink can break. Each
    // round adds a bound, two per cell at most: 2 nCells rounds suffice.
    const label maxRounds = 2*returnReduce(nCells, sumOp<label>()) + 1;

    for (label round = 0; round < maxRounds; ++round)
    {
        // Its call count is the number of fallback rounds (#511).
        addProfiling(roundTimer, "pgf::solid::fluxLimiter::fallbackRound");
        solidDonorLimit
        (
            phiSolid, YmAfterChemistry, phiYm, fluxScale, true, donorNet
        );
        solidReceiverLimit
        (
            phiSolid, volumes, fluxScale, true,
            receiverNet
        );
        solidDonorLimit
        (
            phiSolid, YmAfterChemistry, phiYm, fluxScale, false, donorScale
        );
        solidReceiverLimit
        (
            phiSolid, volumes, fluxScale, false,
            receiverScale
        );

        bool failing = false;

        forAll(donorScale, cellI)
        {
            // The two bounds are taken separately: cutting a cell's outflow
            // can leave its inflow without room. What fails on a bound already
            // taken is beyond the limiter (a cell over the cap).
            const bool donorFails =
                !donorFellBack[cellI] && donorNet[cellI] < 1.0;
            const bool receiverFails =
                !receiverFellBack[cellI] && receiverNet[cellI] < 1.0;

            if (donorFails)
            {
                donorFellBack[cellI] = true;
            }
            else
            {
                donorScale[cellI] = 1.0;
            }
            if (receiverFails)
            {
                receiverFellBack[cellI] = true;
            }
            else
            {
                receiverScale[cellI] = 1.0;
            }
            failing = failing || donorFails || receiverFails;
        }

        if (!returnReduce(failing, orOp<bool>()))
        {
            label nFallback = 0;
            forAll(donorFellBack, cellI)
            {
                if (donorFellBack[cellI] || receiverFellBack[cellI])
                {
                    ++nFallback;
                }
            }
            return returnReduce(nFallback, sumOp<label>());
        }

        applySolidFaceLimit
        (
            phiSolid, donorScale, receiverScale, allFluxScale, fluxScale
        );
    }

    FatalErrorInFunction
        << "The solid flux limiter's uncredited fallback did not settle in "
        << maxRounds << " rounds at t = " << time_.timeName() << "."
        << exit(FatalError);

    return -1;
}


void SolidFluxLimiter::scaleToBudgets
(
    surfaceScalarField& phiSolid,
    const PtrList<volScalarField>& YmAfterChemistry,
    const PtrList<surfaceScalarField>& phiYm,
    const PtrList<VolumeBudget>& volumes
) const
{
    scalarField allFluxScale(mesh_.nFaces(), 1.0);

    slicedSurfaceScalarField fluxScale
    (
        IOobject
        (
            "solidFluxLimiter",
            time_.timeName(),
            mesh_,
            IOobject::NO_READ,
            IOobject::NO_WRITE,
            false
        ),
        mesh_,
        dimless,
        allFluxScale,
        false               // slice the couples, so syncFaceList sees them
    );

    const label nFallback = sweepFluxScale
    (
        phiSolid,
        YmAfterChemistry,
        phiYm,
        volumes,
        allFluxScale,
        fluxScale
    );

    reportSolidFluxLimiter
    (
        nFallback,
        phiSolid,
        YmAfterChemistry,
        phiYm,
        volumes,
        fluxScale
    );

    phiSolid *= fluxScale;
}


void SolidFluxLimiter::reportSolidFluxLimiter
(
    const label nFallback,
    const surfaceScalarField& phiSolid,
    const PtrList<volScalarField>& YmAfterChemistry,
    const PtrList<surfaceScalarField>& phiYm,
    const PtrList<VolumeBudget>& volumes,
    const surfaceScalarField& fluxScale
) const
{
    const scalarField& V = mesh_.V();
    const scalar deltaT = time_.deltaTValue();
    // Withheld volume is reported in the skeletal measure, as before #520.
    const surfaceScalarField& phiSolidVol = volumes[0].phiVol;

    const scalarField& fluxScaleIn = fluxScale;
    const surfaceScalarField::Boundary& fluxScaleBf = fluxScale.boundaryField();

    scalar nLimited = 0.0;
    scalar withheld = 0.0;
    scalar minFluxScale = 1.0;

    forAll(fluxScaleIn, faceI)
    {
        minFluxScale = min(minFluxScale, fluxScaleIn[faceI]);

        if (fluxScaleIn[faceI] < 1.0 - SMALL)
        {
            nLimited += 1.0;
            withheld +=
                (1.0 - fluxScaleIn[faceI])*mag(phiSolidVol[faceI])*deltaT;
        }
    }

    forAll(fluxScaleBf, patchI)
    {
        // A coupled face is counted from both sides, so weight by
        // half to total per physical face.
        const scalar weight =
            mesh_.boundary()[patchI].coupled() ? 0.5 : 1.0;

        const fvsPatchScalarField& fluxScaleP = fluxScaleBf[patchI];
        const fvsPatchScalarField& phiVolP =
            phiSolidVol.boundaryField()[patchI];

        forAll(fluxScaleP, i)
        {
            minFluxScale = min(minFluxScale, fluxScaleP[i]);

            if (fluxScaleP[i] < 1.0 - SMALL)
            {
                nLimited += weight;
                withheld +=
                    weight*(1.0 - fluxScaleP[i])*mag(phiVolP[i])*deltaT;
            }
        }
    }

    // Measured from the state the limited flux will actually produce,
    // not from the inequalities it was built from - sweeps are capped,
    // so convergence isn't guaranteed.
    scalar maxUndershoot = 0.0;
    scalar YmScale = SMALL;

    scalarField sumOut(mesh_.nCells(), Zero);
    scalarField sumIn(mesh_.nCells(), Zero);

    forAll(YmAfterChemistry, i)
    {
        YmScale = max(YmScale, gMax(Ym_[i]));

        accumulateFaceFlux(phiSolid, phiYm[i], fluxScale, sumOut, sumIn);

        forAll(YmAfterChemistry[i], cellI)
        {
            const scalar YmNew =
                YmAfterChemistry[i][cellI]
              + deltaT*(sumIn[cellI] - sumOut[cellI])/V[cellI];

            maxUndershoot = max(maxUndershoot, -YmNew);
        }
    }

    scalar maxOvershoot = 0.0;

    forAll(volumes, b)
    {
        const VolumeBudget& vol = volumes[b];

        accumulateFaceFlux(phiSolid, vol.phiVol, fluxScale, sumOut, sumIn);

        forAll(vol.alpha, cellI)
        {
            const scalar alphaNew =
                vol.alpha[cellI]
              + deltaT
               *(
                    vol.rate[cellI]
                  + (sumIn[cellI] - sumOut[cellI])/V[cellI]
                );

            maxOvershoot = max(maxOvershoot, alphaNew - vol.cap);
        }
    }

    nLimited = returnReduce(nLimited, sumOp<scalar>());
    withheld = returnReduce(withheld, sumOp<scalar>());
    minFluxScale = returnReduce(minFluxScale, minOp<scalar>());
    maxOvershoot = returnReduce(maxOvershoot, maxOp<scalar>());
    maxUndershoot = returnReduce(maxUndershoot, maxOp<scalar>());

    if (nLimited > 0.5)
    {
        Info<< "solid flux limiter: faces limited = "
            << label(nLimited + 0.5)
            << ", min scale factor = " << minFluxScale
            << ", solid volume withheld = " << withheld << " m3";

        if (nFallback > 0)
        {
            Info<< ", cells on the uncredited fallback = " << nFallback;
        }

        if
        (
            maxOvershoot > solidState_.checkTolerance()
         || maxUndershoot > solidState_.checkTolerance()*YmScale
        )
        {
            Info<< ", NOT converged in " << nSolidFluxLimiterCorrectors_
                << " sweeps: residual packing = " << maxOvershoot
                << ", residual mass deficit = " << maxUndershoot;
        }

        Info<< endl;
    }
}


// * * * * * * * * * * * * * * * * Constructors  * * * * * * * * * * * * * * //

SolidFluxLimiter::SolidFluxLimiter
(
    const dictionary& coeffs,
    const SolidFields& solid,
    const SolidPacking& packing
)
:
    mesh_(solid.mesh),
    time_(solid.mesh.time()),
    Us_(solid.Us),
    Ym_(solid.Ym),
    rho_(solid.rho),
    T_(solid.T),
    chemistry_(solid.chemistry),
    active_(solid.active),
    advectSolidFields_(coeffs.lookupOrDefault("advectSolidFields", true)),
    nSolidFluxLimiterCorrectors_
    (
        coeffs.lookupOrDefault<label>("nSolidFluxLimiterCorrectors", 3)
    ),
    solidState_(solid.state),
    prescribedFlux_(nullptr),
    packing_(packing)
{
    Info << "advectSolidFields        " << advectSolidFields_  << endl;
    Info << "nSolidFluxLimiterCorrectors " << nSolidFluxLimiterCorrectors_
         << endl;
}


// * * * * * * * * * * * * * * * * Destructor  * * * * * * * * * * * * * * * //

SolidFluxLimiter::~SolidFluxLimiter()
{}


// * * * * * * * * * * * * * * * Member Functions  * * * * * * * * * * * * * //

bool SolidFluxLimiter::limiting() const
{
    return active_ && advectSolidFields_ && nSolidFluxLimiterCorrectors_ >= 1;
}


tmp<surfaceScalarField> SolidFluxLimiter::limit
(
    const PtrList<volScalarField>& YmAfterChemistry
) const
{
    tmp<surfaceScalarField> tPhiSolid = solidVolFlux();

    packing_.requireSwitchForFlux(tPhiSolid());

    if (!limiting())
    {
        return tPhiSolid;
    }

    surfaceScalarField& phiSolid = tPhiSolid.ref();

    // Budgets follow the update Ym_i^new = Ym*_i - dt*div(phiYm_i), with
    // Ym*_i = Ym_i + dt*RRs_i on the faces, so scaling phiSolid scales
    // every phiYm by the same factor (the scheme reads the upwind side).
    PtrList<surfaceScalarField> phiYm;
    PtrList<VolumeBudget> volumes;

    solidFluxBudgets(phiSolid, YmAfterChemistry, phiYm, volumes);

    scaleToBudgets(phiSolid, YmAfterChemistry, phiYm, volumes);

    return tPhiSolid;
}


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace heterogeneousPyrolysisModels
} // End namespace Foam

// ************************************************************************* //
