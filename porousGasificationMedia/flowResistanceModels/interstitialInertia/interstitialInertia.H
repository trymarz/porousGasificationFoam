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
    Foam::interstitialInertia

Description
    The inertia of a gas that moves between the pieces at U/eps_b, where eps_b
    is the voidage of bedPieces.H:
    \f[
        \frac{1}{\varepsilon_b} \left[ \frac{\partial (\rho U)}{\partial t}
          + \nabla\cdot\left(\frac{\phi U}{\varepsilon_b}\right) \right]
    \f]
    It is the volume-averaged momentum equation divided by eps_b, so that the
    pressure gradient stays as it is. Equal to superficial where there is no
    solid. Works with every resistanceModel.

    1/eps_b on a face is the mean of its two cells. At a jump of eps_b the
    pressure then changes by Bernoulli's rho (U/eps_b)^2/2 on any mesh, without
    the swirl loss of a sudden opening. A boundary patch has the voidage of
    its cell. A bounded scheme for div(phi,U) would drop the jump: it stops
    the run.


SourceFiles
    interstitialInertia.C

\*---------------------------------------------------------------------------*/

#ifndef interstitialInertia_H
#define interstitialInertia_H

#include "gasInertiaModel.H"
#include "bedPieces.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{

/*---------------------------------------------------------------------------*\
                    Class interstitialInertia Declaration
\*---------------------------------------------------------------------------*/

class interstitialInertia
:
    public gasInertiaModel
{
    // Private data

        //- The mesh
        const fvMesh& mesh_;

        //- The pieces of the bed
        const bedPieces pieces_;


    // Private Member Functions

        //- 1/eps_b of the cells, with the patches coupled
        tmp<volScalarField> rVoidage() const;

        //- 1/eps_b of the faces, the mean of the two cells
        tmp<surfaceScalarField> rVoidagef(const volScalarField& rVoidage) const;


public:

    //- Runtime type information
    TypeName("interstitial");


    // Constructors

        //- Construct from the solid's state
        interstitialInertia
        (
            const volScalarField& porosityF,
            const HGSSolidThermo& solidThermo
        );


    //- Destructor
    virtual ~interstitialInertia() = default;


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
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
