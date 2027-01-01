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
    Foam::gasInertiaModel

Description
    Base class of the models for the inertia of the gas in the gas momentum
    equation (UEqn.H): its change in time and the momentum it carries along.
    Selected by gasInertiaModel in constant/porosityProperties; without the
    key or the file the model is superficial.

        gasInertiaModel  interstitial;


SourceFiles
    gasInertiaModel.C

\*---------------------------------------------------------------------------*/

#ifndef gasInertiaModel_H
#define gasInertiaModel_H

#include "volFields.H"
#include "surfaceFields.H"
#include "fvMatrices.H"
#include "runTimeSelectionTables.H"
#include "HGSSolidThermo.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{

/*---------------------------------------------------------------------------*\
                      Class gasInertiaModel Declaration
\*---------------------------------------------------------------------------*/

class gasInertiaModel
{
public:

    //- Runtime type information
    TypeName("gasInertiaModel");

    declareRunTimeSelectionTable
    (
        autoPtr,
        gasInertiaModel,
        dictionary,
        (
            const volScalarField& porosityF,
            const HGSSolidThermo& solidThermo
        ),
        (porosityF, solidThermo)
    );


    // Constructors

        //- Default construct
        gasInertiaModel() = default;

        //- No copy construct
        gasInertiaModel(const gasInertiaModel&) = delete;

        //- No copy assignment
        void operator=(const gasInertiaModel&) = delete;


    //- Selector; reads constant/porosityProperties if present
    static autoPtr<gasInertiaModel> New
    (
        const volScalarField& porosityF,
        const HGSSolidThermo& solidThermo
    );


    //- Destructor
    virtual ~gasInertiaModel() = default;


    // Member Functions

        //- Inertia terms of the gas momentum equation; U is superficial
        virtual tmp<fvVectorMatrix> inertia
        (
            const volScalarField& rho,
            const surfaceScalarField& phi,
            volVectorField& U
        ) = 0;

        //- fvc::ddtCorr(rho, U, phi) of pcEqn.H, weighted like the change in
        //  time in inertia()
        virtual tmp<surfaceScalarField> ddtCorr
        (
            const volScalarField& rho,
            const volVectorField& U,
            const surfaceScalarField& phi
        ) = 0;

        //- Correct the flux without the pressure, phiHbyA of pEqn.H and
        //  pcEqn.H, for the part of inertia() that acts on faces
        virtual void correctFlux
        (
            surfaceScalarField& phiHbyA,
            const volScalarField& rho,
            const volScalarField& rAU
        ) const = 0;
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
