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
    Foam::heterogeneousPyrolysisModels::SolidFluxLimiter

Description
    Scales the shared solid face flux so it never asks a cell for more
    mass than it holds (donor limit) or more volume than it has room for
    (receiver limit). See solidDonorLimit(), solidReceiverLimit() and
    sweepFluxScale() for the two bounds and how the sweeps combine them.

    Owned directly by volPyrolysis (like SolidEnergy) - no runtime
    selection, since only one limiter algorithm exists.

    Field access (model):
      reads   Us, Ym (patches refreshed by volPyrolysis), rho, Ts, the
              chemistry's RRs and RRpor, the SolidState thresholds;
      writes  nothing: limit() returns the flux volPyrolysis stores.

SourceFiles
    solidFluxLimiter.C

\*---------------------------------------------------------------------------*/

#ifndef solidFluxLimiter_H
#define solidFluxLimiter_H

#include "fvMesh.H"
#include "volFields.H"
#include "surfaceFields.H"
#include "PtrList.H"
#include "Switch.H"
#include "HGSSolidThermo.H"
#include "porousThermoSolidChemistryModel.H"
#include "solidState.H"
#include "solidFields.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
namespace heterogeneousPyrolysisModels
{

/*---------------------------------------------------------------------------*\
                     Class SolidFluxLimiter Declaration
\*---------------------------------------------------------------------------*/

class SolidFluxLimiter
{
    // Private data

        //- Mesh the solid fields live on
        const fvMesh& mesh_;

        //- Run time, for deltaT and the field name stamp
        const Time& time_;

        //- Solid velocity; source of the unlimited flux
        const volVectorField& Us_;

        //- Solid specie mass concentrations [kg/m3]
        //  volPyrolysis refreshes their patches before limit() reads them.
        const PtrList<volScalarField>& Ym_;

        //- Solid skeletal density [kg/m3]
        const volScalarField& rho_;

        //- Solid temperature [K], for the chemistry porosity source
        const volScalarField& T_;

        //- Solid chemistry, for RRs(i) and RRpor(T)
        const porousThermoSolidChemistryModel<HGSSolidThermo>& chemistry_;

        //- Owning model's active flag, re-read each call
        const Switch& active_;

        //- Switch for advecting the solid fields by Us (advectSolidFields,
        //  default true). False zeroes the solid flux, so Ym/enthalpy/porosity change
        //  by chemistry only.
        Switch advectSolidFields_;

        //- Number of limiter sweeps (nSolidFluxLimiterCorrectors, default 3)
        //  Each sweep re-reads the last one's budgets (see sweepFluxScale()).
        //  Zero disables limiting.
        label nSolidFluxLimiterCorrectors_;

        //- Solid regimes: the cap maxSolidFraction and the slack the
        //  sweep residual is judged with. Lower maxSolidFraction to stop
        //  inflow at a looser packing.
        const SolidState& solidState_;

        //- Face flux that replaces Us's when set (columnSolidVelocity)
        const surfaceScalarField* prescribedFlux_;


    // Private member functions

        //- Disallow default bitwise copy construct
        SolidFluxLimiter(const SolidFluxLimiter&);

        //- Disallow default bitwise assignment
        void operator=(const SolidFluxLimiter&);

        //- Unlimited solid volumetric face flux [m3/s], from Us
        //  limit() scales this down into the flux transport actually uses.
        tmp<surfaceScalarField> solidVolFlux() const;

        //- Sums the (scaled) flux leaving/entering each cell
        //  Both sums positive. Rank-local; includes coupled faces.
        void accumulateFaceFlux
        (
            const surfaceScalarField& phi,
            const surfaceScalarField& fluxScale,
            scalarField& sumOut,
            scalarField& sumIn
        ) const;

        //- Builds the per-specie and total flux/chemistry budgets used
        //  below (alphaS, RRpor included)
        void solidFluxBudgets
        (
            const surfaceScalarField& phiSolid,
            PtrList<surfaceScalarField>& phiYm,
            PtrList<volScalarField>& RRsolid,
            tmp<surfaceScalarField>& tPhiYmTotal,
            tmp<surfaceScalarField>& tPhiSolidVol,
            tmp<volScalarField>& tAlphaS,
            tmp<volScalarField>& tRRpor
        ) const;

