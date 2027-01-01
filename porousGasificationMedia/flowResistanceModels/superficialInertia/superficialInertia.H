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
    Foam::superficialInertia

Description
    The inertia of a gas that moves at the superficial velocity U, as if no
    solid took up space:
    \f[
        \frac{\partial (\rho U)}{\partial t} + \nabla\cdot(\phi U)
    \f]
    Right where the gas is slow or there is no solid. The default.


SourceFiles
    superficialInertia.C

\*---------------------------------------------------------------------------*/

#ifndef superficialInertia_H
#define superficialInertia_H

#include "gasInertiaModel.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{

/*---------------------------------------------------------------------------*\
                     Class superficialInertia Declaration
\*---------------------------------------------------------------------------*/

class superficialInertia
:
    public gasInertiaModel
{
public:

    //- Runtime type information
    TypeName("superficial");


    // Constructors

        //- Construct; the solid is not used
        superficialInertia
        (
            const volScalarField& porosityF,
            const HGSSolidThermo& solidThermo
        );


    //- Destructor
    virtual ~superficialInertia() = default;


    // Member Functions

        //- Inertia terms of the gas momentum equation; U is superficial
        virtual tmp<fvVectorMatrix> inertia
        (
            const volScalarField& rho,
            const surfaceScalarField& phi,
            volVectorField& U
        );

        //- fvc::ddtCorr(rho, U, phi) of pcEqn.H, weighted like the change in
        //  time in inertia()
        virtual tmp<surfaceScalarField> ddtCorr
        (
            const volScalarField& rho,
            const volVectorField& U,
            const surfaceScalarField& phi
        );

        //- Correct the flux without the pressure, phiHbyA of pEqn.H and
        //  pcEqn.H, for the part of inertia() that acts on faces
        virtual void correctFlux
        (
            surfaceScalarField& phiHbyA,
            const volScalarField& rho,
            const volScalarField& rAU
        ) const;
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
