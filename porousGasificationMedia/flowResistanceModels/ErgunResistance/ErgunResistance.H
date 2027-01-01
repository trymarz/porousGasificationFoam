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
    Foam::ErgunResistance

Description
    The resistance of a bed of pieces, which follows the bed as it burns:
    \f[
        S = - \left( A \mu \frac{(1-\varepsilon_b)^2}{\varepsilon_b^3 d^2}
          + B \rho |U| \frac{1-\varepsilon_b}{\varepsilon_b^3 d} \right) U
    \f]
    The first term is friction along the pieces, the second the losses in the
    swirls behind them. U is the superficial velocity.

    Voidage eps_b is the space between the pieces. Unlike porosityF it leaves
    out the pores inside them:
        v_i       = Y_i rhos (1 - porosityF)/rhoApparent_i
        1 - eps_b = sum_i v_i
    Size d of a mixture is the one with the same surface per volume:
        (1 - eps_b)/d = sum_i v_i/d_i
    So the resistance goes to zero with the solid, without a threshold.

        resistanceModel  Ergun;
        ErgunCoeffs
        {
            A   150;        // optional; default 150
            B   1.75;       // optional; default 1.75
            pieceSize       // [m], one entry per solidComponents entry
            {
                wood    8e-3;
                char    8e-3;
                ash     1e-3;
            }
        }

    Every solid specie needs rhoApparent (solidThermophysicalProperties). The
    run stops if the pieces fill a cell. Does not read 0/Df.


SourceFiles
    ErgunResistance.C

\*---------------------------------------------------------------------------*/

#ifndef ErgunResistance_H
#define ErgunResistance_H

#include "flowResistanceModel.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{

/*---------------------------------------------------------------------------*\
                           Class ErgunResistance Declaration
\*---------------------------------------------------------------------------*/

class ErgunResistance
:
    public flowResistanceModel
{
    // Private data

        //- Coefficient of the friction term [-]
        const scalar A_;

        //- Coefficient of the swirl term [-]
        const scalar B_;

        //- Volume of the pieces per mass of specie i, 1/rhoApparent_i [m3/kg]
        scalarList volumePerMass_;

        //- Size of the pieces of specie i [m]
        scalarList pieceSize_;


    // Private Member Functions

        //- Read volumePerMass_ and pieceSize_, stopping if any is missing
        void readPieces(const dictionary& coeffs);

        //- Stop the run: the pieces leave no space for the gas in the cell
        void refuseFullCell(const label celli, const scalar voidage) const;


public:

    //- Runtime type information
    TypeName("Ergun");


    // Constructors

        //- Construct from porosityProperties and the solid's state
        ErgunResistance
        (
            const dictionary& dict,
            volScalarField& porosityF,
            const HGSSolidThermo& solidThermo
        );


    //- Destructor
    virtual ~ErgunResistance() = default;


    // Member Functions

        //- Add the resistance to the gas momentum equation
        virtual void addResistance(fvVectorMatrix& UEqn);
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
