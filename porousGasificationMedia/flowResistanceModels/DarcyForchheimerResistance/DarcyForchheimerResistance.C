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

#include "DarcyForchheimerResistance.H"
#include "addToRunTimeSelectionTable.H"

// * * * * * * * * * * * * * * Static Data Members * * * * * * * * * * * * * //

namespace Foam
{
    defineTypeNameAndDebug(DarcyForchheimerResistance, 0);
    addToRunTimeSelectionTable
    (
        flowResistanceModel,
        DarcyForchheimerResistance,
        dictionary
    );
}


// * * * * * * * * * * * * * * * * Constructors  * * * * * * * * * * * * * * //

Foam::DarcyForchheimerResistance::DarcyForchheimerResistance
(
    const dictionary&,
    volScalarField& porosityF,
    const HGSSolidThermo& solidThermo
)
:
    flowResistanceModel(porosityF, solidThermo),
    Df_
    (
        IOobject
        (
            "Df",
            porosityF.time().timeName(),
            porosityF.mesh(),
            IOobject::MUST_READ,
            IOobject::AUTO_WRITE
        ),
        porosityF.mesh()
    ),
    resistance_(porosityF.mesh(), porosityF)
{}


// * * * * * * * * * * * * * * * Member Functions  * * * * * * * * * * * * * //

void Foam::DarcyForchheimerResistance::addResistance(fvVectorMatrix& UEqn)
{
    resistance_.addResistance(UEqn, Df_);
}

// ************************************************************************* //
