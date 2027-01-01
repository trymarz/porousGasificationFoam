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

Class
    Foam::bedPieces

Description
    The pieces of the solid and the space between them, for the models of the
    gas momentum:
        v_i   = Y_i rhos (1 - porosityF)/rhoApparent_i   volume of specie i
        eps_b = 1 - sum_i v_i                            voidage
    Unlike porosityF the voidage leaves out the pores inside the pieces. Every
    solid specie needs rhoApparent (solidThermophysicalProperties).


SourceFiles
    bedPieces.C

\*---------------------------------------------------------------------------*/

#ifndef bedPieces_H
#define bedPieces_H

#include "volFields.H"
#include "HGSSolidThermo.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{

/*---------------------------------------------------------------------------*\
                         Class bedPieces Declaration
\*---------------------------------------------------------------------------*/

class bedPieces
{
    // Private data

        //- Gas volume fraction, pores inside the pieces included [-]
        const volScalarField& porosityF_;

        //- Solid thermo; owns the solid density and mass fractions
        const HGSSolidThermo& solidThermo_;

        //- Volume of the pieces per mass of specie i, 1/rhoApparent_i [m3/kg]
        scalarList volumePerMass_;


public:

    // Constructors

        //- Construct for the model named in the message if rhoApparent misses
        bedPieces
        (
            const word& modelName,
            const volScalarField& porosityF,
            const HGSSolidThermo& solidThermo
        );

        //- No copy construct
        bedPieces(const bedPieces&) = delete;

        //- No copy assignment
        void operator=(const bedPieces&) = delete;


    // Member Functions

        //- Volume of the pieces of specie i per volume of the cell [-]
        inline scalar volumeFraction(const label i, const label celli) const
        {
            return
                solidThermo_.rho()[celli]*(1.0 - porosityF_[celli])
               *solidThermo_.composition().Y()[i][celli]*volumePerMass_[i];
        }

        //- Voidage for the given volume of all pieces; stops the run if the
        //  pieces leave no space for the gas
        scalar voidage(const scalar pieceVolume, const label celli) const;

        //- Voidage of a cell [-]
        scalar voidage(const label celli) const;
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
