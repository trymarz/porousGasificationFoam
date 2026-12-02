# Case guide

A PGF case is a normal OpenFOAM case plus extra files for the solid and its chemistry. This page first walks you through your first case, then a DEM case, and ends with tips on what is easy to get wrong. Every key it mentions is in the [case reference](case-reference.md); the cases to start from are in [tutorials](tutorials.md).

## Your first case

The easiest start is `tutorials/cases/canonical/pyrolysis`: one solid (`wood`), one reaction (`wood = targas`) and an 8×5×5 box of cells. It simulates 0.5 s and finishes in seconds. You copy it, change it step by step, and run it.

1. **Copy it.** `pgf copy canonical/pyrolysis myCase` puts the copy in `$PGF_CASE_ROOT/<branch>/myCase` (by default `~/OpenFOAM/<user>-v2606/run/<branch>/myCase`) and prints the path. It also copies the files the case links from its family. `pgf copy --list` lists the tutorials; every option: [`pgf help copy`](pgf-reference.md#pgf-help-copy).

   The copy's `Allrun` restores `0/` from `0.orig/`, runs `blockMesh`, then the solver. You can delete `reference/` and `system/regressionFunctions`; they are only for the regression tests.

   If the source case was run in place, the copy carries its output along, and `pgf copy` warns about it. Clean the copy first with `pgf run <the copy> Allclean`, because `runApplication` skips every step whose `log.*` file exists.
2. **Mesh and fields.** Edit `system/blockMeshDict` and `0.orig/` ([required fields](case-reference.md#required-initial-fields)). The values there are uniform; for a partial bed, use `setFields` ([how](#biomass-distribution-initial-porosityf)).
3. **Solid.** List the solid components in `constant/solidThermophysicalProperties`, with skeletal (not bulk) density ([why](#solid-thermophysical-properties-skeletal-density-not-bulk)). Each component needs a `Y<name>` field.
4. **Chemistry.** Set the gas `species` and the `solidReactions` in `constant/chemistryProperties` ([reference](case-reference.md#constantchemistryproperties)). With no reactions, no mass passes between the phases.
5. **Gas species.** Each gas species needs a field in `0.orig/` and an entry in `constant/thermo.compressibleGas` ([no JANAF data?](#gas-species-without-janaf-data)).
6. **Run.** Run `pgf run <the copy>`, then check `log.porousGasificationFoam`, or look at the results with `pgf view <the copy>` ([ParaView](paraview.md)). If the run is slow, see [time-step coupling](#time-step-coupling-between-gas-and-solid-chemistry). Every option: [`pgf help run`](pgf-reference.md#pgf-help-run); how pgf picks the build and records the run: [the pgf tool → Runs](pgf.md#runs).

Every tutorial `Allrun` and `Allclean` changes into its own directory first. So `/path/to/case/Allrun` also works from any directory, in a shell that already has the environment (`pgf shell`, or a manually sourced OpenFOAM).

## Setting up a DEM case

A DEM case couples the solid to YADE bodies: YADE moves them, and PGF sends back how each body's size changes ([the idea](theory-DEM.md#the-idea)). Setting one up takes seven steps.

1. **Build.** You need a solver built with `pgf build --yade` and a YADE built from yade-pgf ([install](install.md#3-dem-coupling-optional)). `pgf doctor --yade` checks both.
2. **Start from the template.** Copy `MicroTGA-DEM_lambdaDotApparentVolume`; its [README](../tutorials/cases/MicroTGA-DEM_lambdaDotApparentVolume/README.md) explains every file, what to change and what to keep. `MicroTGA-DEM_charCO2` shows how one variant differs from it.
3. **Turn the coupling on.** Set `active true` in `constant/yadeProperties` ([reference](case-reference.md#constantyadeproperties)).
4. **Choose how λ changes.** Set `lambdaMode` in `constant/lambdaDict` ([keys](case-reference.md#constantlambdadict), [models](theory-DEM.md)). `apparentVolume` needs `rhoApparent` for every solid specie. For `exactDifferential`, see [starting values](#starting-values-for-exactdifferential).
5. **Set the connected threshold.** `solidRegimes/connectedAboveSolidFraction` in `pyrolysisProperties` decides where the solid counts as connected. It also decides where `lambdaDot` is on ([solid regimes](theory.md#solid-regimes)).
6. **Match the time steps.** `system/controlDict` sets the run's time, and the DEM script keeps pace with it. Each `lambdaMode` needs its own ratio between YADE's `O.dt` and `deltaT`: [DEM exchange → Keeping time](dem-exchange.md#keeping-time).
7. **Decompose and run.** The case must be decomposed into as many `processor*` directories as OpenFOAM ranks. The solver always runs with `-parallel`, so even one rank needs a one-piece `processor0`; the fixtures use 2. The template's `Allrun` does this and calls `pgf dem run`.

   Run the copy with `pgf run`: for a case with an active `constant/yadeProperties` it picks the `--yade` build by itself ([`pgf help dem`](pgf-reference.md#pgf-help-dem), [start and stop](dem-exchange.md#start-and-stop)). Run straight from a shell that lacks a `--yade` solver or `yade`, a DEM `Allrun` stops with exit 2 and `run this via: pgf run <case>`.

## Tips for preparing new simulations

These notes cover what most often goes wrong on a first PGF case. Each one stands on its own, so read the ones that match your case.

---

### Biomass distribution (initial `porosityF`)

You can set the starting porosity in two ways; the second is for complex shapes.

1. **`setFields`** (with or without `setSet`), the usual OpenFOAM way. Write a `setFieldsDict` that sets `porosityF` inside a cell zone to the void fraction you want and leaves the rest at `1.0`. `setFields` alone is enough for simple shapes. Add `setSet` (batch mode) when the selection is more involved. Other fields (`T`, `Ts`, solid species mass fractions, …) can be initialised the same way. For an example chain (`blockMesh` → `setSet` → `refineHexMesh` → `setFields`), see `buildCase688.sh` in `tutorials/cases/macroTGA_688K`, which its `Allrun` calls.
2. **STL + `setFields`**, for complex bed shapes. Build an STL of the porous region in Salome or Blender and pass it to `setSet`/`setFields` through a `surfaceToCell` selector.

---

### Solid thermophysical properties: skeletal density, not bulk

Entries in `solidThermophysicalProperties` (`rho`, `K`, `Cp`, `Hf`) describe the **pure solid**, the material at `porosityF = 0`. Their `rho` is the *skeletal density* `ρ_s`: the material without its pores. The bulk density inside the bed is then `ρ_s · (1 − ε)`, which PGF reconstructs from `porosityF`. Literature often reports bulk values instead: feeding a bulk density into `rho` understates the solid by a factor of `(1 − ε)`.

`rhoApparent` is a third, separate quantity: the *apparent* (envelope) *density* of **one particle**, its mass over its own volume including internal pores. It lies below the skeletal `rho`, and it is not the bulk density of a packed bed, which also counts the gaps between particles.

`rhoApparent` is optional, except under `lambdaMode apparentVolume`, which needs it for every solid specie and stops at start-up naming any specie without it. Only the ratios between species matter there, so a consistent set matters more than the absolute values. A given value must be positive.

Material data lives in one database, `thermoData/solidThermoData`, one entry per material with its source; the file header states the basis of each value.

A case includes it and maps its reaction names onto entries, e.g. `#include "${PGF_ROOT:-../../../..}/thermoData/solidThermoData"` and then `woodCoeffs { $park2010Wood; }`. pgf exports `PGF_ROOT` as the checkout, so a case copied anywhere still finds the database; the fallback after `:-` is a path relative to the including file, used when the case runs inside the checkout without pgf. Numerical fixtures may keep local values instead.

---

### Gas species without JANAF data

Pyrolysis pseudo-species (e.g. lumped `tar`, `targas`) generally have no JANAF coefficients. In `thermo.compressibleGas` pick an existing species from `$FOAM_ETC/thermoData` whose molar mass and `Cp(T)` are the best available proxy for the pseudo-species. Document the substitution in the case, so the assumption can be checked later.

---

### Heat of reaction at reaction temperature

`heatOfReaction` is taken with all participants at `Ts` and is not corrected with temperature. Give the value measured at reaction temperature (e.g. from a TGA/DSC fit), not a 298 K standard value ([theory → energy](theory.md#energy)).

---

### Reaction inputs from before #201

Before #201, non-stoichiometric mode divided every coefficient of a solid reaction by the sum of its reactant coefficients, Σ (2.33 in `char + 1.33 O2 = 2.33 CO`). Inputs written for that rule keep their kinetics with `A/Σ` and `heatOfReaction·Σ`, as the bundled tutorials now do. The rule now: [theory → solid reaction rates](theory.md#solid-reaction-rates).

---

### Radiation parameters are the hardest to source

The heterogeneous radiation coefficients (`a`, `as`, `borderAs`, `borderL`, `E`) rarely appear in literature with the right meaning. A workable approach is to tune them on a small TGA-like case so that the simulated heating rate matches an experiment, then reuse the tuned values across geometries that share the same surface chemistry and pellet morphology.

---

### Starting values for `exactDifferential`

For `exactDifferential`, a physically defensible starting `dlambdaOverDYmi` is nearer `1e-3` [m⁴/kg], the order of magnitude for a particle losing roughly a third of its length over full conversion of ~140 kg/m³ of solid. The fixtures use values ~400× smaller, tuned to keep both terms visible at their short-run scale: do not copy them into a real case.

---

### Time-step coupling between gas and solid chemistry

Gas-phase reactions are typically orders of magnitude faster than heterogeneous solid reactions. When both are active, gas chemistry dominates the chemistry-limited time step and can make slow processes (e.g. gasification of a whole bed) very expensive.

- For slow heterogeneous processes, prefer chemistry mechanisms with the minimum gas-phase detail needed for the result you care about.
- `maxCo`, `maxDi`, and `initialChemicalTimeStep` in `controlDict` / `chemistryProperties` interact: tightening any one of them can mask the actual bottleneck. Check the solver log for which limit is binding before tuning ([how Δt is chosen](code-map.md#per-time-step-flow)).

---

### When the numbers go wrong

Each symptom below comes with its likely cause and what to try.

- **Negative temperatures.** The time step is too large, or the reaction parameters are aggressive. Reduce `deltaT`, `maxCo`, `maxDi` or `initialChemicalTimeStep`.
- **Porosity above 1 or below 0.** Bed collapse is too aggressive. Reduce `deltaT`, or adjust `solidRegimes/connectedAboveSolidFraction` in `pyrolysisProperties`.
- **Gas mass fractions do not sum to 1.** The `Ydefault` field is missing, or a gas species has no `0/` file. Check that every gas species has a `0/` file, and that `0/Ydefault` exists.
- **Slow pressure convergence.** The PIMPLE settings are tight. Increase `nCorrectors`, or relax the `p` tolerance.

[← Back to the table of contents](README.md)
