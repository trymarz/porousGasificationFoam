/*---------------------------------------------------------------------------*\
  =========                 |
  \\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\    /   O peration     |
    \\  /    A nd           | Copyright held by original author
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
    Foam::heterogeneousPyrolysisModels::ColumnSolidVelocity

Description
    A solid velocity Us that follows the solid left, without DEM (#494).

    The cells must line up in columns along the descent direction, g by
    default (a blockMesh grid), on one rank. The bed is counted in particle
    (envelope) volume, E = alphaApparent = sum_i Ym_i/rhoApparent_i, the
    sum the packing cap uses (SolidPacking), so char that keeps its
    particle size is not taken for empty space. It is packed a little below
    that cap, so the solid flux limiter does not act on a settled bed:

        EPack = packingTargetFractionOfCap * solidRegimes/packingFraction

    Each step the downward envelope volume flux Q is swept up every column
    from its bottom face:

        Q_top = Q_bottom - (sum_i RRs_i/rhoApparent_i) V + (EPack - E) V/tau

    The middle term is the envelope volume chemistry removed in the cell;
    the last relaxes the cell's E to the packing EPack. The bottom face
    withdraws Q = withdrawalVelocity A EPack; the top face then admits
    whatever the column needs. A face's bulk velocity is Q/(A EPack).

    Read from the subdictionary columnSolidVelocity of the owning model's
    coefficients; absent, Us stays the field read from 0/Us:

        columnSolidVelocity
        {
            relaxationTime        10;     // tau [s]
            withdrawalVelocity    2e-5;   // at the bottom faces [m/s]
            direction             (0 0 -1);  // optional; default g
            packingTargetFractionOfCap  0.99; // optional; default 0.99,
                                              // above 0 and below 1
        }

    Field access:
      reads   Ym, the chemistry's RRs, g, and from SolidPacking
              packingFraction and 1/rhoApparent_i;
      writes  Us (cells: the mean of its two faces) and the face flux
              the solid flux limiter starts from.

SourceFiles
    columnSolidVelocity.C

\*---------------------------------------------------------------------------*/

#ifndef columnSolidVelocity_H
#define columnSolidVelocity_H

#include "fvMesh.H"
#include "volFields.H"
#include "surfaceFields.H"
#include "solidFields.H"
#include "solidPacking.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
namespace heterogeneousPyrolysisModels
{

/*---------------------------------------------------------------------------*\
                    Class ColumnSolidVelocity Declaration
\*---------------------------------------------------------------------------*/

class ColumnSolidVelocity
{
    // Private data

        const fvMesh& mesh_;

        const PtrList<volScalarField>& Ym_;

        const porousThermoSolidChemistryModel<HGSSolidThermo>& chemistry_;

        //- The packing cap, whose sum and packingFraction this model uses
        const SolidPacking& packing_;

        //- The solver's Us, which this model sets
        volVectorField& Us_;

        //- Whether a columnSolidVelocity subdictionary was given
        bool active_;

        //- Packing EPack = packingTargetFractionOfCap*packingFraction [-]
        scalar EPack_;

        //- Relaxation time tau [s]
        scalar tau_;

        //- Bed velocity at the bottom faces [m/s]
        scalar withdrawalVelocity_;

        //- Unit descent direction
        vector gHat_;

        //- Each column's cells, bottom to top
        labelListList columns_;

        //- Each cell's bottom and top face (mesh face labels)
        labelList bottomFace_;
        labelList topFace_;

        //- Bulk volumetric face flux along Sf [m3/s]
        surfaceScalarField phi_;


    // Private Member Functions

        void readCoeffs(const dictionary& dict);

        //- Finds each cell's faces along the descent and chains them into columns
        //  FatalError on any cell whose faces do not line up with it.
        void buildColumns();

        //- Sets the face flux of mesh face faceI from Q [m3/s, downward]
        void setFaceFlux(const label faceI, const scalar Q);

        ColumnSolidVelocity(const ColumnSolidVelocity&);
        void operator=(const ColumnSolidVelocity&);


public:

    // Constructors

        ColumnSolidVelocity
        (
            const dictionary& coeffs,
            const SolidFields& solid,
            const SolidPacking& packing
        );


    // Member Functions

        bool active() const
        {
            return active_;
        }

        //- Sweeps the columns with this step's RRs and sets Us
        void update();

        //- The face flux the last update() set [m3/s]
        const surfaceScalarField& phi() const
        {
            return phi_;
        }
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace heterogeneousPyrolysisModels
} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
