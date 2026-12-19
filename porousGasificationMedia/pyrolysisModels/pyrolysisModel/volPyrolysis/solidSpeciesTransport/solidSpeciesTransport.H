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
    Foam::heterogeneousPyrolysisModels::SolidSpeciesTransport

Description
    Solid species mass transport.

    The transported variables are the solid mass concentrations Ym_i
    [kg/m3], mass of specie i per unit total cell volume. For each
    specie solve() integrates

        d(Ym_i)/dt = RRs_i - div(phiSolid, Ym*_i),  Ym*_i = Ym_i + dt*RRs_i

    on the already-limited solid flux: chemistry acts first, and transport
    carries the mass it leaves (massAfterChemistry(), #505). With Euler
    this is Ym_i^new = Ym*_i - dt*div(phiSolid, Ym*_i). It aborts on an
    invalid result,
    clips negative Ym_i to zero (the mass that creates is booked in
    clippedMass()), then derives the mass fractions Ys from Ym.

    The face mass flux of each specie is kept (specieMassFlux()), so the
    energy step moves enthalpy with the mass that actually crossed.

    The DEM lambdaDot is reset at the start and given a chemistry term
    per specie; volPyrolysis completes it after the energy step.

    Owned directly by volPyrolysis (like SolidEnergy) - no runtime
    selection.

    Field access (equation):
      reads   phiSolid, the chemistry's RRs, Ym*; Us and porosity in the
              abort report;
      writes  Ym (solved, clipped, then its patches) and Ys from Ym; adds
              the chemistry term to lambdaDot through DemCoupling.

SourceFiles
    solidSpeciesTransport.C

\*---------------------------------------------------------------------------*/

#ifndef solidSpeciesTransport_H
#define solidSpeciesTransport_H

#include "fvMesh.H"
#include "volFields.H"
#include "surfaceFields.H"
#include "PtrList.H"
#include "Switch.H"
#include "HGSSolidThermo.H"
#include "porousThermoSolidChemistryModel.H"
#include "solidState.H"
#include "solidFields.H"
#include "solidDiagnostics.H"
#include "demCoupling.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
namespace heterogeneousPyrolysisModels
{

/*---------------------------------------------------------------------------*\
                    Class SolidSpeciesTransport Declaration
\*---------------------------------------------------------------------------*/

class SolidSpeciesTransport
{
    // Private data

        const fvMesh& mesh_;

        //- Solid thermo, for the specie names
        const HGSSolidThermo& solidThermo_;

        const porousThermoSolidChemistryModel<HGSSolidThermo>& chemistry_;

        //- Solid specie mass concentrations [kg/m3], owned by volPyrolysis
        PtrList<volScalarField>& Ym_;

        //- Solid mass fractions, from solidThermo
        PtrList<volScalarField>& Ys_;

        const volScalarField& porosity_;

        const volVectorField& Us_;

        //- The limited solid volumetric face flux [m3/s]
        const surfaceScalarField& phiSolid_;

        //- DEM lambdaDot, given its chemistry terms during the species step
        DemCoupling& demCoupling_;

        const SolidDiagnostics& solidDiagnostics_;

        //- The owner's switch, bound so a runtime read() takes effect
        const Switch& active_;

        //- Cumulative mass created by the max(0) clip on Ym [kg]
        //  Reported with the mass budget, so the budget cannot look closed
        //  while the clip is quietly paying for it.
        scalar cumulativeYmClip_;

        //- Face mass flux of each solid specie this step [kg/s]
        PtrList<surfaceScalarField> phiYm_;


    // Private member functions

        //- Abort if Ym_i is invalid after its equation
        void checkSpecieMass
        (
            const label i,
            const volScalarField& divYmFlux,
            const volScalarField& sRhoSi
        ) const;

        //- Clip negative Ym_i to zero; the mass added is booked
        void clipNegativeSpecieMass(volScalarField& Ym_i);

        //- Solve the mass equation of solid specie i, whose faces carry
        //  YmAfterChemistry_i
        void solveSpecieMass
        (
            const label i,
            const volScalarField& YmAfterChemistry_i
        );

        //- Disallow default bitwise copy construct
        SolidSpeciesTransport(const SolidSpeciesTransport&);

        //- Disallow default bitwise assignment
        void operator=(const SolidSpeciesTransport&);


public:

    //- Runtime type information, for the debug switch
    ClassName("SolidSpeciesTransport");


    // Constructors

        //- Construct from the solid fields and the stages it reads
        SolidSpeciesTransport
        (
            const SolidFields& solid,
            DemCoupling& demCoupling,
            const SolidDiagnostics& solidDiagnostics
        );


    //- Destructor
    ~SolidSpeciesTransport();


    // Member Functions

        //- Cumulative mass created by the max(0) clip on Ym [kg]
        scalar clippedMass() const
        {
            return cumulativeYmClip_;
        }

        //- Face mass flux of each solid specie in the last solve() [kg/s]
        const PtrList<surfaceScalarField>& specieMassFlux() const
        {
            return phiYm_;
        }

        //- Ym*_i = Ym_i + dt*RRs_i for every specie, into YmAfterChemistry
        //  Aborts where chemistry alone takes more than a cell holds: no
        //  limit on the flux could keep that specie non-negative.
        void massAfterChemistry
        (
            PtrList<volScalarField>& YmAfterChemistry
        ) const;

        //- Solve solid species mass conservation, then Ys from Ym
        //  The faces carry YmAfterChemistry, as the limiter assumed.
        void solve(const PtrList<volScalarField>& YmAfterChemistry);
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace heterogeneousPyrolysisModels
} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
