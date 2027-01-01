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

#include "ErgunResistance.H"
#include "addToRunTimeSelectionTable.H"

// * * * * * * * * * * * * * * Static Data Members * * * * * * * * * * * * * //

namespace Foam
{
    defineTypeNameAndDebug(ErgunResistance, 0);
    addToRunTimeSelectionTable(flowResistanceModel, ErgunResistance, dictionary);
}


// * * * * * * * * * * * * * Private Member Functions  * * * * * * * * * * * //

void Foam::ErgunResistance::readPieceSize(const dictionary& coeffs)
{
    const wordList& names = solidThermo_.composition().components();
    const dictionary& sizes = coeffs.subDict("pieceSize");

    pieceSize_.setSize(names.size());

    forAll(names, i)
    {
        pieceSize_[i] = sizes.get<scalar>(names[i]);

        if (pieceSize_[i] <= 0)
        {
            FatalIOErrorInFunction(sizes)
                << "pieceSize of " << names[i] << " must be positive, got "
                << pieceSize_[i] << exit(FatalIOError);
        }
    }
}


// * * * * * * * * * * * * * * * * Constructors  * * * * * * * * * * * * * * //

Foam::ErgunResistance::ErgunResistance
(
    const dictionary& dict,
    volScalarField& porosityF,
    const HGSSolidThermo& solidThermo
)
:
    flowResistanceModel(porosityF, solidThermo),
    A_(dict.subDict("ErgunCoeffs").getOrDefault<scalar>("A", 150)),
    B_(dict.subDict("ErgunCoeffs").getOrDefault<scalar>("B", 1.75)),
    pieces_(typeName, porosityF, solidThermo),
    pieceSize_()
{
    const dictionary& coeffs = dict.subDict("ErgunCoeffs");

    if (A_ < 0 || B_ < 0)
    {
        FatalIOErrorInFunction(coeffs)
            << "A and B must not be negative, got " << A_ << " and " << B_
            << exit(FatalIOError);
    }

    readPieceSize(coeffs);

    Info<< "    A " << A_ << ", B " << B_ << ", piece sizes [m] "
        << pieceSize_ << " of " << solidThermo.composition().components()
        << nl << endl;
}


// * * * * * * * * * * * * * * * Member Functions  * * * * * * * * * * * * * //

void Foam::ErgunResistance::addResistance(fvVectorMatrix& UEqn)
{
    const fvMesh& mesh = porosityF_.mesh();
    const scalarField& V = mesh.V();
    const scalarField& mu = mesh.lookupObject<volScalarField>("thermo:mu");
    const scalarField& rho = mesh.lookupObject<volScalarField>("rho");
    const vectorField& U = UEqn.psi();

    scalarField& diag = UEqn.diag();

    forAll(diag, celli)
    {
        // sum_i v_i and sum_i v_i/d_i of the banner
        scalar pieceVolume = 0;
        scalar volumePerSize = 0;
        forAll(pieceSize_, i)
        {
            const scalar v = pieces_.volumeFraction(i, celli);
            pieceVolume += v;
            volumePerSize += v/pieceSize_[i];
        }

        const scalar voidage = pieces_.voidage(pieceVolume, celli);

        diag[celli] +=
            V[celli]*volumePerSize
           *(A_*mu[celli]*volumePerSize + B_*rho[celli]*mag(U[celli]))
           /pow3(voidage);
    }
}

// ************************************************************************* //
