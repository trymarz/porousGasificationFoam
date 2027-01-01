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

void Foam::ErgunResistance::readPieces(const dictionary& coeffs)
{
    const basicSolidMixture& mixture = solidThermo_.composition();
    const wordList& names = mixture.components();
    const dictionary& sizes = coeffs.subDict("pieceSize");

    volumePerMass_.setSize(names.size());
    pieceSize_.setSize(names.size());

    forAll(names, i)
    {
        const scalar rhoApparent = mixture.rhoApparent(i);

        if (rhoApparent <= 0)
        {
            FatalErrorInFunction
                << "resistanceModel Ergun needs the space between the pieces,"
                << " but solid specie " << names[i] << " has no rhoApparent"
                << " [kg/m3] in constant/solidThermophysicalProperties"
                << " (density subdictionary)." << exit(FatalError);
        }

        volumePerMass_[i] = 1.0/rhoApparent;
        pieceSize_[i] = sizes.get<scalar>(names[i]);

        if (pieceSize_[i] <= 0)
        {
            FatalIOErrorInFunction(sizes)
                << "pieceSize of " << names[i] << " must be positive, got "
                << pieceSize_[i] << exit(FatalIOError);
        }
    }
}


void Foam::ErgunResistance::refuseFullCell
(
    const label celli,
    const scalar voidage
) const
{
    FatalErrorInFunction
        << "The pieces leave no space for the gas in cell " << celli << " at "
        << porosityF_.mesh().C()[celli] << ", t = "
        << porosityF_.time().timeName() << ": voidage " << voidage << nl
        << "Check rhoApparent of the solids and porosityF, or cap the packing"
        << " with solidRegimes/maxApparentVolumeFraction."
        << exit(FatalError);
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
    volumePerMass_(),
    pieceSize_()
{
    const dictionary& coeffs = dict.subDict("ErgunCoeffs");

    if (A_ < 0 || B_ < 0)
    {
        FatalIOErrorInFunction(coeffs)
            << "A and B must not be negative, got " << A_ << " and " << B_
            << exit(FatalIOError);
    }

    readPieces(coeffs);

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

    const scalarField& rhos = solidThermo_.rho();
    const PtrList<volScalarField>& Y = solidThermo_.composition().Y();

    scalarField& diag = UEqn.diag();

    forAll(diag, celli)
    {
        const scalar solidMass = rhos[celli]*(1.0 - porosityF_[celli]);

        // sum_i v_i and sum_i v_i/d_i of the banner
        scalar pieceVolume = 0;
        scalar volumePerSize = 0;
        forAll(Y, i)
        {
            const scalar v = solidMass*Y[i][celli]*volumePerMass_[i];
            pieceVolume += v;
            volumePerSize += v/pieceSize_[i];
        }

        const scalar voidage = 1.0 - pieceVolume;

        if (voidage <= 0)
        {
            refuseFullCell(celli, voidage);
        }

        diag[celli] +=
            V[celli]*volumePerSize
           *(A_*mu[celli]*volumePerSize + B_*rho[celli]*mag(U[celli]))
           /pow3(voidage);
    }
}

// ************************************************************************* //
