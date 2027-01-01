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
    Foam::flowResistanceModel

Description
    Base class of the models for the resistance of the solid to the gas, a
    sink in the gas momentum equation (UEqn.H). Selected by resistanceModel
    in constant/porosityProperties; without the key or the file the model is
    DarcyForchheimer.

        resistanceModel  Ergun;
        ErgunCoeffs { ... }


SourceFiles
    flowResistanceModel.C

\*---------------------------------------------------------------------------*/

#ifndef flowResistanceModel_H
#define flowResistanceModel_H

#include "volFields.H"
#include "fvMatrices.H"
#include "runTimeSelectionTables.H"
#include "HGSSolidThermo.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{

/*---------------------------------------------------------------------------*\
                    Class flowResistanceModel Declaration
\*---------------------------------------------------------------------------*/

class flowResistanceModel
{
protected:

    // Protected data

        //- Gas volume fraction, pores inside the pieces included [-]
        volScalarField& porosityF_;

        //- Solid thermo; owns the solid density and mass fractions
        const HGSSolidThermo& solidThermo_;


public:

    //- Runtime type information
    TypeName("flowResistanceModel");

    //- dict is porosityProperties, empty when the case has none
    declareRunTimeSelectionTable
    (
        autoPtr,
        flowResistanceModel,
        dictionary,
        (
            const dictionary& dict,
            volScalarField& porosityF,
            const HGSSolidThermo& solidThermo
        ),
        (dict, porosityF, solidThermo)
    );


    // Constructors

        //- Construct from the solid's state
        flowResistanceModel
        (
            volScalarField& porosityF,
            const HGSSolidThermo& solidThermo
        );

        //- No copy construct
        flowResistanceModel(const flowResistanceModel&) = delete;

        //- No copy assignment
        void operator=(const flowResistanceModel&) = delete;


    //- Selector; reads constant/porosityProperties if present
    static autoPtr<flowResistanceModel> New
    (
        volScalarField& porosityF,
        const HGSSolidThermo& solidThermo
    );


    //- Destructor
    virtual ~flowResistanceModel() = default;


    // Member Functions

        //- Add the resistance to the gas momentum equation
        virtual void addResistance(fvVectorMatrix& UEqn) = 0;
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
