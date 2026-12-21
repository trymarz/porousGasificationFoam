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

#include "solidPacking.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
namespace heterogeneousPyrolysisModels
{

// * * * * * * * * * * * * * Private Member Functions  * * * * * * * * * * * //

void SolidPacking::readApparentDensities(const SolidFields& solid)
{
    const basicSolidMixture& mixture = solid.thermo.composition();
    const wordList& names = mixture.components();

    apparentVolumePerMass_.setSize(names.size());

    forAll(names, i)
    {
        const scalar rhoApparent = mixture.rhoApparent(i);

        if (rhoApparent <= 0)
        {
            FatalErrorInFunction
                << "solidRegimes/packingFraction caps the apparent volume"
                << " sum_i Ym_i/rhoApparent_i, but solid specie " << names[i]
                << " has no rhoApparent [kg/m3] in"
                << " constant/solidThermophysicalProperties (density"
                << " subdictionary)." << exit(FatalError);
        }

        apparentVolumePerMass_[i] = 1.0/rhoApparent;
    }
}


void SolidPacking::refuseMovingWithoutCap(const word& what) const
{
    FatalErrorInFunction
        << what << ", but solidRegimes/packingFraction is not set." << nl
        << "A moving solid needs the cap on its apparent volume"
        << " sum_i Ym_i/rhoApparent_i (#520), e.g." << nl << nl
        << "    solidRegimes { packingFraction 0.6; }" << nl << nl
        << "and rhoApparent for every solid specie." << exit(FatalError);
}


// * * * * * * * * * * * * * * * * Constructors  * * * * * * * * * * * * * * //

SolidPacking::SolidPacking
(
    const dictionary& coeffs,
    const SolidFields& solid,
    const SolidDiagnostics& solidDiagnostics
)
:
    mesh_(solid.mesh),
    Ym_(solid.Ym),
    solidState_(solid.state),
    solidDiagnostics_(solidDiagnostics),
    packingFraction_
    (
        coeffs.subOrEmptyDict("solidRegimes")
            .lookupOrDefault<scalar>("packingFraction", -1)
    ),
    apparentVolumePerMass_(),
    alphaApparent_
    (
        IOobject
        (
            "alphaApparent",
            mesh_.time().timeName(),
            mesh_,
            IOobject::NO_READ,
            IOobject::NO_WRITE
        ),
        mesh_,
        dimensionedScalar("zero", dimless, 0.0)
    )
{
    const dictionary& regimes = coeffs.subOrEmptyDict("solidRegimes");

    if (!regimes.found("packingFraction"))
    {
        // Us read from 0/Us; a DEM or feed flux is caught at its first step.
        if (gMax(mag(solid.Us)().primitiveField()) > 0)
        {
            refuseMovingWithoutCap("Us is nonzero at start-up");
        }

        Info<< "packingFraction          none (stationary solid)" << endl;
        return;
    }

    if
    (
        packingFraction_ <= solidState_.connectedAboveSolidFraction()
     || packingFraction_ >= solidState_.maxSolidFraction()
    )
    {
        FatalIOErrorInFunction(regimes)
            << "packingFraction (" << packingFraction_ << ") must lie above"
            << " connectedAboveSolidFraction ("
            << solidState_.connectedAboveSolidFraction()
            << ") and below maxSolidFraction ("
            << solidState_.maxSolidFraction() << "). It caps the apparent"
            << " particle volume; maxSolidFraction, on the skeleton, is the"
            << " gas equations' backstop." << exit(FatalIOError);
    }

    readApparentDensities(solid);

    alphaApparent_.writeOpt() = IOobject::AUTO_WRITE;

    Info<< "packingFraction          " << packingFraction_ << endl;

    guardPacking("the initial fields (0/Ym)");
}


// * * * * * * * * * * * * * * * * Destructor  * * * * * * * * * * * * * * * //

SolidPacking::~SolidPacking()
{}


// * * * * * * * * * * * * * * * Member Functions  * * * * * * * * * * * * * //

tmp<volScalarField> SolidPacking::apparentFraction
(
    const PtrList<volScalarField>& Y
) const
{
    tmp<volScalarField> tAlpha
    (
        new volScalarField
        (
            IOobject
            (
                "apparentFraction",
                mesh_.time().timeName(),
                mesh_,
                IOobject::NO_READ,
                IOobject::NO_WRITE,
                false
            ),
            mesh_,
            dimensionedScalar("zero", dimless, 0.0)
        )
    );
    volScalarField& alpha = tAlpha.ref();

    forAll(Y, i)
    {
        alpha.primitiveFieldRef() +=
            apparentVolumePerMass_[i]*Y[i].primitiveField();
    }

    return tAlpha;
}


void SolidPacking::requireCapForFlux(const surfaceScalarField& phiSolid) const
{
    if (capped())
    {
        return;
    }

    scalar maxFlux = gMax(mag(phiSolid.primitiveField())());
    forAll(phiSolid.boundaryField(), patchI)
    {
        maxFlux = max(maxFlux, max(mag(phiSolid.boundaryField()[patchI])()));
    }

    if (returnReduce(maxFlux, maxOp<scalar>()) > 0)
    {
        refuseMovingWithoutCap
        (
            "The solid flux is nonzero at t = " + mesh_.time().timeName()
        );
    }
}


void SolidPacking::guardPacking(const word& stage) const
{
    if (!capped())
    {
        return;
    }

    alphaApparent_.primitiveFieldRef() =
        apparentFraction(Ym_)().primitiveField();

    const scalar limit = packingFraction_ + solidState_.checkTolerance();

    label badCell = -1;
    forAll(alphaApparent_, cellI)
    {
        if (alphaApparent_[cellI] > limit)
        {
            badCell = cellI;
            break;
        }
    }

    // Every rank takes part in the abort test, so none waits on another.
    if (!returnReduce(badCell != -1, orOp<bool>()))
    {
        return;
    }

    if (badCell != -1)
    {
        OStringStream context;
        context
            << "    packingFraction = " << packingFraction_ << nl
            << "    alphaApparent is sum_i Ym_i/rhoApparent_i; a case must"
            << " start at or below the cap, and transport and the feed must"
            << " keep it there";
        solidDiagnostics_.abort(stage, alphaApparent_, badCell, context.str());
    }

    // Ranks without the bad cell stop with it.
    FatalErrorInFunction
        << "alphaApparent above packingFraction on another processor"
        << " after " << stage << exit(FatalError);
}


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace heterogeneousPyrolysisModels
} // End namespace Foam

// ************************************************************************* //
