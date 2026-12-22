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
    Foam::heterogeneousPyrolysisModels::volPyrolysis

Description
    Reacting and radiating volumetric pyrolysis model.

SourceFiles
    volPyrolysis.C

\*---------------------------------------------------------------------------*/

#ifndef volPyrolysis_H
#define volPyrolysis_H

#include "heterogeneousPyrolysisModel.H"
#include "HGSSolidThermo.H"
#include "porousThermoSolidChemistryModel.H"
#include "surfaceFields.H"
#include "solidFluxLimiter.H"
#include "solidDiagnostics.H"
#include "solidState.H"
#include "solidPacking.H"
#include "solidFields.H"
#include "demCoupling.H"
#include "gasSolidHeatExchange.H"
#include "solidEnergy.H"
#include "porosityRecovery.H"
#include "solidFeed.H"
#include "columnSolidVelocity.H"
#include "solidSpeciesTransport.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
namespace heterogeneousPyrolysisModels
{


/*---------------------------------------------------------------------------*\
                      Class volPyrolysis Declaration
\*---------------------------------------------------------------------------*/

class volPyrolysis
:
    public heterogeneousPyrolysisModel
{
private:

    // Private member functions

        //- Disallow default bitwise copy construct
        volPyrolysis(const volPyrolysis&);

        //- Disallow default bitwise assignment
        void operator=(const volPyrolysis&);

        //- Read the controls: nNonOrthogonalCorrectors, maxDi, frozenTemperature
        //  (or its deprecated alias equilibrium)
        void readControls();

        //- Scale the shared solid flux to what the cells can supply and take
        //  once chemistry has acted (YmAfterChemistry); stores the result in
        //  phiSolid_, the flux every solid field rides.
        void limitSolidFlux(const PtrList<volScalarField>& YmAfterChemistry);

        //- Ym_i = Yi*rho*(1 - porosity), and the initial solid mass. Patches
        //  where Yi is fixedValue become fixedYm, which keeps Ym current as
        //  rho and porosity change; all other patch types follow Yi.
        void createYm();

        //- solidH = rho*Cp*(1 - porosity)*Ts; fixedValue Ts patches become
        //  fixedSolidH, and cyclic patches are rebuilt on solidH
        void createSolidH();

        //- Ts's patch types, with fixedValue mapped to fixedSolidH
        wordList solidHPatchTypes() const;

        //- Rebuild solidH's fixedValue and zeroGradient patches that sit
        //  on cyclic patches, as cyclic-constrained patches of that type
        void rebuildCyclicSolidHPatches();

        //- Replace solidH's patch patchi with a patchType patch on a cyclic
        void setCyclicSolidHPatch(const word& patchType, const label patchi);

        //- In solid cells, rebuild Ym from the read-in Yi, then Yi = Ym/sum(Ym)
        void renormaliseInitialComposition();

        //- Build the stages that act on the solid fields, in dependency
        //  order; each logs its own settings when constructed
        void createCollaborators();

        //- Diagnostics, the flux limiter, the heat exchange and porosity
        //  recovery, in that order
        void createBedModels(const SolidFields& solid);

        //- SolidEnergy, then the DEM coupling and the species transport
        //  that reads it
        void createEquations(const SolidFields& solid);

        //- Let only cells active and connected at step start react, so
        //  every reaction heat is booked by the solid energy equation
        void markReactingCells();

        //- Re-evaluate the gas-solid heat and specie transfer coefficients
        void updateTransferCoefficients();

        //- Solve the solid chemistry: rates, reaction heat, time step
        void solveChemistry();

        //- A zero, unregistered mass source [kg/m3/s]
        tmp<volScalarField> zeroSrho(const word& name) const;

        //- Interface enthalpy terms from this step's Srho(i), then the
        //  gas-solid heat transfer unless frozenTemperature
        void exchangeHeatWithGas();

        //- Regimes and next step's gate, from the post-step mass, once
        void classifyPostStep();

        //- Empty the flip cells under emptyFlippedCells, then refresh the
        //  solid mask; true if any cell was rewritten
        bool moveBed();

        //- Guard the porosity the bed motion left, and check it against Ym
        void checkPorosity() const;

        //- Porosity patches, the classification again if the bed moved,
        //  mask and gate patches, bed border
        void updateSolidState(const bool bedMoved);

        //- The solid mass budget, derived species, run totals and info()
        void reportStep();


protected:

    //- Porosity
    volScalarField& porosity_;

    volScalarField porosityArch_;

    //- Reference to specie transport model
    autoPtr<specieTransferModel> specieTransfer_;

    //- Gas-solid specie transfer coefficient, registered as STvol
    volScalarField specieTransferCoeff_;

    //- Thermophysical properties of gaseous species.
    psiReactionThermo& gasThermo_;

    //- Thermophysical properties of solid phase
    HGSSolidThermo& solidThermo_;

    //- Solid chemistry model
    autoPtr<porousThermoSolidChemistryModel<HGSSolidThermo>> solidChemistry_;

    // Reference to solid thermo properties

        //- Density [kg/m3]
        volScalarField& rho_;

        //- List of solid components
        PtrList<volScalarField>& Ys_;

       //- List of solid component mass concentrations [kg/m3]
        //  Ym_i = Yi * rho_s * (1 - porosity) = mass of solid specie i per
        //  unit total cell volume. This is the primary transported variable;
        //  SolidState::deriveYiFromYm() derives the mass fractions Ys_ from it.
        PtrList<volScalarField> Ym_;

        // Non-const access to temperature
        volScalarField& T_;

        // Non-const access to energy of solid phase
        autoPtr<volScalarField> solidH_;

    //- No energy solve: gas and solid keep their own, separate temperatures
    Switch frozenTemperature_;

    // Solution parameters

        //- Number of non-orthogonal correctors
        label nNonOrthCorr_;
        //- Maximum diffusion number (controlDict maxDi)
        scalar maxDiff_;

    // Reference to main region fields

        //- Radiation
        volScalarField& radiation_;

    // Fields

        //- Heat release [J/s/m3]: hr is a constant heat of reaction with all
        //  participants at Ts, per kg of solid substrate (#212 D5)
        volScalarField chemistrySh_;

        //- The solid regimes of each cell, and their thresholds
        autoPtr<SolidState> solidState_;

        //- CONV, the interphase exchange and the interface enthalpy
        autoPtr<GasSolidHeatExchange> heatExchange_;

        //- Ts equation and solidH transport
        autoPtr<SolidEnergy> solidEnergy_;

        //- border cells inside solid body
        volScalarField cellOnBedBorder_;

        //- Solid-phase velocity. Read-only reference to the single "Us"
        //  field registered by the solver (createFields.H). With DEM
        //  coupling it is overwritten each step by lambdaDotModel from the
        //  Laplace-smoothed UsDEM aggregate; without DEM it is read from
        //  0/Us. The solid mass flux and porosity advection consume it.
        const volVectorField& Us_;

        //- The solid volumetric face flux the transport stages ride [m3/s]
        //  Set by limitSolidFlux() from solidFluxLimiter_. Owned here,
        //  not by the limiter: SolidSpeciesTransport and SolidEnergy read it.
        surfaceScalarField phiSolid_;

        //- The cap on apparent particle volume, maxApparentVolumeFraction (#520)
        autoPtr<SolidPacking> solidPacking_;

        //- Reference to the solid flux limiter
        autoPtr<SolidFluxLimiter> solidFluxLimiter_;

        //- Reference to the fail-fast guards on the solid state
        autoPtr<SolidDiagnostics> solidDiagnostics_;

        //- Porosity from the solid mass, and the emptying of flip cells
        autoPtr<PorosityRecovery> porosityRecovery_;

        //- The mesh feed that holds the bed at a level (#465)
        autoPtr<SolidFeed> solidFeed_;

        //- Us from the solid left in each column, if set (#494)
        autoPtr<ColumnSolidVelocity> columnSolidVelocity_;

    // DEM (YADE) coupling — lambdaDot

        //- Computes lambdaDot in SolidSpeciesTransport; a no-op without DEM
        autoPtr<DemCoupling> demCoupling_;

        //- The solid species mass equations, Ym_ transported
        autoPtr<SolidSpeciesTransport> speciesTransport_;

    // Chemistry

        //- Time step suggested by the last chemistry solve [s]
        scalar chemistryTimeStep_;


    // Protected member functions

        //- Read control parameters
        bool read();

        //- Read control parameters from dict
        bool read(const dictionary& dict);

public:

    //- Runtime type information
    TypeName("volPyrolysis");


    // Constructors

        //- Construct from type name, mesh, main region gas list and radiation
        volPyrolysis
        (
            const word& modelType,
            const fvMesh& mesh,
            HGSSolidThermo& solidThermo,
            psiReactionThermo& gasThermo,
            volScalarField& porosity,
            volScalarField& radiation
        );

    //- Destructor
    virtual ~volPyrolysis();

    // Member Functions

        // Access

            //- Fields

                //- Return density [kg/m3]
                inline virtual volScalarField& rhoConst() const;

                //- Return const temperature [K]
                inline virtual const volScalarField& T() const;

                //- Return specific heat capacity [J/kg/K]
                inline virtual const tmp<volScalarField> Cp() const;

                //- Return the region absorptivity [1/m]
                inline virtual const volScalarField& kappa() const;

                //- Return the region thermal conductivity [W/m/K]
                inline virtual const volScalarField& K() const;

                //- Return list of cells in surface layer inside solid
                inline virtual const volScalarField& surf() const;

                //- The solid regimes of every cell, and their thresholds
                inline virtual const SolidState& solidState() const;

        // Parametrs from main region

            // Solution parameters

                //- Return the number of non-orthogonal correctors
                inline label nNonOrthCorr() const;

                //- Return max diffusivity allowed in the solid
                inline virtual scalar maxDiff() const;

        // Helper functions

            //- Mean diffusion number of the solid region
            virtual scalar solidRegionDiffNo() const;

            //- Time step suggested by the last chemistry solve [s]
            inline virtual scalar maxTime() const;

            //- Whether no energy equation is solved (both temperatures frozen)
            inline virtual Switch frozenTemperature() const;

        // Source fields (read/write access)

       // Evolution

            //- Evolve the pyrolysis equations
            virtual void evolveRegion();

        //Comunication with main region

            //- Return total mass source - Eulerian phase only
            virtual Foam::tmp<Foam::volScalarField> Srho() const;

            //- Return mass source for specie i - Eulerian phase only
            virtual Foam::tmp<Foam::volScalarField> Srho
            (
                const label i
            ) const;

            //- Return enthalpy source - Eulerian phase only
            inline virtual tmp<volScalarField> heatTransfer() const;

            //- Gaseous products' enthalpy entering the gas at Ts [W/m3]
            inline virtual tmp<volScalarField> gasProductEnthalpyAtTs() const;

            //- Gaseous reactants' enthalpy leaving the gas at Tg [W/m3]
            inline virtual tmp<volScalarField> gasReactantEnthalpyAtTg() const;

            //- Heat released by the solid reactions [J/s/m3]
            inline virtual tmp<volScalarField> solidChemistrySh() const;

        // I-O

            //- Provide some feedback
            virtual void info() const;

};

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace heterogeneousPyrolysisModels
} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#include "volPyrolysisI.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
