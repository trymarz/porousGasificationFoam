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
    Foam::DarcyForchheimerResistance

Description
    The resistance of a porous medium that does not change: the tensor field
    0/Df and one Forchheimer coefficient for the whole mesh. The equation and
    the key forchheimerCoeff are in fieldPorosityModel.H.


SourceFiles
    DarcyForchheimerResistance.C

\*---------------------------------------------------------------------------*/

#ifndef DarcyForchheimerResistance_H
#define DarcyForchheimerResistance_H

#include "flowResistanceModel.H"
#include "fieldPorosityModel.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{

/*---------------------------------------------------------------------------*\
                      Class DarcyForchheimerResistance Declaration
\*---------------------------------------------------------------------------*/

class DarcyForchheimerResistance
:
    public flowResistanceModel
{
    // Private data

        //- Darcy resistance tensor [1/m2], read from the start time
        volTensorField Df_;

        //- The resistance itself
        fieldPorosityModel resistance_;


public:

    //- Runtime type information
    TypeName("DarcyForchheimer");


    // Constructors

        //- Construct from porosityProperties and the solid's state
        DarcyForchheimerResistance
        (
            const dictionary& dict,
            volScalarField& porosityF,
            const HGSSolidThermo& solidThermo
        );


    //- Destructor
    virtual ~DarcyForchheimerResistance() = default;


    // Member Functions

        //- Add the resistance to the gas momentum equation
        virtual void addResistance(fvVectorMatrix& UEqn);
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
