/*---------------------------------------------------------------------------*\
  =========                 |
  \\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\    /   O peration     | Website:  https://openfoam.org
    \\  /    A nd           | Copyright (C) 2011-2020 OpenFOAM Foundation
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
    Foam::ODESolidHeterogeneousChemistryModel

Description
    Solid heterogeneous chemistry (Zuk et al. 2022): one ODE per reacting
    cell, integrated by solidOde, whose sources RRs, RRg and Sh are the means
    over the step.

    Rate convention
    - The rate r of a reaction is the kg of its solid substrate (of its gas
      reactants if it has no solid one) converted per m^3 of solid per s:
      Eq. 4-5, zero below Tcrit, and limited by Eq. 10 under
      diffusionLimitedReactions (solidReactionRate). The ODE multiplies it by
      (1 - porosity), so every ODE rate is per m^3 of cell.
    - r is split by solidReactionStoichiometry (Eq. 6) into kg of each
      species per kg of r, and into the reaction heat per kg of r (Eq. 12):
      - stoichiometricReactions false: every coefficient over the solid
        reactants' sum (the gas reactants' sum if there is none);
      - stoichiometricReactions true: solids per kg of solid reactant, gases
        by molar mass, so the net gas release equals the solid mass lost.

    ODE state
    - c, in kg per m^3 of cell: the solids, then the pyrolysis gases, starting
      at rho (1 - porosity) Ys and rhoG porosity Yg; the solid temperature Ts;
      p, which does not change; and unless solidReactionEnergyFromEnthalpy,
      the reaction heat released so far [J/m^3].
    - rho, rhoG, porosity and ST stay at their step-start values. The mass
      fractions in the rate are c over those, so they follow c within the
      step; the Jacobian is the exact derivative of that rate in c, and its
      Ts column a central difference of omega() in Ts.
    - Before #209 F the rate read the frozen Ys_ and gas fields, not c: since
      c2e1604 left the template's c1 = max(0, c) unused (Jacobian: 48ce5b6),
      with no stated design. F (#220) restored the 2.1.x template's c rate.
    - Ts in the ODE sets k(T) within a sub-step, and is not read back: between
      sub-steps Ts is advanced by that sub-step's reaction heat (under
      solidReactionEnergyFromEnthalpy the same -sum h_k dc_k as Sh, solids
      and gases, at the sub-step's Ts) over the volumetric heat capacity
      (solidTemperatureIncrement).

    Sources
    - RRs, RRg = (c_end - c_start)/deltaT and Sh = heat/deltaT, or
      -(h(Ts) RRs + Ha(Ts) RRg) summed over species under
      solidReactionEnergyFromEnthalpy (formation plus sensible enthalpy at
      the step-start Ts): step means, not end-of-step rates.
      rho, porosity and ST are frozen over the step, so the coupling to the
      field equations is first order in deltaT.
    - With seulex, after its first step, solidOde ends an interval when every
      derivative, the heat included, is exactly zero: the state cannot change,
      and seulex would reject the zero-error steps until the step size
      underflows (#200). Other ODE solvers run ODESolver::solve unchanged.

SourceFiles
    ODESolidHeterogeneousChemistryModelI.H
    ODESolidHeterogeneousChemistryModel.C

\*---------------------------------------------------------------------------*/

#ifndef ODESolidHeterogeneousChemistryModel_H
#define ODESolidHeterogeneousChemistryModel_H

#include "porousThermoSolidChemistryModel.H"
#include "solidHeterogeneousReaction.H"
#include "solidReactionStoichiometry.H"
#include "solidReactionRate.H"
#include "psiReactionThermo.H"
#include "ODESystem.H"
#include "volFields.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{

// Forward declaration of classes
class fvMesh;

/*---------------------------------------------------------------------------*\
            Class ODESolidHeterogeneousChemistryModel Declaration
\*---------------------------------------------------------------------------*/

