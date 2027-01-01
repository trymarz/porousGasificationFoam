# Code map

This page shows where each part of the [model](theory.md) lives in the source, and the order in which the solver runs the parts in one time step. Read it when you want to go from an equation or an input file to the code behind it.

The next pages zoom in on two steps of that order: the [solid step](solid-step.md) and the [DEM exchange](dem-exchange.md).

## Where each model lives

Inputs are in `constant/` unless they start with `0/` or `system/`. In the last column, the `*Eqn.H` files are in `porousGasificationFoam/` and the folders under `porousGasificationMedia/`, with one shortcut: the folders marked † are under `porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/`, where `volPyrolysis.C` runs the solid step.

| Model | Configured in | Implemented in |
|---|---|---|
| Gas flow | `thermophysicalProperties`, `turbulenceProperties` | `{rho,U,Y,E,p,pc}Eqn.H` |
| Gas reactions | `combustionProperties`, `chemistryProperties`, `reactions` | OpenFOAM `CombustionModel`; `thermophysicalModels/gasChemistryModel/` |
| Flow resistance and gas inertia | `porosityProperties`, `0/Df` | `flowResistanceModels/`, `fieldPorosityModel/` |
| Solid chemistry | `chemistryProperties`, `reactions`, `solidThermophysicalProperties` | `thermophysicalModels/porousSolidChemistryModel/` |
| Diffusion limit | `specieTransferProperties` | `thermophysicalModels/solid/specieTransfer/` |
| Solid transport, porosity | `0/Us`, `pyrolysisProperties`, `system/fvSchemes` | `solidSpeciesTransport/` †, `solidFluxLimiter/` †, `solidPacking/` †, `porosityRecovery/` † |
| Sinking bed, solid feed | `pyrolysisProperties` | `columnSolidVelocity/` †, `solidFeed/` † |
| Solid energy | `solidThermophysicalProperties`, `0/anisotropyK` | `solidEnergy/` † |
| Solid regimes | `pyrolysisProperties` | `solidState/` † |
| Gas–solid heat | `heatTransferProperties` | `thermophysicalModels/solid/heatTransfer/`, `gasSolidHeatExchange/` † |
| Radiation | `radiationProperties` | `radiationModels/heterogeneousRadiationModels/` |
| DEM coupling | `lambdaDict`, `yadeProperties` | `DEM/`, `demCoupling/` † |

More on the inputs, whose keys are in the [case reference](case-reference.md):

- **Optional inputs.** `porosityProperties` (default `DarcyForchheimer`, Darcy term only), `0/anisotropyK` (default identity), and `specieTransferProperties`, which is read only when `diffusionLimitedReactions` is on in `chemistryProperties`.
- **Solid transport.** `pyrolysisProperties` → `pyrolysisCoeffs` holds the limiter and the `emptyFlippedCells` switch. The `div(phiSolid)` entry is in `system/fvSchemes`.
- **DEM coupling.** Needs a `WITH_YADE` build; see [DEM coupling](theory-DEM.md).

## Per-time-step flow

The time loop in `porousGasificationFoam/porousGasificationFoam.C`:

```
for each time step:
    choose Δt              # gas Courant and solid diffusion limits;
                           # optionally capped by the solid chemistry
    exchange with DEM      # WITH_YADE builds only
    update radiation
    solid step:                                     # solid-step.md stage
        chemistry and gas–solid heat exchange,      # 1–4
            from the step-start state
        velocity of a sinking bed, if set           # 4a
        limit the solid flux                        # 5
        transport the solid species                 # 6
        solve the solid energy for T_s              # 7
        classify cells, then the T_s regime rules   # 7a–7b
        DEM λ temperature term                      # 8
        porosity from the solid mass;               # 9–12
            empty flipped cells, top up the feed
        report the mass budget                      # 13
    gas continuity
    PIMPLE loop:
        momentum
        gas chemistry      # first pass only
        species, energy
        pressure correctors
    turbulence
    species and energy once more, with the final gas flow
```

