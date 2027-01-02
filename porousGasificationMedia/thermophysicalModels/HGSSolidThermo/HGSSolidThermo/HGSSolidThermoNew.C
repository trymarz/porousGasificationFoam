/*---------------------------------------------------------------------------*\
  =========                 |
  \\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\    /   O peration     | Website:  https://openfoam.org
    \\  /    A nd           | Copyright (C) 2011-2019 OpenFOAM Foundation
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

#include "HGSSolidThermo.H"


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

Foam::autoPtr<Foam::HGSSolidThermo> Foam::HGSSolidThermo::New
(
    const fvMesh& mesh,
    const dictionary& dict,
    const PtrList<volScalarField>& gasPhaseGases
)
{
    //if (debug)
    {
        Info<< "HGSSolidThermo::New(const fvMesh&, const dictionary&, PtrList<volScalarField>& gasPhaseGases): "
            << "constructing HGSSolidThermo"
            << endl;
    }

    const word thermoType = dict.get<word>("thermoType");

    auto cstrIter =
        gasPhaseConstructorTablePtr_->find(thermoType);

    if (cstrIter == gasPhaseConstructorTablePtr_->end())
    {
        FatalErrorIn
        (
            "HGSSolidThermo::New(const fvMesh&, const dictionary&, PtrList<volScalarField>& gasPhaseGases)"
        )   << "Unknown solidThermo type " << thermoType
            << endl << endl
            << "Valid solidThermo types are :" << endl
            << gasPhaseConstructorTablePtr_->toc()
            << exit(FatalError);
    }

    return autoPtr<HGSSolidThermo>(cstrIter()(mesh, dict, gasPhaseGases));
}

// ************************************************************************* //