template<class SolidThermo, class SolidThermoType, class GasThermoType>
class ODESolidHeterogeneousChemistryModel
:
    public porousThermoSolidChemistryModel<SolidThermo>,
    public ODESystem
{
    // Private Member Functions

        //- Solve the reaction system for the given time step
        //  of given type and return the characteristic time
        template<class DeltaTType>
        scalar solve(const DeltaTType& deltaT);


protected:

    typedef SolidThermoType thermoType;


    // Protected data

        //- Mesh reference
        const fvMesh& mesh_;

        //- List of gas species present in gas phase of reaction system
        PtrList<volScalarField>& gasPhaseGases_;

        //- Reference to the field of specie mass fractions
        const PtrList<volScalarField>& Ys_;

        //- Thermodynamic data of solids
        const PtrList<SolidThermoType>& solidThermo_;

        //- Thermodynamic data of gases
       const PtrList<GasThermoType> gasThermo_;

        //- List of gas species present in reaction system
        speciesTable pyrolisisGases_;

        //- Reactions
        const PtrList<solidHeterogeneousReaction>& reactions_;

        //- Number of gas species
        label nGases_;

        //- Number of species
        label nSpecie_;

        //- Number of solid components
        label nSolids_;

        //- Number of reactions
        label nReaction_;

        //- Temperature below which the reaction rates are assumed 0
        scalar Treact_;

        //- List of reaction rate per solid [kg/m3/s]
        PtrList<scalarField> RRs_;

        //- List of reaction rate per gas [kg/m3/s]
        PtrList<scalarField> RRg_;

        //- List of reaction rate per specie [kg/m^3/s]
        PtrList<volScalarField::Internal> RR_;

        //- Temporary concentration field
        mutable scalarField c_;

        //- Temporary rate-of-change of concentration field
        mutable scalarField dcdt_;

        //- Sh based on reaction heat
        volScalarField shReactionHeat_;

        //- ODE coefficients
        scalarField coeffs_;


    // Protected Member Functions

        //- Write access to chemical source terms
        //  (e.g. for multi-chemistry model)
        inline PtrList<volScalarField::Internal>& RR();

        //- Write access to source terms for solids
        inline PtrList<scalarField>& RRs();

        //- Write access to source terms for gases
        inline PtrList<scalarField>& RRg();

private:

        //- List of accumulative solid concentrations
        mutable PtrList<volScalarField> Ys0_;

        //- Cell counter
        label cellCounter_;

        //- List of active reacting cells
        List<bool> reactingCells_;

        //- cellVolume
        volScalarField V_;

        //- Reaction heat from the species enthalpies rather than the
        //  reaction's hf (solidReactionEnergyFromEnthalpy, default false)
        Switch solidReactionEnergyFromEnthalpy_;

        //- Split r by molar-mass stoichiometry rather than by mass
        //  (stoichiometricReactions, default false)
        Switch stoichiometricReactions_;

        Switch diffusionLimitedReactions_;

        //- Change of energy in time while heat of reaction approach is chosen
        scalar solidReactionDeltaEnergy_;

        //- Show the relative reaction ratios
        Switch showRRR_;

        //- Dictionary for gasName communication
        List<label> gasDictionary_;

        //- dictionary for gasPhaseGases -> pyrolysisGases
        List<label> gasDictionaryBack_;

        //- Species split, heat and Eq. 10 factors of each reaction
        PtrList<solidReactionStoichiometry> stoichiometry_;

        //- Rate (Eq. 4-5, cutoff, Eq. 10) and its derivative, per reaction
        PtrList<solidReactionRate> rates_;

        //- Gas density
        const volScalarField& rhoG_;

        //- Solid density
        const volScalarField& rho_;

        //- Porosity
        const volScalarField& porosityF_;

        //- Specie Transfer
        const volScalarField& ST_;

        //- Temporary concentration field
        mutable scalarField specieConcentration_;

        //- Chemical time scale
        scalar tauC_;

        //- Chemical time step
        scalar dt_;

        //- Reaction heat of the last integrated sub-step [J/m3]
        mutable scalar subStepHeat_;

        //- Start value of the heat ODE state [J/m3]
        mutable scalar heatOffset_;

        // Private members

            //- Constructor step: log the gas-phase and pyrolysis gases
            void logGases() const;

            //- Constructor step: create RRs, RRg and the initial Ys0
            void createSourceFields();

            //- Constructor step: log the reactions and the energy switches
            void logReactions() const;

            //- Constructor step: warn on a single solid substrate with
            //  a coefficient other than 1 (it does not affect the rate)
            void warnSolidSubstrateCoefficients() const;

            //- Constructor step: in enthalpy mode, stop if a solid
            //  species has no Hf
            void checkSolidHf() const;

            //- Constructor step: map pyrolysis gases to gas-phase gases
            //  and back
            void buildGasDictionaries();

            //- Constructor step: gas molar masses, then each reaction's
            //  stoichiometry
            void buildStoichiometry();

            //- Constructor step: build each reaction's rate evaluator
            void buildRates();

            //- Gas pressure field, for the gas species' Ha
            const scalarField& gasPressure() const;

            //- Enthalpy-mode reaction heat [W/m3], ODE species order: one
            //  formula for Sh and the in-step Ts (#409)
            scalar reactionEnthalpyRelease
            (
                const scalar p,
                const scalar T,
                const UList<scalar>& dcdt
            ) const;

            //- ODE index of the cumulative reaction heat, used when
            //  solidReactionEnergyFromEnthalpy is false
            inline label heatEqn() const;

            //- Set reacting status of cell, cellI
            void setCellReacting(const label cellI, const bool active);

            //- Resets the values of reaction rates and adjust size for the changing meshes.
            void resetReactionRates(const volScalarField& rho);

            //- Sets specieConcentration_ from cell solid/gas densities and fractions
            void loadCellConcentrations
            (
                const label celli,
                const scalar solidRho,
                const scalar gasRho
            );

            //- Loads, integrates and stores the rates of one reacting cell
            void solveOneCell
            (
                const scalar t0,
                const scalar deltaT,
                scalar& deltaTMin,
                const label celli,
                const volScalarField& rho,
                volScalarField& newDeltaTMin
            );

            //- Integrates the ODE over deltaT in chemistry sub-steps, advancing Ti
            void calculateSourceTerms
            (
                const scalar t0,
                const scalar deltaT,
                scalar& deltaTMin,
                const label celli,
                const scalar solidRho,
                scalar& Ti
            );

            //- Solid temperature change over the current sub-step [K]
            scalar solidTemperatureIncrement
            (
                const label celli,
                const scalar solidRho,
                const scalar Ti,
                const scalarField& subStepStartConcentration
            ) const;

            //- Stores the cell's RRs/RRg and limits the time step (below)
            void updateReactionRates
            (
                const scalar deltaT,
                scalar& deltaTMin,
                const label celli,
                const scalar solidRho,
                const scalar gasRho,
                const scalarField& initialSpecieConcentration,
                volScalarField& newDeltaTMin
            );

            //- Stores RRs of the cell; limits the step to keep Ys in [0, 1]
            void updateSolidRates
            (
                const scalar deltaT,
                scalar& deltaTMin,
                const label celli,
                const scalar solidRho,
                const scalarField& changeOfConcentration,
                volScalarField& newDeltaTMin
            );

            //- Stores RRg; limits the step as for solids
            void updateGasRates
            (
                const scalar deltaT,
                scalar& deltaTMin,
                const label celli,
                const scalar gasRho,
                const scalarField& changeOfConcentration,
                volScalarField& newDeltaTMin
            );

public:

    //- Runtime type information
    TypeName("ODESolidHeterogeneousChemistryModel");

    // Constructors

        //- Construct from thermo
        ODESolidHeterogeneousChemistryModel(const SolidThermo& thermo, PtrList<volScalarField>& gasPhaseGases);

        //- Disallow default bitwise copy construction
        ODESolidHeterogeneousChemistryModel(const ODESolidHeterogeneousChemistryModel&);


    //- Destructor
    virtual ~ODESolidHeterogeneousChemistryModel();


    // Member Functions

        //- The reactions
        inline const PtrList<solidHeterogeneousReaction>& reactions() const;

        //- Thermodynamic data of gases
        inline const PtrList<GasThermoType>& gasThermo() const;

        //- Gases table
        inline const speciesTable& gasTable() const;

        //- Thermodynamic data of the species
        inline const PtrList<SolidThermoType>& specieThermos() const;

        //- The number of species
        virtual inline label nSpecie() const;

        //- The number of solids
        inline label nGases() const;

        //- The number of reactions
        virtual inline label nReaction() const;

        //- Temperature below which the reaction rates are assumed 0
        inline scalar Treact() const;

        //- Temperature below which the reaction rates are assumed 0
        inline scalar& Treact();

        //- dc/dt = omega, rate of change in concentration, for each species
        virtual scalarField omega
        (
            const scalarField& c,
            const scalar T,
            const scalar p,
            scalarField& rR,
            const bool updateC0 = false
        ) const;

        //- Calculates the reaction rates
        virtual void calculate();

        // Chemistry model functions (overriding abstract functions in
        // basicPorousChemistryModel.H)

            //- Return const access to the chemical source terms for solids
            inline tmp<volScalarField> RRs(const label i) const;

            //- Return const access to the chemical source terms for gases
            inline tmp<volScalarField> RRg(const label i) const;

            //- Return total solid source term
            inline tmp<volScalarField> RRs() const;

            //- Return total gas source term
            inline tmp<volScalarField> RRg() const;

            //- Return const access to the chemical source terms for specie, i
            inline const volScalarField::Internal& RR
            (
                const label i
            ) const;

            //- Return non const access to chemical source terms [kg/m^3/s]
            virtual volScalarField::Internal& RR
            (
                const label i
            );

            //- Return reaction rate of the speciei in reactionI
            virtual tmp<volScalarField::Internal> calculateRR
            (
                const label reactionI,
                const label speciei
            ) const;

            //- Return sensible enthalpy for gas i [J/Kg]
            virtual tmp<volScalarField> gasHs
            (
                const volScalarField& p,
                const volScalarField& T,
                const label i
            ) const;

            //- Solve the reaction system for the given start time and time
            //  step and return the characteristic time
            virtual scalar solve(const scalar t0, const scalar deltaT);

            //- Return the chemical time scale
            virtual tmp<volScalarField> tc() const;

            //- Return source for enthalpy equation [kg/m/s3]
            virtual tmp<volScalarField> Sh() const;

            //- Return the heat release rate [kg/m/s^3]
            virtual tmp<volScalarField> Qdot() const;

            //- Return source for porosity equation [1/s]
            virtual tmp<volScalarField> RRpor(const volScalarField T) const;


        // ODE functions (overriding abstract functions in ODE.H)

            //- Number of ODE's to solve
            inline virtual label nEqns() const;

            //- Set the heat state of the ODE vector before an integration
            void startHeatIntegration(scalarField& cTp) const;

            //- Read the reaction heat of an integration from the ODE vector
            void finishHeatIntegration(const scalarField& cTp) const;

            //- Return access to coefficients
            virtual scalarField& coeffs();

            //- Return reference to coefficients
            virtual const scalarField& coeffs() const;

            virtual void derivatives
            (
                const scalar t,
                const scalarField& c,
                scalarField& dcdt
            ) const;

            virtual void jacobian
            (
                const scalar t,
                const scalarField& c,
                scalarField& dcdt,
                scalarSquareMatrix& J
            ) const;

            virtual scalar solve
            (
                scalarField &c,
                const scalar T,
                const scalar p,
                const scalar t0,
                const scalar dt
            ) const = 0;

            //- Update ODE after the solution, advancing by delta
            virtual void update(const scalar delta)
            {}



    // Member Operators

        //- Disallow default bitwise assignment
        void operator=(const ODESolidHeterogeneousChemistryModel&) = delete;
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#include "ODESolidHeterogeneousChemistryModelI.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#ifdef NoRepository
    #include "ODESolidHeterogeneousChemistryModel.C"
#endif

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