        //- Per-cell cap on outgoing flux: can't give away more of a
        //  specie than it holds, keeping Ym_i >= 0. With credit, flux
        //  arriving this sweep may leave again the same sweep.
        void solidDonorLimit
        (
            const PtrList<surfaceScalarField>& phiYm,
            const PtrList<volScalarField>& RRsolid,
            const surfaceScalarField& fluxScale,
            const bool credit,
            scalarField& donorScale
        ) const;

        //- Per-cell cap on incoming flux: can't receive more solid
        //  volume than its room below maxSolidFraction.
        //  Credit adds the cell's own outflow back as extra room.
        //  Gap: only internal and coupled faces are scaled, so solid
        //  arriving across an inlet patch can still push a cell past
        //  maxSolidFraction - the owning model's guard catches it there.
        void solidReceiverLimit
        (
            const surfaceScalarField& phiSolidVol,
            const volScalarField& alphaS,
            const volScalarField& RRpor,
            const surfaceScalarField& fluxScale,
            const bool credit,
            scalarField& receiverScale
        ) const;

        //- Sets each face's scale factor to the tighter of its two ends
        //  Keeps mass conserved: what can't move stays with the donor.
        //  fluxScale slices allFluxScale, which the coupled-patch sync uses.
        void applySolidFaceLimit
        (
            const surfaceScalarField& phiYmTotal,
            const scalarField& donorScale,
            const scalarField& receiverScale,
            scalarField& allFluxScale,
            surfaceScalarField& fluxScale
        ) const;

        //- Runs the donor/receiver sweeps; the last, uncredited one sets
        //  the face scale factors in fluxScale (a slice of allFluxScale)
        void sweepFluxScale
        (
            const PtrList<surfaceScalarField>& phiYm,
            const PtrList<volScalarField>& RRsolid,
            const surfaceScalarField& phiYmTotal,
            const surfaceScalarField& phiSolidVol,
            const volScalarField& alphaS,
            const volScalarField& RRpor,
            scalarField& allFluxScale,
            surfaceScalarField& fluxScale
        ) const;

        //- Scales phiSolid by the face factors the sweeps leave, and
        //  reports what was limited
        void scaleToBudgets
        (
            surfaceScalarField& phiSolid,
            const PtrList<surfaceScalarField>& phiYm,
            const PtrList<volScalarField>& RRsolid,
            const surfaceScalarField& phiYmTotal,
            const surfaceScalarField& phiSolidVol,
            const volScalarField& alphaS,
            const volScalarField& RRpor
        ) const;

        //- Logs what the sweeps limited and what residual they left
        //  Silent unless something was limited; sweeps aren't guaranteed
        //  to converge, so the residual is measured, not assumed zero.
        void reportSolidFluxLimiter
        (
            const PtrList<surfaceScalarField>& phiYm,
            const PtrList<volScalarField>& RRsolid,
            const surfaceScalarField& phiSolidVol,
            const volScalarField& alphaS,
            const volScalarField& RRpor,
            const surfaceScalarField& fluxScale
        ) const;


public:

    // Constructors

        //- Construct from the owning model's coefficients and solid fields
        SolidFluxLimiter(const dictionary& coeffs, const SolidFields& solid);


    //- Destructor
    ~SolidFluxLimiter();


    // Member Functions

        //- Start limit() from this face flux instead of Us's
        void prescribeFlux(const surfaceScalarField& phi)
        {
            prescribedFlux_ = &phi;
        }

        //- Whether limit() scales the flux, and so reads the Ym patches
        bool limiting() const;

        //- Solid volumetric face flux used by transport [m3/s]
        //  Us's flux, scaled to what each cell can supply/receive. The
        //  owning model's fail-fast guards catch whatever the sweeps miss.
        tmp<surfaceScalarField> limit() const;
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace heterogeneousPyrolysisModels
} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
