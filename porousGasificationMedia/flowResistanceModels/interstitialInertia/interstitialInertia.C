/*---------------------------------------------------------------------------*\
  =========                 |
  \\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\    /   O peration     | Website:  https://openfoam.org
    \\  /    A nd           | Copyright (C) 2012-2019 OpenFOAM Foundation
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

#include "interstitialInertia.H"
#include "fvm.H"
#include "fvc.H"
#include "midPoint.H"
#include "uncorrectedSnGrad.H"
#include "zeroGradientFvPatchFields.H"
#include "addToRunTimeSelectionTable.H"

// * * * * * * * * * * * * *  Static Data Members * * * * * * * * * * * * * //

namespace Foam
{
    defineTypeNameAndDebug(interstitialInertia, 0);
    addToRunTimeSelectionTable(gasInertiaModel, interstitialInertia, dictionary);
}


// * * * * * * * * * * * * * Private Member Functions  * * * * * * * * * * * * * //

Foam::tmp<Foam::volScalarField>
Foam::interstitialInertia::rVoidage() const
{
    auto tfield = tmp<volScalarField>::New
    (
        IOobject
        (
            "rVoidage",
            mesh_.time().timeName(),
            mesh_,
            IOobject::NO_READ,
            IOobject::NO_WRITE,
            false
        ),
        mesh_,
        dimensionedScalar(dimless, Zero),
        zeroGradientFvPatchScalarField::typeName
    );
    volScalarField& field = tfield.ref();

    forAll(field, celli)
    {
        field[celli] = 1.0/pieces_.voidage(celli);
    }
    field.correctBoundaryConditions();

    return tfield;
}


Foam::tmp<Foam::surfaceScalarField>
Foam::interstitialInertia::rVoidagef(const volScalarField& rVoidage) const
{
    return midPoint<scalar>(mesh_).interpolate(rVoidage);
}


Foam::tmp<Foam::surfaceVectorField> Foam::interstitialInertia::jumpFlux
(
    const volScalarField& rVoidage,
    const surfaceScalarField& dynamicPressure
) const
{
    const volScalarField sqrR("sqrRVoidage", sqr(rVoidage));

    // With r = 1/eps_b, half the jump of r^2 from owner to neighbour. The
    // owner has r_P(r_f - r_P) of it and is due the share 1 - weights.
    const surfaceScalarField jump
    (
        0.5*fv::uncorrectedSnGrad<scalar>(mesh_).snGrad(sqrR)
       /mesh_.nonOrthDeltaCoeffs()
    );
    // Turning the face swaps the sign of both factors, so not of the product
    surfaceScalarField unevenShare((0.5 - mesh_.weights())*jump);
    unevenShare.oriented().setOriented(false);

    return
        (
            unevenShare
          + rVoidagef(sqrR) - sqr(rVoidagef(rVoidage))
        )
       *2.0*dynamicPressure*mesh_.Sf();
}


// * * * * * * * * * * * * *   Constructors   * * * * * * * * * * * * * //

Foam::interstitialInertia::interstitialInertia
(
    const volScalarField& porosityF,
    const HGSSolidThermo& solidThermo
)
:
    mesh_(porosityF.mesh()),
    pieces_(typeName, porosityF, solidThermo),
    jumpGradient_()
{
    const word scheme(mesh_.divScheme("div(phi,U)"));

    if (scheme == "bounded")
    {
        FatalErrorInFunction
            << "gasInertiaModel interstitial does not work with a bounded"
            << " scheme for div(phi,U) in system/fvSchemes: it would leave out"
            << " the pressure change where the voidage changes."
            << exit(FatalError);
    }
}


// * * * * * * * * * * * * * Member Functions  * * * * * * * * * * * * * //

Foam::tmp<Foam::fvVectorMatrix> Foam::interstitialInertia::inertia
(
    const volScalarField& rho,
    const surfaceScalarField& phi,
    volVectorField& U
)
{
    const tmp<volScalarField> trVoidage(rVoidage());
    const volScalarField& rEps = trVoidage();

    // rho U_n^2/2 of the superficial velocity
    surfaceScalarField dynamicPressure
    (
        0.5*sqr(phi/mesh_.magSf())/fvc::interpolate(rho)
    );
    dynamicPressure.oriented().setOriented(false);

    jumpGradient_ =
       -dynamicPressure
       *fv::uncorrectedSnGrad<scalar>(mesh_).snGrad(sqr(rEps)());

    return
        rEps.internalField()
       *(fvm::ddt(rho, U) + fvm::div(phi*rVoidagef(rEps), U, "div(phi,U)"))
      + fvc::div(jumpFlux(rEps, dynamicPressure));
}


Foam::tmp<Foam::surfaceScalarField> Foam::interstitialInertia::ddtCorr
(
    const volScalarField& rho,
    const volVectorField& U,
    const surfaceScalarField& phi
)
{
    return rVoidagef(rVoidage())*fvc::ddtCorr(rho, U, phi);
}


void Foam::interstitialInertia::correctFlux
(
    surfaceScalarField& phiHbyA,
    const volScalarField& rho,
    const volScalarField& rAU
) const
{
    const volScalarField rhorAU(rho*rAU);
    const surfaceScalarField jumpForce(jumpGradient_()*mesh_.magSf());

    // The cells hold the jump as their share of it; put it back on the face
    surfaceScalarField correction
    (
        fvc::interpolate(rhorAU)*jumpForce
      - fvc::flux(rhorAU*fvc::reconstruct(jumpForce))
    );

    // A patch has no jump, and its flux belongs to the boundary condition
    forAll(correction.boundaryFieldRef(), patchi)
    {
        if (!mesh_.boundary()[patchi].coupled())
        {
            correction.boundaryFieldRef()[patchi] = scalar(0);
        }
    }

    phiHbyA += correction;
}

// ************************************************************************* //
