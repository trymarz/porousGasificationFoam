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
    Foam::heterogeneousPyrolysisModels::SolidPacking

Description
    How full a cell is with particles: the apparent (envelope) volume
    fraction alphaApparent = sum_i Ym_i/rhoApparent_i, and the cap on it,
    solidRegimes/maxApparentVolumeFraction (#520). The same measure as
    lambdaMode apparentVolume, so the FVM packing and the DEM shrink rate
    agree. The cap is an FVM transport rule; YADE does not set it.

    The skeletal fraction sum_i Ym_i/rho_i stays capped by
    maxSkeletalVolumeFraction, always, the backstop for the gas equations.
    With limitApparentVolume on, SolidFluxLimiter judges room in both, the
    tighter binding. maxApparentVolumeFraction < maxSkeletalVolumeFraction.

        solidRegimes
        {
            limitApparentVolume          on;    // on | off; required once the solid moves
            maxApparentVolumeFraction    0.6;   // required when on
        }

    limitApparentVolume has no default. Start-up stops if Us is nonzero
    without it, and so does the first step whose solid flux is nonzero (a
    DEM Us, a feed). When on, every solid specie needs rhoApparent, and no
    cell may start above the cap; moisture counts like any other specie.
    When off, only the skeletal cap acts and rhoApparent is not read here.

    Field access:
      reads   Ym, Us, the solid composition's rhoApparent;
      writes  alphaApparent (its own, written at write times).

SourceFiles
    solidPacking.C

\*---------------------------------------------------------------------------*/

#ifndef solidPacking_H
#define solidPacking_H

#include "fvMesh.H"
#include "volFields.H"
#include "surfaceFields.H"
#include "PtrList.H"
#include "Switch.H"
#include "solidFields.H"
#include "solidDiagnostics.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
namespace heterogeneousPyrolysisModels
{

/*---------------------------------------------------------------------------*\
                        Class SolidPacking Declaration
\*---------------------------------------------------------------------------*/

class SolidPacking
{
    // Private data

        //- Mesh the solid fields live on
        const fvMesh& mesh_;

        //- Solid specie mass concentrations [kg/m3]
        const PtrList<volScalarField>& Ym_;

        //- Solid regimes, for maxSkeletalVolumeFraction and the check slack
        const SolidState& solidState_;

        //- Fail-fast guards, for the abort report
        const SolidDiagnostics& solidDiagnostics_;

        //- Whether solidRegimes sets limitApparentVolume at all
        bool limitApparentVolumeSet_;

        //- limitApparentVolume: whether the apparent-volume cap acts
        bool limitApparentVolume_;

        //- Cap on alphaApparent [-]; negative when the key is absent
        scalar maxApparentVolumeFraction_;

        //- Apparent volume per mass, 1/rhoApparent_i [m3/kg]
        scalarList apparentVolumePerMass_;

        //- sum_i Ym_i/rhoApparent_i [-]; zero when the cap is off
        //  Mutable: the guard refreshes it, as output only.
        mutable volScalarField alphaApparent_;


    // Private member functions

        //- Disallow default bitwise copy construct
        SolidPacking(const SolidPacking&);

        //- Disallow default bitwise assignment
        void operator=(const SolidPacking&);

        //- Reads 1/rhoApparent_i, stopping if any is missing
        void readApparentDensities(const SolidFields& solid);

        //- Stops the run when the solid moves without limitApparentVolume
        void refuseMovingWithoutSwitch(const word& what) const;

        //- Checks maxApparentVolumeFraction against the other thresholds
        void checkCap(const dictionary& regimes) const;


public:

    // Constructors

        //- Construct from the owning model's coefficients; runs the
        //  start-up checks
        SolidPacking
        (
            const dictionary& coeffs,
            const SolidFields& solid,
            const SolidDiagnostics& solidDiagnostics
        );


    //- Destructor
    ~SolidPacking();


    // Member Functions

        //- Whether the apparent-volume cap acts (limitApparentVolume on)
        bool capped() const
        {
            return limitApparentVolume_;
        }

        //- The cap on alphaApparent [-]
        scalar maxApparentVolumeFraction() const
        {
            return maxApparentVolumeFraction_;
        }

        //- Apparent volume per mass of each specie, 1/rhoApparent_i [m3/kg]
        const scalarList& apparentVolumePerMass() const
        {
            return apparentVolumePerMass_;
        }

        //- sum_i Y_i/rhoApparent_i for the given per-specie fields
        tmp<volScalarField> apparentFraction
        (
            const PtrList<volScalarField>& Y
        ) const;

        //- sum_i Ym_i/rhoApparent_i in one cell, from the current Ym
        scalar apparentFraction(const label cellI) const;

        //- Stops the run if solid crosses a face without limitApparentVolume
        void requireSwitchForFlux(const surfaceScalarField& phiSolid) const;

        //- Recomputes alphaApparent from Ym and aborts if any cell is above
        //  maxApparentVolumeFraction beyond the check slack
        void guardPacking(const word& stage) const;
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace heterogeneousPyrolysisModels
} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
