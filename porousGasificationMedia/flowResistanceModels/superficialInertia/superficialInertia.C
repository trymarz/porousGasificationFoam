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

#include "superficialInertia.H"
#include "fvm.H"
#include "fvc.H"
#include "addToRunTimeSelectionTable.H"

// * * * * * * * * * * * * *  Static Data Members * * * * * * * * * * * * * //

namespace Foam
{
    defineTypeNameAndDebug(superficialInertia, 0);
    addToRunTimeSelectionTable(gasInertiaModel, superficialInertia, dictionary);
}


// * * * * * * * * * * * * *   Constructors   * * * * * * * * * * * * * //

Foam::superficialInertia::superficialInertia
(
    const volScalarField&,
    const HGSSolidThermo&
)
{}


// * * * * * * * * * * * * * Member Functions  * * * * * * * * * * * * * //

Foam::tmp<Foam::fvVectorMatrix> Foam::superficialInertia::inertia
(
    const volScalarField& rho,
    const surfaceScalarField& phi,
    volVectorField& U
)
{
    return fvm::ddt(rho, U) + fvm::div(phi, U);
}


Foam::tmp<Foam::surfaceScalarField> Foam::superficialInertia::ddtCorr
(
    const volScalarField& rho,
    const volVectorField& U,
    const surfaceScalarField& phi
)
{
    return fvc::ddtCorr(rho, U, phi);
}


void Foam::superficialInertia::correctFlux
(
    surfaceScalarField&,
    const volScalarField&,
    const volScalarField&
) const
{}

// ************************************************************************* //
