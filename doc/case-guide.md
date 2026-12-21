# Your own case

A PGF case is a normal OpenFOAM case plus extra files for the solid and its chemistry. This page walks you through your first case, then a DEM case and a case kept outside the tree, and ends with tips on what is easy to get wrong. Every key is explained in the [case reference](case-reference.md); the cases to start from are in [tutorials](tutorials.md).

## Your first case

The easiest start is `tutorials/cases/canonical/pyrolysis`: one solid (`wood`), one reaction (`wood = targas`) and an 8×5×5 box of cells. It simulates 0.5 s and finishes in seconds. Copy it, run it once as it is, then change it step by step.

```bash
pgf copy canonical/pyrolysis myCase     # prints the copy's path
pgf run <the copy>
pgf view <the copy>                      # look at the results in ParaView
```

The copy lands in `$PGF_CASE_ROOT/<branch>/myCase`, by default `~/OpenFOAM/<user>-v2606/run/<branch>/myCase`. `pgf copy` also copies the files the case shares with its [family](tutorials.md#case-families). Its `Allrun` restores `0/` from `0.orig/`, runs `blockMesh`, then the solver, which writes `log.porousGasificationFoam`.

*Run copies, not the cases in `tutorials/`.* A copy records the checkout it came from, and `pgf run` uses the build of that checkout's current sources, whichever checkout `pgf` on your `PATH` points to. If you edited those sources since the last build, `pgf run` stops and says so; `pgf run --build <the copy>` builds first. To rerun a case, clean it first with `pgf run <the copy> Allclean`. `pgf status` lists your copies and settings.

Then make the case your own. These are the files you will edit, in the order you will usually need them:

| What | File | Details |
|---|---|---|
| Mesh | `system/blockMeshDict` | |
| Initial fields | `0.orig/` | [required fields](case-fields.md#required-initial-fields); a partial bed: [porosity](#biomass-distribution-initial-porosityf) |
| Solid components | `constant/solidThermophysicalProperties` | [skeletal density](#solid-thermophysical-properties-skeletal-density-not-bulk) |
| Gas species, solid reactions | `constant/chemistryProperties` | [reference](case-solid.md#constantchemistryproperties) |
| Gas thermodynamics | `constant/thermo.compressibleGas` | [no JANAF data?](#gas-species-without-janaf-data) |

In `0.orig/`, each solid component needs a `Y<name>` field (`Ywood`), and each gas species a field of its own name (`targas`). Without `solidReactions`, no mass passes between the phases. You can delete `reference/` and `system/regressionFunctions`: they are only for the regression tests.

If the run is slow, see [time-step coupling](#time-step-coupling-between-gas-and-solid-chemistry). How pgf picks the build and records the run: [the pgf tool → Runs](pgf.md#runs). Every option: [`pgf help copy`](pgf-reference.md#pgf-help-copy), [`pgf help run`](pgf-reference.md#pgf-help-run).

<details>
<summary>Copying a case that was already run, and running without pgf</summary>

If the source case was run in place, the copy carries its output along, and `pgf copy` warns about it. Clean the copy first with `pgf run <the copy> Allclean`, because `runApplication` skips every step whose `log.*` file exists.

Every tutorial `Allrun` and `Allclean` changes into its own directory first. So `/path/to/case/Allrun` also works from any directory, in a shell that already has the environment (`pgf shell`, or a manually sourced OpenFOAM).

</details>

## Setting up a DEM case

A DEM case couples the solid to YADE bodies: YADE moves them, and PGF sends back how each body's size changes ([the idea](theory-DEM.md#the-idea)). It needs a solver built with `pgf build --yade` and a YADE built from yade-pgf ([install](install-dem.md)); `pgf doctor --yade` checks both.

Start from `MicroTGA-DEM_lambdaDotApparentVolume`. Its [README](../tutorials/cases/MicroTGA-DEM_lambdaDotApparentVolume/README.md) explains every file, what to change and what to keep, and `MicroTGA-DEM_charCO2` shows how one variant differs from it. Then check four settings:

| Setting | Where | What it does |
|---|---|---|
| `active true` | `constant/yadeProperties` ([reference](case-dem.md#constantyadeproperties)) | turns the coupling on |
| `lambdaMode` | `constant/lambdaDict` ([keys](case-dem.md#constantlambdadict)) | how each body's λ changes ([models](theory-DEM.md)) |
| `solidRegimes/connectedAboveSolidFraction` | `constant/pyrolysisProperties` | where the solid counts as connected, and so where `lambdaDot` is on ([solid regimes](theory.md#solid-regimes)) |
| `deltaT` | `system/controlDict` | the run's time step; the DEM script keeps pace ([keeping time](dem-exchange.md#keeping-time)) |

`apparentVolume` needs `rhoApparent` for every solid specie. For `exactDifferential`, see [starting values](#starting-values-for-exactdifferential). Each `lambdaMode` needs its own ratio between YADE's `O.dt` and `deltaT`.

Run the copy with `pgf run`. For a case with an active `constant/yadeProperties` it picks the `--yade` build by itself, and the template's `Allrun` decomposes the case and calls `pgf dem run` ([`pgf help dem`](pgf-reference.md#pgf-help-dem), [start and stop](dem-exchange.md#start-and-stop)).

The solver always runs with `-parallel`, so the case must be decomposed into as many `processor*` directories as OpenFOAM ranks, even a one-piece `processor0` for one rank; the fixtures use 2. Run straight from a shell that lacks a `--yade` solver or `yade`, a DEM `Allrun` stops with exit 2 and `run this via: pgf run <case>`.

## Cases kept outside the tree

A case can live anywhere, for example in a repository of its own when its data cannot be published. `pgf copy <dir>` copies it like a tutorial, under the folder's name, and `pgf run` runs the copy with the build of the checkout that copied it. In a `pgf pack` image, `apptainer run IMAGE` runs the case in the current directory ([containers](containers.md)).

Such a case reaches PGF only through `$PGF_ROOT`, which `pgf` sets to the checkout, or to `/opt/pgf/src` in an image. These paths stay stable for it; `applications/test/tooling/test_outOfTreeCase.sh` fails if one goes:

| Path under `$PGF_ROOT` | Used for |
|---|---|
| `pgf` | `pgf dem run` in a DEM `Allrun` |
| `thermoData/` | `#include "$PGF_ROOT/thermoData/solidThermoData"` ([skeletal density](#solid-thermophysical-properties-skeletal-density-not-bulk)) |
| `tutorials/cases/DEM_common/foamTime.py` | the YADE script's times ([keeping time](dem-exchange.md#keeping-time)) |
| `tutorials/cases/DEM_common/demGuard.sh` | stopping a DEM `Allrun` outside a `--yade` environment |
| `utilities/py_utils/` | a `uv` environment with classy_blocks for mesh scripts |

Write them as `"${PGF_ROOT:?run this via pgf run}/…"`. The `../../..` fallback the tutorials use only works inside the tree. Keep the PGF commit or tag the case was checked with next to the case, and run against that.

## Tips for preparing new simulations

These notes cover what most often goes wrong on a first PGF case. Each one stands on its own, so read the ones that match your case.

### Biomass distribution (initial `porosityF`)

The usual way is OpenFOAM's `setFields`: a `setFieldsDict` sets `porosityF` inside a cell zone to the void fraction you want and leaves the rest at `1.0`. Other fields (`T`, `Ts`, the solid mass fractions, …) can be set the same way. For a more involved selection, add `setSet` in batch mode; `buildCase688.sh` in `tutorials/cases/macroTGA_688K`, which its `Allrun` calls, shows a chain `blockMesh` → `setSet` → `refineHexMesh` → `setFields`.

For a complex bed shape, build an STL of the porous region in Salome or Blender, and pass it to `setSet` or `setFields` through a `surfaceToCell` selector.

### Solid thermophysical properties: skeletal density, not bulk

The entries in `solidThermophysicalProperties` (`rho`, `K`, `Cp`, `Hf`) describe the **pure solid**, the material at `porosityF = 0`. Their `rho` is the *skeletal density* `ρ_s`: the material without its pores. PGF gets the bulk density inside the bed from `porosityF`, as `ρ_s · (1 − ε)`. The literature often reports bulk values instead, and a bulk density fed into `rho` understates the solid by a factor of `(1 − ε)`.

`rhoApparent` is a third, separate quantity: the *apparent* (envelope) *density* of **one particle**, its mass over its own volume including internal pores. It lies below the skeletal `rho`. It is not the bulk density of a packed bed either, which also counts the gaps between particles.

`rhoApparent` is optional, except under `lambdaMode apparentVolume`, which needs it for every solid specie and stops at start-up naming any specie without it. Only the ratios between species matter there, so a consistent set matters more than the absolute values. A given value must be positive.

Material data lives in one database, `thermoData/solidThermoData`: one entry per material with its source, and a file header stating the basis of each value. A case includes it and maps its reaction names onto entries:

```
#include "${PGF_ROOT:-../../../..}/thermoData/solidThermoData"
woodCoeffs { $park2010Wood; }
```

pgf exports `PGF_ROOT` as the checkout, so a case copied anywhere still finds the database. The fallback after `:-` is a path relative to the including file, used when the case runs inside the checkout without pgf. Numerical fixtures may keep local values instead.

### Gas species without JANAF data

Pyrolysis pseudo-species, such as a lumped `tar` or `targas`, generally have no JANAF coefficients. In `thermo.compressibleGas`, pick an existing species from `$FOAM_ETC/thermoData` whose molar mass and `Cp(T)` are the best available proxy. Note the substitution in the case, so the assumption can be checked later.

### Heat of reaction at reaction temperature

Give `heatOfReaction` at reaction temperature (for example from a TGA/DSC fit), not as a 298 K standard value: [theory → reaction heat](theory.md#reaction-heat) says why. What the constant means, its sign and basis, and its limits: [heat of reaction](heat-of-reaction.md). How to choose the value, with literature values: [choose a `heatOfReaction`](choose-heat-of-reaction.md).

### Consistent `Hf` and `heatOfReaction`

Each solid's formation enthalpy may be fixed only once; fixed twice with different values, it makes or destroys energy ([reaction energy → one rule](theory-reaction-energy.md#one-rule-each-chemical-energy-is-booked-once)). A recipe:

1. Count every `Hf` from the elements at 298.15 K, in J/kg. That is the gauge of the gas JANAF data, whose enthalpies enthalpy mode sums with the solid `h`.
2. For a fuel with a known higher heating value (HHV) and ultimate analysis, use complete combustion to CO₂ and liquid H₂O. With `Y_C` and `Y_H` the mass fractions of carbon and hydrogen, on the same basis as the HHV (both dry, or both as received, with the moisture counted as H₂O(l)):

    $$
    H_{f,\mathrm{fuel}} = \mathrm{HHV} + 3.664\,Y_C\,H_{f,\mathrm{CO_2}} + 8.936\,Y_H\,H_{f,\mathrm{H_2O(l)}}
    $$

    with $H_{f,\mathrm{CO_2}}$ = −8.94 MJ/kg and $H_{f,\mathrm{H_2O(l)}}$ = −15.87 MJ/kg; ash, if any, adds `Y_ash · Hf_ash`. Graphite (HHV 32.76 MJ/kg) gives 0, as it should. Dry wood with `Y_C` = 0.50, `Y_H` = 0.06 and HHV = 20 MJ/kg gives about −4.9 MJ/kg.
3. Build a solid that holds ash from the same ash `Hf` it releases: per kg, `Hf_char = (1 − x) Hf_C + x Hf_ash`, with `x` the ash fraction.
4. With `solidReactionEnergyFromEnthalpy false`, each `heatOfReaction` fixes its solid's `Hf` once more ([reaction energy → fixed twice](theory-reaction-energy.md#one-rule-each-chemical-energy-is-booked-once)). If two reactions of the same solid, or a reaction and the solid's `Hf`, imply different values, choose one and derive the others from it; to check, compare `heatOfReaction` with the products' `Hf` minus the reactants' at 298.15 K (ν in kg per kg of substrate) plus the Kirchhoff shift to `T_s`, which is not small ([theory → reaction heat](theory.md#reaction-heat)).

### Reaction inputs from before #201

Before #201, non-stoichiometric mode divided every coefficient of a solid reaction by the sum of its reactant coefficients, Σ (2.33 in `char + 1.33 O2 = 2.33 CO`). Inputs written for that rule keep their kinetics with `A/Σ` and `heatOfReaction·Σ`, as the bundled tutorials now do. The rule now: [theory → solid reaction rates](theory.md#solid-reaction-rates).

### Radiation parameters are the hardest to source

The heterogeneous radiation coefficients (`a`, `as`, `borderAs`, `borderL`, `E`) rarely appear in the literature with the right meaning. A workable approach is to tune them on a small TGA-like case until the simulated heating rate matches an experiment. Then reuse the tuned values across geometries with the same surface chemistry and pellet morphology.

### Starting values for `exactDifferential`

For `exactDifferential`, a physically defensible starting `dlambdaOverDYmi` is nearer `1e-3` [m⁴/kg]: the order of magnitude for a particle that loses about a third of its length over full conversion of ~140 kg/m³ of solid. The fixtures use values ~400× smaller, tuned to keep both terms visible at their short-run scale; do not copy them into a real case.

### Time-step coupling between gas and solid chemistry

Gas-phase reactions are typically orders of magnitude faster than heterogeneous solid reactions. When both are active, the gas chemistry sets the chemistry time step and can make slow processes, such as gasifying a whole bed, very expensive. For such processes, prefer a mechanism with only as much gas-phase detail as the result you care about needs.

`maxCo`, `maxDi` and `initialChemicalTimeStep` (in `controlDict` and `chemistryProperties`) interact, so tightening any one of them can hide the real bottleneck. Check in the solver log which limit is binding before you tune ([how Δt is chosen](code-map.md#per-time-step-flow)).

### Hot spots and the adiabatic limit

Lean gas cannot be hotter than the adiabatic equilibrium of its own enthalpy and elements: burning everything in it gives no more heat. A lean cell above that temperature has energy and species out of step, which is a numerical error, not a flame (#488). `uv run utilities/adiabaticCheck.py <caseDir> --times all` checks every lean cell of the written times against it and exits with 1 if any is hotter; its header lists the options. Rich cells are skipped and counted: reforming CH4 and tar takes heat, so their equilibrium can be colder than a correct state. Irreversible global steps can also run past equilibrium at high temperature, so with them a small excess is the gas set, not the solver.

### Time a run

The solver log gives only the total `ExecutionTime` and `ClockTime` after each step. To see where the time goes, turn on OpenFOAM's *profiling* in `system/controlDict`:

```
profiling
{
    active      true;
}
```

Each written time then holds `uniform/profiling` (under `processor*/` in a parallel run): a tree of the timed stages with their call counts and total and own times. PGF's stages are named `pgf::…`, for the gas equations, the solid step and the DEM exchange; the timers in `porousGasificationFoam.C`, `volPyrolysis::evolveRegion` and `pgfDemCoupler::exchange` list them. OpenFOAM adds its own, such as `fvMatrix::solve.<field>` for each linear solve. With profiling off, the timers cost nothing.

Two function objects of OpenFOAM's `utilityFunctionObjects` complete the picture: `timeInfo` with `perTimeStep true` writes the CPU and clock time of every step to `postProcessing/`, which separates the cost of a step from the number of steps, and `parProfiling` reports the time spent in MPI calls at the end of a parallel run ([#511](https://github.com/trymarz/porousGasificationFoam/issues/511)).

`utilities/perf/bench.sh` does all of this for a tutorial: it copies it, turns on profiling and `timeInfo`, runs it a few times and writes a summary per run; `utilities/perf/timeMap.py` turns the summaries into a table of the time split. Each script's header lists its options.

### When the numbers go wrong

| Symptom | Likely cause | What to try |
|---|---|---|
| Negative temperatures | time step too large, or aggressive reaction parameters | reduce `deltaT`, `maxCo`, `maxDi` or `initialChemicalTimeStep` |
| Porosity above 1 or below 0 | solid moves too far in one step | reduce `deltaT`, or adjust `solidRegimes/connectedAboveSolidFraction` |
| Gas mass fractions do not sum to 1 | `0/Ydefault` missing, or a gas species without a `0/` file | add the missing files |
| Slow pressure convergence | tight PIMPLE settings | increase `nCorrectors`, or relax the `p` tolerance |

[← Back to the table of contents](README.md)
