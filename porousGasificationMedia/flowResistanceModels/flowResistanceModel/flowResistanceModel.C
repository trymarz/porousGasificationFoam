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

#include "flowResistanceModel.H"
#include "DarcyForchheimerResistance.H"

// * * * * * * * * * * * * * * Static Data Members * * * * * * * * * * * * * //

namespace Foam
{
    defineTypeNameAndDebug(flowResistanceModel, 0);
    defineRunTimeSelectionTable(flowResistanceModel, dictionary);
}


// * * * * * * * * * * * * * * * * Constructors  * * * * * * * * * * * * * * //

Foam::flowResistanceModel::flowResistanceModel
(
    volScalarField& porosityF,
    const HGSSolidThermo& solidThermo
)
:
    porosityF_(porosityF),
    solidThermo_(solidThermo)
{}


// * * * * * * * * * * * * * * * * Selectors * * * * * * * * * * * * * * * * //

Foam::autoPtr<Foam::flowResistanceModel> Foam::flowResistanceModel::New
(
    volScalarField& porosityF,
    const HGSSolidThermo& solidThermo
)
{
    const fvMesh& mesh = porosityF.mesh();

    const IOdictionary dict
    (
        IOobject
        (
            "porosityProperties",
            mesh.time().constant(),
            mesh,
            IOobject::READ_IF_PRESENT,
            IOobject::NO_WRITE,
            false
        )
    );

    const word modelType
    (
        dict.getOrDefault<word>("resistanceModel", DarcyForchheimerResistance::typeName)
    );

    Info<< "Selecting flow resistance model " << modelType << endl;

    const auto cstrIter = dictionaryConstructorTablePtr_->cfind(modelType);

    if (!cstrIter.found())
    {
        FatalIOErrorInFunction(dict)
            << "Unknown resistanceModel " << modelType << nl << nl
            << "Valid models:" << nl
            << dictionaryConstructorTablePtr_->sortedToc()
            << exit(FatalIOError);
    }

    return cstrIter()(dict, porosityF, solidThermo);
}

// ************************************************************************* //
