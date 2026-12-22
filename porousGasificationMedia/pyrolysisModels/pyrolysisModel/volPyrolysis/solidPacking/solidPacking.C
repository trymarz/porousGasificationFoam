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
                << "limitApparentVolume on caps the apparent volume"
                << " sum_i Ym_i/rhoApparent_i, but solid specie " << names[i]
                << " has no rhoApparent [kg/m3] in"
                << " constant/solidThermophysicalProperties (density"
                << " subdictionary)." << exit(FatalError);
        }

        apparentVolumePerMass_[i] = 1.0/rhoApparent;
    }
}


void SolidPacking::refuseMovingWithoutSwitch(const word& what) const
{
    FatalErrorInFunction
        << what << ", but solidRegimes/limitApparentVolume is not set." << nl
        << "A moving solid must say whether its apparent (particle) volume"
        << " sum_i Ym_i/rhoApparent_i is capped (#520), either" << nl << nl
        << "    solidRegimes { limitApparentVolume on;"
        << " maxApparentVolumeFraction 0.6; }" << nl << nl
        << "with rhoApparent for every solid specie, or" << nl << nl
        << "    solidRegimes { limitApparentVolume off; }" << nl << nl
        << "to cap only the skeletal volume (maxSkeletalVolumeFraction)."
        << exit(FatalError);
}


void SolidPacking::checkCap(const dictionary& regimes) const
{
    if
    (
        maxApparentVolumeFraction_ <= solidState_.connectedAboveSolidFraction()
     || maxApparentVolumeFraction_ >= solidState_.maxSkeletalVolumeFraction()
    )
    {
        FatalIOErrorInFunction(regimes)
            << "maxApparentVolumeFraction (" << maxApparentVolumeFraction_
            << ") must lie above connectedAboveSolidFraction ("
            << solidState_.connectedAboveSolidFraction()
            << ") and below maxSkeletalVolumeFraction ("
            << solidState_.maxSkeletalVolumeFraction() << "). It caps the"
            << " apparent particle volume; maxSkeletalVolumeFraction, on the"
            << " skeleton, is the gas equations' backstop."
            << exit(FatalIOError);
    }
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
    limitApparentVolumeSet_
    (
        coeffs.subOrEmptyDict("solidRegimes").found("limitApparentVolume")
    ),
    limitApparentVolume_
    (
        limitApparentVolumeSet_
     && coeffs.subDict("solidRegimes").get<Switch>("limitApparentVolume")
    ),
    maxApparentVolumeFraction_
    (
        coeffs.subOrEmptyDict("solidRegimes")
            .lookupOrDefault<scalar>("maxApparentVolumeFraction", -1)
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
    const bool numberSet = regimes.found("maxApparentVolumeFraction");

    if (!limitApparentVolumeSet_)
    {
        if (numberSet)
        {
            FatalIOErrorInFunction(regimes)
                << "maxApparentVolumeFraction is set, but limitApparentVolume"
                << " is not. Add limitApparentVolume on; to cap the apparent"
                << " volume, or off; to leave it uncapped." << exit(FatalIOError);
        }

        // Us read from 0/Us; a DEM or feed flux is caught at its first step.
        if (gMax(mag(solid.Us)().primitiveField()) > 0)
        {
            refuseMovingWithoutSwitch("Us is nonzero at start-up");
        }

        Info<< "limitApparentVolume      not set (stationary solid)" << endl;
        return;
    }

    if (!limitApparentVolume_)
    {
        Info<< "limitApparentVolume      off" << endl;

        if (numberSet)
        {
            Info<< "maxApparentVolumeFraction " << maxApparentVolumeFraction_
                << " is unused: limitApparentVolume is off" << endl;
        }
        return;
    }

    if (!numberSet)
    {
        FatalIOErrorInFunction(regimes)
            << "limitApparentVolume is on, but maxApparentVolumeFraction is"
            << " not set. Give the cap on the apparent particle volume"
            << " sum_i Ym_i/rhoApparent_i, e.g. maxApparentVolumeFraction 0.6;"
            << exit(FatalIOError);
    }

    checkCap(regimes);

    readApparentDensities(solid);

    alphaApparent_.writeOpt() = IOobject::AUTO_WRITE;

    Info<< "limitApparentVolume      on" << nl
        << "maxApparentVolumeFraction " << maxApparentVolumeFraction_ << endl;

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


scalar SolidPacking::apparentFraction(const label cellI) const
{
    scalar alpha = 0.0;
    forAll(Ym_, i)
    {
        alpha += apparentVolumePerMass_[i]*Ym_[i][cellI];
    }

    return alpha;
}


void SolidPacking::requireSwitchForFlux(const surfaceScalarField& phiSolid) const
{
    if (limitApparentVolumeSet_)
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
        refuseMovingWithoutSwitch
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

    const scalar limit =
        maxApparentVolumeFraction_ + solidState_.checkTolerance();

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
            << "    maxApparentVolumeFraction = " << maxApparentVolumeFraction_ << nl
            << "    alphaApparent is sum_i Ym_i/rhoApparent_i; a case must"
            << " start at or below the cap, and transport and the feed must"
            << " keep it there";
        solidDiagnostics_.abort(stage, alphaApparent_, badCell, context.str());
    }

    // Ranks without the bad cell stop with it.
    FatalErrorInFunction
        << "alphaApparent above maxApparentVolumeFraction on another processor"
        << " after " << stage << exit(FatalError);
}


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace heterogeneousPyrolysisModels
} // End namespace Foam

// ************************************************************************* //
