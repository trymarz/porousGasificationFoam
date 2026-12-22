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
    Foam::heterogeneousPyrolysisModels::SolidFeed

Description
    The mesh feed: fresh solid that holds the mesh bed at a level (#465).

    A cellZone marks the feed layer; its top is the bed level. At the end of
    each solid step, every zone cell whose solid fraction is below the
    feed's gets fresh solid of the declared composition and temperature
    until it reaches it or, with limitApparentVolume on, until its apparent
    volume reaches maxApparentVolumeFraction, whichever comes first (#537).
    Solid is never removed there, so the feed rate is what the bed carries
    out of the zone plus what fills the room chemistry makes. The DEM, if
    any, has no part in it.

    Read from the subdictionary solidFeed of the owning model's
    coefficients; absent, the model does nothing:

        solidFeed
        {
            cellZone    feed;       // the feed layer
            Y           { Ywood 0.9; Ymoisture 0.1; }  // every solid specie
            porosity    0.6;        // of a freshly filled cell
            T           300;        // [K]
        }

    Mass and enthalpy are booked: fedMass(), fedEnthalpy(). The enthalpy
    carried is Cp_feed(T) T per kg, the convention of a declaring patch.

    Field access:
      reads   porosity, Ym, the packing cap, the solid thermo;
      writes  Ym, Ys, solidH, Ts of the fed cells, the solid thermo
              (correct()) and porosity (constraint).

SourceFiles
    solidFeed.C

\*---------------------------------------------------------------------------*/

#ifndef solidFeed_H
#define solidFeed_H

#include "fvMesh.H"
#include "volFields.H"
#include "PtrList.H"
#include "HGSSolidThermo.H"
#include "solidFields.H"
#include "solidDiagnostics.H"
#include "solidPacking.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
namespace heterogeneousPyrolysisModels
{

/*---------------------------------------------------------------------------*\
                          Class SolidFeed Declaration
\*---------------------------------------------------------------------------*/

class SolidFeed
{
    // Private data

        const fvMesh& mesh_;

        HGSSolidThermo& thermo_;

        volScalarField& T_;

        const volScalarField& rho_;

        PtrList<volScalarField>& Ym_;

        PtrList<volScalarField>& Ys_;

        volScalarField& solidH_;

        volScalarField& porosity_;

        const SolidState& solidState_;

        const SolidDiagnostics& solidDiagnostics_;

        //- The cap on the apparent volume, if it acts
        const SolidPacking& solidPacking_;

        //- Whether a solidFeed subdictionary was given
        bool active_;

        //- The feed layer's cells on this rank
        labelList cells_;

        //- Feed composition, in the mixture's specie order
        scalarList Yfeed_;

        //- Solid fraction of a freshly filled cell, 1 - porosity
        scalar alphaFeed_;

        //- Feed temperature [K]
        scalar Tfeed_;

        //- Skeletal density [kg/m3] and enthalpy [J/kg] of the feed
        scalar rhoFeed_;
        scalar hFeed_;

        //- Apparent volume of the feed [m3/kg]; zero when the cap is off
        scalar apparentVolumeFeed_;

        //- Totals since the run started [kg], [J]
        scalar fedMass_;
        scalar fedEnthalpy_;


    // Private Member Functions

        void readFeed(const dictionary& dict);

        //- Stops the run if fresh feed is packed above the apparent cap
        void checkApparentPacking(const dictionary& dict) const;

        //- Feed mass that tops up a cell, per cell volume [kg/m3]; zero or
        //  negative when the cell has no room for it
        scalar topUp(const label cellI) const;

        //- Ts from the cell's enthalpy and mass, at its new composition
        scalar cellTemperature(const label cellI, const scalar H) const;

        SolidFeed(const SolidFeed&);
        void operator=(const SolidFeed&);


public:

    // Constructors

        SolidFeed
        (
            const dictionary& coeffs,
            const SolidFields& solid,
            const SolidDiagnostics& solidDiagnostics,
            const SolidPacking& solidPacking
        );


    //- Destructor
    ~SolidFeed();


    // Member Functions

        bool active() const
        {
            return active_;
        }

        //- Top up the feed layer; true if any rank fed a cell
        bool feed();

        //- Solid mass fed since the run started [kg]
        scalar fedMass() const
        {
            return fedMass_;
        }

        //- Solid enthalpy fed since the run started [J]
        scalar fedEnthalpy() const
        {
            return fedEnthalpy_;
        }
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace heterogeneousPyrolysisModels
} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
