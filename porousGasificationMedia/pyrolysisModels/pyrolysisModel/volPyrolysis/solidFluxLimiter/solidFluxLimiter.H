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

    Room is judged in two volumes, the tighter one binding: the apparent
    particle volume below maxApparentVolumeFraction (SolidPacking, #520), and the
    skeletal volume below maxSkeletalVolumeFraction, the gas equations' backstop.

    Chemistry acts first: the faces carry Ym*_i = Ym_i + dt*RRs_i, as
    transport does (#505), so a specie chemistry uses up has no outflow
    and cannot hold the rest of its cell. One factor per face moves every
    specie. Face sides come from the sign of phiSolid.

    Owned directly by volPyrolysis (like SolidEnergy) - no runtime
    selection, since only one limiter algorithm exists.

    Field access (model):
      reads   Us, Ym, Ym* (SolidSpeciesTransport::massAfterChemistry()),
              rho, Ts, the chemistry's RRpor, the SolidState thresholds,
              SolidPacking's maxApparentVolumeFraction and 1/rhoApparent_i;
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
#include "solidPacking.H"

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
    //- One measure of solid volume a receiving cell is judged in
    //  alpha after the step = alpha + dt*(rate + (in - out)/V) <= cap.
    struct VolumeBudget
    {
        word name;
        scalar cap;
        scalarField alpha;
        scalarField rate;
        surfaceScalarField phiVol;

        VolumeBudget
        (
            const word& n,
            const scalar c,
            const scalarField& a,
            const scalarField& r,
            const surfaceScalarField& phi
        )
        :
            name(n), cap(c), alpha(a), rate(r), phiVol(phi)
        {}
    };

    // Private data

        //- Mesh the solid fields live on
        const fvMesh& mesh_;

        //- Run time, for deltaT and the field name stamp
        const Time& time_;

        //- Solid velocity; source of the unlimited flux
        const volVectorField& Us_;

        //- Solid specie mass concentrations [kg/m3]
        //  Cell values only, for the room; the faces carry Ym*.
        const PtrList<volScalarField>& Ym_;

        //- Solid skeletal density [kg/m3]
        const volScalarField& rho_;

        //- Solid temperature [K], for the chemistry porosity source
        const volScalarField& T_;

        //- Solid chemistry, for RRpor(T)
        const porousThermoSolidChemistryModel<HGSSolidThermo>& chemistry_;

        //- Owning model's active flag, re-read each call
        const Switch& active_;

        //- Switch for advecting the solid fields by Us (advectSolidFields,
        //  default true). False zeroes the solid flux, so Ym/enthalpy/porosity change
        //  by chemistry only.
        Switch advectSolidFields_;

        //- Number of limiter sweeps (nSolidFluxLimiterCorrectors, default 3)
        //  Net-budget sweeps before the fallback (see sweepFluxScale()).
        //  Zero disables limiting.
        label nSolidFluxLimiterCorrectors_;

        //- Solid regimes: the cap maxSkeletalVolumeFraction and the slack the
        //  sweep residual is judged with. Lower maxSkeletalVolumeFraction to stop
        //  inflow at a looser packing.
        const SolidState& solidState_;

        //- Face flux that replaces Us's when set (columnSolidVelocity)
        const surfaceScalarField* prescribedFlux_;

        //- The apparent-volume cap, maxApparentVolumeFraction (#520)
        const SolidPacking& packing_;


    // Private member functions

        //- Disallow default bitwise copy construct
        SolidFluxLimiter(const SolidFluxLimiter&);

        //- Disallow default bitwise assignment
        void operator=(const SolidFluxLimiter&);

        //- Unlimited solid volumetric face flux [m3/s], from Us
        //  limit() scales this down into the flux transport actually uses.
        tmp<surfaceScalarField> solidVolFlux() const;

        //- Sums the (scaled) flux phi leaving/entering each cell
        //  The side is phiSolid's. Rank-local; includes coupled faces.
        void accumulateFaceFlux
        (
            const surfaceScalarField& phiSolid,
            const surfaceScalarField& phi,
            const surfaceScalarField& fluxScale,
            scalarField& sumOut,
            scalarField& sumIn
        ) const;

        //- Builds the per-specie mass fluxes of Ym* and the volume
        //  budgets the receivers are judged in: skeletal, and apparent
        //  when limitApparentVolume is on
        void solidFluxBudgets
        (
            const surfaceScalarField& phiSolid,
            const PtrList<volScalarField>& YmAfterChemistry,
            PtrList<surfaceScalarField>& phiYm,
            PtrList<VolumeBudget>& volumes
        ) const;

        //- Fraction of demand a budget allows, in [0, 1]
        static scalar budgetFactor(const scalar budget, const scalar demand);

        //- Per-cell cap on outgoing flux: can't give away more of a
        //  specie than chemistry left it (Ym*), keeping Ym_i >= 0. With
        //  credit, flux arriving this sweep may leave again the same sweep.
        void solidDonorLimit
        (
            const surfaceScalarField& phiSolid,
            const PtrList<volScalarField>& YmAfterChemistry,
            const PtrList<surfaceScalarField>& phiYm,
            const surfaceScalarField& fluxScale,
            const bool credit,
            scalarField& donorScale
        ) const;

        //- Per-cell cap on incoming flux: can't receive more volume than
        //  its room below each budget's cap, inlet patches included.
        //  Credit adds the cell's own outflow back as room.
        void solidReceiverLimit
        (
            const surfaceScalarField& phiSolid,
            const PtrList<VolumeBudget>& volumes,
            const surfaceScalarField& fluxScale,
            const bool credit,
            scalarField& receiverScale
        ) const;

        //- Sets each face's scale factor to the tighter of its two ends
        //  On a non-coupled patch only the cell's end is known; solid
        //  crossing a mapped patch is refused (SolidDiagnostics).
        void applySolidFaceLimit
        (
            const surfaceScalarField& phiSolid,
            const scalarField& donorScale,
            const scalarField& receiverScale,
            scalarField& allFluxScale,
            surfaceScalarField& fluxScale
        ) const;

        //- Runs the net-budget sweeps, then the fallback; sets the face
        //  scale factors in fluxScale (a slice of allFluxScale). Returns
        //  the number of cells that needed the fallback.
        label sweepFluxScale
        (
            const surfaceScalarField& phiSolid,
            const PtrList<volScalarField>& YmAfterChemistry,
            const PtrList<surfaceScalarField>& phiYm,
            const PtrList<VolumeBudget>& volumes,
            scalarField& allFluxScale,
            surfaceScalarField& fluxScale
        ) const;

        //- Cells whose net budget still fails take the uncredited bound,
        //  round after round until none fails; returns how many did
        label uncreditedFallback
        (
            const surfaceScalarField& phiSolid,
            const PtrList<volScalarField>& YmAfterChemistry,
            const PtrList<surfaceScalarField>& phiYm,
            const PtrList<VolumeBudget>& volumes,
            scalarField& allFluxScale,
            surfaceScalarField& fluxScale
        ) const;

        //- Scales phiSolid by the face factors the sweeps leave, and
        //  reports what was limited
        void scaleToBudgets
        (
            surfaceScalarField& phiSolid,
            const PtrList<volScalarField>& YmAfterChemistry,
            const PtrList<surfaceScalarField>& phiYm,
            const PtrList<VolumeBudget>& volumes
        ) const;

        //- Logs what the sweeps limited and what residual they left
        //  Silent unless something was limited; sweeps aren't guaranteed
        //  to converge, so the residual is measured, not assumed zero.
        void reportSolidFluxLimiter
        (
            const label nFallback,
            const surfaceScalarField& phiSolid,
            const PtrList<volScalarField>& YmAfterChemistry,
            const PtrList<surfaceScalarField>& phiYm,
            const PtrList<VolumeBudget>& volumes,
            const surfaceScalarField& fluxScale
        ) const;


public:

    // Constructors

        //- Construct from the owning model's coefficients and solid fields
        SolidFluxLimiter
        (
            const dictionary& coeffs,
            const SolidFields& solid,
            const SolidPacking& packing
        );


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
        //  Us's flux, scaled to what each cell can supply/receive once
        //  chemistry has acted (YmAfterChemistry). The owning model's
        //  fail-fast guards catch whatever the sweeps miss.
        tmp<surfaceScalarField> limit
        (
            const PtrList<volScalarField>& YmAfterChemistry
        ) const;
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace heterogeneousPyrolysisModels
} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
