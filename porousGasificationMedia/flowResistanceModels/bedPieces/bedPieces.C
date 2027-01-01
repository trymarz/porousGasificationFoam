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

#include "bedPieces.H"

// * * * * * * * * * * * * *   Constructors   * * * * * * * * * * * * * //

Foam::bedPieces::bedPieces
(
    const word& modelName,
    const volScalarField& porosityF,
    const HGSSolidThermo& solidThermo
)
:
    porosityF_(porosityF),
    solidThermo_(solidThermo),
    volumePerMass_(solidThermo.composition().components().size())
{
    const basicSolidMixture& mixture = solidThermo_.composition();

    forAll(volumePerMass_, i)
    {
        const scalar rhoApparent = mixture.rhoApparent(i);

        if (rhoApparent <= 0)
        {
            FatalErrorInFunction
                << "The model " << modelName << " in"
                << " constant/porosityProperties needs the space between the"
                << " pieces, but solid specie " << mixture.components()[i]
                << " has no rhoApparent [kg/m3] in"
                << " constant/solidThermophysicalProperties"
                << " (density subdictionary)." << exit(FatalError);
        }

        volumePerMass_[i] = 1.0/rhoApparent;
    }
}


// * * * * * * * * * * * * * Member Functions  * * * * * * * * * * * * * //

Foam::scalar Foam::bedPieces::voidage
(
    const scalar pieceVolume,
    const label celli
) const
{
    const scalar voidage = 1.0 - pieceVolume;

    if (voidage <= 0)
    {
        FatalErrorInFunction
            << "The pieces leave no space for the gas in cell " << celli
            << " at " << porosityF_.mesh().C()[celli] << ", t = "
            << porosityF_.time().timeName() << ": voidage " << voidage << nl
            << "Check rhoApparent of the solids and porosityF, or cap the"
            << " packing with solidRegimes/maxApparentVolumeFraction."
            << exit(FatalError);
    }

    return voidage;
}


Foam::scalar Foam::bedPieces::voidage(const label celli) const
{
    scalar pieceVolume = 0;
    forAll(volumePerMass_, i)
    {
        pieceVolume += volumeFraction(i, celli);
    }

    return voidage(pieceVolume, celli);
}

// ************************************************************************* //