What each step calls:

1. **Time step.** The gas Courant and solid diffusion limits set Δt (`setMultiRegionDeltaT.H`); with local time stepping (LTS) `setRDeltaT.H` sets a local Δt instead. With `adjustTimeStep` and `solidChemistryTimeStepControl` both on, `updateChemistryTimeStep.H` also caps Δt by the last solid chemistry solve: by its smallest chemical time scale, or by less where a specie's mass fraction went below 0 or above 1.
2. **DEM exchange.** `lambdaDotModel::updateLambdaDot()` (`DEM/lambdaDotModel.C`) gates the values to send. On an exchange step (`exchangeWithDEM.H`; every step unless `exchangeEvery` says otherwise), `pgfDemCoupler::exchange()` swaps them for the DEM body data, and `updateParticleFields()` rebuilds `Us` and `lambda` from it. PGF sends the rate $\dot\lambda$, or the factor $r$ under `apparentVolume`. Step by step: [DEM exchange](dem-exchange.md).
3. **Radiation.** `radiation.H` solves the radiation model and takes the solid's radiative source from it.
4. **Solid step.** `pyrolysisZone.evolve()` (`volPyrolysis::evolveRegion()`) runs the stages in the order shown. Each stage, with the fields it reads and writes and its checks: [Solid step](solid-step.md).
5. **Gas continuity.** `rhoEqn.H` solves it.
6. **PIMPLE loop.** It runs `UEqn.H`, `YEqn.H`, `EEqn.H`, then `pEqn.H`, or `pcEqn.H` when `consistent` is on. `YEqn.H` solves the gas chemistry in the first pass only and the later passes keep its rates, so all passes solve the same equations and converge ([#564](https://github.com/trymarz/porousGasificationFoam/issues/564)). The split of chemistry and transport stays first order in Δt, however many passes run.
7. **Turbulence.** `turbulence->correct()` runs when `pimple.turbCorr()` allows it.
8. **Species and energy at the end of the step.** `speciesTransport.H`, which `YEqn.H` runs in every pass, and `EEqn.H` move the gas species and the gas energy once more, with the gas flow and density the last pressure solve left. Without it, elements ([#524](https://github.com/trymarz/porousGasificationFoam/issues/524)) and heat ([#586](https://github.com/trymarz/porousGasificationFoam/issues/586)) drift whenever that solve still changes the flow. The energy keeps the pressure work of the last pass; the banner of `EEqn.H` says why.

## Gas–solid energy terms

This table lists the terms of [Gas–solid energy exchange](theory-exchange-energy.md) and where the code computes them. `GasSolidHeatExchange` and `SolidEnergy` are in `volPyrolysis/gasSolidHeatExchange/` and `volPyrolysis/solidEnergy/`; their file `Description` blocks give the formulas as implemented.

| Term | Code |
|---|---|
| `Q_conv`, with or without `subintegrateHeatTransfer` | `GasSolidHeatExchange::heatTransfer()` |
| Donor choice by the sign of `S_ρ,i` | `GasSolidHeatExchange::updateInterfaceEnthalpy` |
| `Q_prod`, `Q_reac` (gas `EEqn.H`) | fields `gasProductEnthalpyAtTs`, `gasReactantEnthalpyAtTg` |
| `Q_reac,s` (solid energy) | field `heatUpGasReactantsToTs` |
| The solid's half of a gas product | `SolidEnergy::carrierHeatCapacity`, `SolidEnergy::storeH`, in `SolidEnergy::solveEnthalpyBalance` |
| `S_chem` | `chemistrySh`, from the solid chemistry's `Sh()` (`volPyrolysis.C`); `solidReactionEnergyFromEnthalpy` is read in `ODESolidHeterogeneousChemistryModel` |

[← Back to the table of contents](README.md)
