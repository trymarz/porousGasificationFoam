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

#include "solidState.H"
#include "OStringStream.H"
#include "IOmanip.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
namespace heterogeneousPyrolysisModels
{

// * * * * * * * * * * * * * Private Member Functions  * * * * * * * * * * * //

void SolidState::rejectReplacedKeys(const dictionary& coeffs) const
{
    OStringStream replacements;

    if (coeffs.found("criticalPorosity"))
    {
        replacements
            << "    criticalPorosity "
            << coeffs.get<scalar>("criticalPorosity") << ";  ->  solidRegimes"
            << " { connectedAboveSolidFraction "
            << 1.0 - coeffs.get<scalar>("criticalPorosity") << "; }" << nl;
    }

    if (coeffs.found("minPorosity"))
    {
        replacements
            << "    minPorosity " << coeffs.get<scalar>("minPorosity")
            << ";  ->  solidRegimes { maxSkeletalVolumeFraction "
            << 1.0 - coeffs.get<scalar>("minPorosity") << "; }" << nl;
    }

    if (coeffs.found("solidStateTolerance"))
    {
        const scalar tol = coeffs.get<scalar>("solidStateTolerance");

        replacements
            << "    solidStateTolerance " << tol << ";  ->  both" << nl
            << "        solidRegimes { dispersedAboveSolidFraction " << tol
            << "; }   (the trace threshold; changes results)" << nl
            << "        solidStateCheckTolerance " << tol
            << ";   (the slack the checks allow; changes none)" << nl;
    }

    if (coeffs.found("gasTemperatureBelowCriticalPorosity"))
    {
        const Switch gas
        (
            coeffs.get<Switch>("gasTemperatureBelowCriticalPorosity")
        );

        replacements
            << "    gasTemperatureBelowCriticalPorosity " << gas
            << ";  ->  solidRegimes { dispersedSolidTemperature "
            << (gas ? "gas" : "solid") << "; }" << nl;
    }

    // Renamed in #531 so each name says which volume it caps.
    const dictionary& regimes = coeffs.subOrEmptyDict("solidRegimes");

    if (regimes.found("maxSolidFraction"))
    {
        replacements
            << "    solidRegimes { maxSolidFraction "
            << regimes.get<scalar>("maxSolidFraction")
            << "; }  ->  solidRegimes { maxSkeletalVolumeFraction "
            << regimes.get<scalar>("maxSolidFraction") << "; }" << nl;
    }

    if (regimes.found("packingFraction"))
    {
        replacements
            << "    solidRegimes { packingFraction "
            << regimes.get<scalar>("packingFraction")
            << "; }  ->  solidRegimes { limitApparentVolume on;"
            << " maxApparentVolumeFraction "
            << regimes.get<scalar>("packingFraction") << "; }" << nl;
    }

    if (!replacements.str().empty())
    {
        FatalIOErrorInFunction(coeffs)
            << "These keys are no longer read. Replace each as shown:" << nl
            << nl << replacements.str().c_str() << nl
            << "The thresholds are now solid volume fractions, 1 - porosity;"
            << " see doc/case-reference.md, pyrolysisProperties." << exit(FatalIOError);
    }
}


bool SolidState::readDispersedSolidTemperature(const dictionary& regimes)
{
    const word rule
    (
        regimes.lookupOrDefault<word>("dispersedSolidTemperature", "solid")
    );

    if (rule != "solid" && rule != "gas")
    {
        FatalIOErrorInFunction(regimes)
            << "dispersedSolidTemperature must be solid or gas, but is "
            << rule << "." << exit(FatalIOError);
    }

    return rule == "gas";
}


void SolidState::checkThresholds(const dictionary& regimes) const
{
    if (connectedAboveSolidFraction_ < 0.0)
    {
        FatalIOErrorInFunction(regimes)
            << "connectedAboveSolidFraction must not be negative, but is "
            << connectedAboveSolidFraction_ << "." << nl
            << "Below 0 the solid source gate stays open in empty cells, where"
            << " rhoCp is at its SMALL floor and any source term gives an"
            << " unbounded Ts step, and no cell is ever emptied. Default 1e-4."
            << exit(FatalIOError);
    }

    if (connectedAboveSolidFraction_ >= 1.0)
    {
        FatalIOErrorInFunction(regimes)
            << "connectedAboveSolidFraction must be below 1, but is "
            << connectedAboveSolidFraction_ << "." << nl
            << "At or above 1 no cell is ever connected, so the radiation,"
            << " chemistry and heat-transfer terms all leave the solid energy"
            << " equation, and every solid cell may be emptied. Default 1e-4."
            << exit(FatalIOError);
    }

    if (maxSkeletalVolumeFraction_ >= 1.0)
    {
        FatalIOErrorInFunction(regimes)
            << "maxSkeletalVolumeFraction must be below 1, but is " << maxSkeletalVolumeFraction_
            << "." << nl
            << "Every gas equation multiplies porosityF straight into its"
            << " ddt coefficient, so a cell packed to zero gas volume leaves"
            << " that matrix with a zero diagonal and the solve divides by"
            << " zero. Pick the largest solid fraction the case is meant to"
            << " reach, not 1."
            << exit(FatalIOError);
    }

    if (dispersedAboveSolidFraction_ < 0.0)
    {
        FatalIOErrorInFunction(regimes)
            << "dispersedAboveSolidFraction must not be negative, but is "
            << dispersedAboveSolidFraction_ << "." << exit(FatalIOError);
    }

    // The regimes must nest: trace < dispersed < connected < maxSkeletalVolumeFraction.
    if (connectedAboveSolidFraction_ >= maxSkeletalVolumeFraction_)
    {
        FatalIOErrorInFunction(regimes)
            << "connectedAboveSolidFraction (" << connectedAboveSolidFraction_
            << ") must be below maxSkeletalVolumeFraction (" << maxSkeletalVolumeFraction_
            << ")." << nl
            << "A cell packed to maxSkeletalVolumeFraction would otherwise never be"
            << " connected, so a full bed could never react."
            << exit(FatalIOError);
    }

    if
    (
        exchangeBlendSolidFraction_ < 0.0
     || connectedAboveSolidFraction_ + exchangeBlendSolidFraction_
     >= maxSkeletalVolumeFraction_
    )
    {
        FatalIOErrorInFunction(regimes)
            << "exchangeBlendSolidFraction (" << exchangeBlendSolidFraction_
            << ") must be at least 0, and connectedAboveSolidFraction plus it ("
            << connectedAboveSolidFraction_ + exchangeBlendSolidFraction_
            << ") must be below maxSkeletalVolumeFraction (" << maxSkeletalVolumeFraction_
            << ")." << nl
            << "The exchange ramps from 0 at connectedAboveSolidFraction to 1"
            << " a band above it; a packed cell must reach the full exchange."
            << " 0 keeps the step at connected."
            << exit(FatalIOError);
    }

    if (dispersedAboveSolidFraction_ >= connectedAboveSolidFraction_)
    {
        FatalIOErrorInFunction(regimes)
            << "dispersedAboveSolidFraction (" << dispersedAboveSolidFraction_
            << ") must be below connectedAboveSolidFraction ("
            << connectedAboveSolidFraction_ << ")." << nl
            << "A cell could otherwise take the solid sources while its Ts"
            << " was still being taken from the gas."
            << exit(FatalIOError);
    }
}


void SolidState::setGatePatches()
{
    volScalarField::Boundary& gateBf = connectedAtStepStart_.boundaryFieldRef();

    volScalarField::Boundary& weightBf = exchangeWeight_.boundaryFieldRef();

    forAll(gateBf, patchI)
    {
        gateBf[patchI] ==
            solidPresent_.boundaryField()[patchI]
           *pos(connectedBelowPorosity_ - porosity_.boundaryField()[patchI]);

        scalarField w(gateBf[patchI]);
        const scalarField& pp = porosity_.boundaryField()[patchI];
        forAll(w, faceI)
        {
            if (w[faceI] > 0)
            {
                w[faceI] = exchangeWeightOf(1 - pp[faceI]);
            }
        }
        weightBf[patchI] == w;
    }
}


void SolidState::printRegimes() const
{
    Info<< "Solid regimes by solid fraction alpha = 1 - porosity"
        << " (each threshold ends the regime below it):" << nl
        << "    empty      alpha = 0" << nl
        << "    trace      alpha <= " << setw(10) << dispersedAboveSolidFraction()
        << "  Ts follows the gas" << nl
        << "    dispersed  alpha <= " << setw(10) << connectedAboveSolidFraction()
        << "  no solid sources; may be emptied; Ts from the "
        << (dispersedTakesGasTemperature_ ? "gas" : "solid") << nl
        << "    connected  alpha <= " << setw(10) << maxSkeletalVolumeFraction()
        << "  full model; exchange and radiation ramp over "
        << exchangeBlendSolidFraction_ << " above its lower end" << nl
        << "Solid state check tolerance " << checkTolerance() << nl
        << endl;
}


// * * * * * * * * * * * * * * * * Constructors  * * * * * * * * * * * * * * //

SolidState::SolidState
(
    const dictionary& coeffs,
    const volScalarField& porosity
)
:
    mesh_(porosity.mesh()),
    porosity_(porosity),
    dispersedAboveSolidFraction_
    (
        coeffs.subOrEmptyDict("solidRegimes")
            .lookupOrDefault<scalar>("dispersedAboveSolidFraction", 1e-8)
    ),
    checkTolerance_
    (
        coeffs.lookupOrDefault<scalar>("solidStateCheckTolerance", 1e-8)
    ),
    connectedAboveSolidFraction_
    (
        coeffs.subOrEmptyDict("solidRegimes")
            .lookupOrDefault<scalar>("connectedAboveSolidFraction", 1e-4)
    ),
    exchangeBlendSolidFraction_
    (
        coeffs.subOrEmptyDict("solidRegimes")
            .lookupOrDefault<scalar>("exchangeBlendSolidFraction", 0.0)
    ),
    maxSkeletalVolumeFraction_
    (
        coeffs.subOrEmptyDict("solidRegimes")
            .lookupOrDefault<scalar>("maxSkeletalVolumeFraction", 0.9999)
    ),
    traceAbovePorosity_(1.0 - dispersedAboveSolidFraction_),
    connectedBelowPorosity_(1.0 - connectedAboveSolidFraction_),
    minPorosity_(1.0 - maxSkeletalVolumeFraction_),
    dispersedTakesGasTemperature_
    (
        readDispersedSolidTemperature(coeffs.subOrEmptyDict("solidRegimes"))
    ),
    solidPresent_
    (
        IOobject
        (
            "solidPresent",
            mesh_.time().timeName(),
            mesh_,
            IOobject::NO_READ,
            IOobject::AUTO_WRITE
        ),
        mesh_,
        dimensionedScalar("zero", dimless, 0.0)
    ),
    solidRegime_
    (
        IOobject
        (
            "solidRegime",
            mesh_.time().timeName(),
            mesh_,
            IOobject::NO_READ,
            IOobject::AUTO_WRITE
        ),
        mesh_,
        dimensionedScalar("empty", dimless, scalar(label(Regime::empty)))
    ),
    connectedAtStepStart_
    (
        IOobject
        (
            "solidConnectedAtStepStart",
            mesh_.time().timeName(),
            mesh_,
            IOobject::NO_READ,
            IOobject::NO_WRITE
        ),
        mesh_,
        dimensionedScalar("zero", dimless, 0.0)
    ),
    exchangeWeight_
    (
        IOobject
        (
            "solidExchangeWeight",
            mesh_.time().timeName(),
            mesh_,
            IOobject::NO_READ,
            IOobject::NO_WRITE
        ),
        mesh_,
        dimensionedScalar("zero", dimless, 0.0)
    ),
    emptiedThisStep_(porosity.size(), false)
{
    rejectReplacedKeys(coeffs);
    checkThresholds(coeffs.subOrEmptyDict("solidRegimes"));
    printRegimes();
}


// * * * * * * * * * * * * * * * * Destructor  * * * * * * * * * * * * * * * //

SolidState::~SolidState()
{}


// * * * * * * * * * * * * * * * Member Functions  * * * * * * * * * * * * * //

tmp<volScalarField> SolidState::solidFraction() const
{
    return 1 - porosity_;
}


tmp<volScalarField> SolidState::totalMass
(
    const PtrList<volScalarField>& Ym
)
{
    tmp<volScalarField> tTotalYm(new volScalarField(0*Ym[0]));
    forAll(Ym, i)
    {
        tTotalYm.ref() += Ym[i];
    }
    return tTotalYm;
}


tmp<volScalarField> SolidState::massAfterChemistry
(
    const volScalarField& Ym_i,
    const volScalarField& RRs_i
)
{
    // An unregistered copy keeps Ym_i's name, which fixedYm reads.
    tmp<volScalarField> tYm(new volScalarField(Ym_i));
    volScalarField& Ym = tYm.ref();

    Ym.primitiveFieldRef() +=
        Ym_i.mesh().time().deltaTValue()*RRs_i.primitiveField();
    Ym.correctBoundaryConditions();

    return tYm;
}


void SolidState::deriveYiFromYm
(
    const PtrList<volScalarField>& Ym,
    PtrList<volScalarField>& Ys
)
{
    // rho = 1/sum_i(Ys_i/rho_i) is a density only where sum_i Ys_i = 1.
    forAll(Ym[0], cellI)
    {
        scalar Ysum = 0.0;
        forAll(Ys, i)
        {
            Ysum += Ym[i][cellI];
        }

        if (Ysum > SMALL)
        {
            forAll(Ys, i)
            {
                Ys[i][cellI] = Ym[i][cellI] / Ysum;
            }
        }
        else
        {
            // The cell carries no mass, so nothing it holds depends on the
            // choice; a fixedYm patch reads its own composition.
            forAll(Ys, i)
            {
                Ys[i][cellI] = 0.0;
            }
            Ys[0][cellI] = 1.0;
        }
    }
}


tmp<volScalarField> SolidState::massBeyondTrace
(
    const volScalarField& totalYm,
    const volScalarField& rho
) const
{
    const volScalarField YmFloor
    (
        max
        (
            dispersedAboveSolidFraction_*rho,
            dimensionedScalar("YmFloorMin", dimDensity, SMALL)
        )
    );

    return totalYm - YmFloor;
}


tmp<volScalarField> SolidState::porosityFromMass
(
    const volScalarField& totalYm,
    const volScalarField& rho
)
{
    const dimensionedScalar rhoSolidFloor("rhoSolidFloor", dimDensity, SMALL);

    return 1.0 - totalYm/max(rho, rhoSolidFloor);
}


tmp<volScalarField> SolidState::withDispersedRule
(
    const volScalarField& Ts,
    const volScalarField& Tgas
) const
{
    if (!dispersedTakesGasTemperature_)
    {
        return tmp<volScalarField>(new volScalarField(Ts));
    }

    tmp<volScalarField> tTs(new volScalarField(Ts));
    volScalarField& ruled = tTs.ref();

    forAll(ruled, cellI)
    {
        if (solidRegime_[cellI] != scalar(label(Regime::connected)))
        {
            ruled[cellI] = Tgas[cellI];
        }
    }

    return tTs;
}


tmp<volScalarField> SolidState::withTraceRule
(
    const volScalarField& Ts,
    const volScalarField& Tgas
) const
{
    tmp<volScalarField> tTs(new volScalarField(Ts));
    volScalarField& ruled = tTs.ref();

    forAll(ruled, cellI)
    {
        if
        (
            solidRegime_[cellI] == scalar(label(Regime::trace))
         || emptiedThisStep_[cellI]
        )
        {
            ruled[cellI] = Tgas[cellI];
        }
    }

    return tTs;
}


tmp<volScalarField> SolidState::withSolidHeatCapacityFloor
(
    const volScalarField& rhoCp
) const
{
    return max
    (
        rhoCp,
        dimensionedScalar("minRhoCp", dimEnergy/dimTemperature/dimVolume, SMALL)
    );
}


tmp<volScalarField> SolidState::gasFractionWithFloor() const
{
    return max
    (
        porosity_,
        dimensionedScalar("gasPorosityFloor", dimless, 1e-4)
    );
}


void SolidState::classifyInitialState()
{
    solidPresent_ = neg(porosity_ - 1);
}


void SolidState::refreshSolidPresent()
{
    forAll(porosity_, cellI)
    {
        if (porosity_[cellI] < 1.0)
        {
            solidPresent_[cellI] = 1.0;
        }
        else
        {
            solidPresent_[cellI] = 0.0;
        }
    }
}


void SolidState::classify
(
    const volScalarField& porosity,
    const volScalarField& totalYm,
    const volScalarField& rho
)
{
    const volScalarField beyondTrace(massBeyondTrace(totalYm, rho));

    forAll(solidRegime_, cellI)
    {
        Regime regime = Regime::connected;

        if (porosity[cellI] >= 1.0)
        {
            regime = Regime::empty;
        }
        else if (pos(beyondTrace[cellI]) == 0)
        {
            regime = Regime::trace;
        }
        else if (porosity[cellI] >= connectedBelowPorosity_)
        {
            regime = Regime::dispersed;
        }

        solidRegime_[cellI] = scalar(label(regime));
        connectedAtStepStart_[cellI] = (regime == Regime::connected) ? 1.0 : 0.0;
        exchangeWeight_[cellI] =
            (regime == Regime::connected)
          ? exchangeWeightOf(1 - porosity[cellI])
          : 0.0;

        // Read by withTraceRule after the step's first classification,
        // while solidPresent_ still holds the step start.
        emptiedThisStep_[cellI] =
            regime == Regime::empty && solidPresent_[cellI] != 0;
    }

    solidRegime_.correctBoundaryConditions();
}


void SolidState::correctSolidPresentBoundaryConditions()
{
    solidPresent_.correctBoundaryConditions();
}


void SolidState::correctBoundaryConditions()
{
    solidPresent_.correctBoundaryConditions();
    setGatePatches();
}


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace heterogeneousPyrolysisModels
} // End namespace Foam

// ************************************************************************* //
