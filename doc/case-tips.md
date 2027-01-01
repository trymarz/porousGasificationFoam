# Tips for new cases

These notes cover what most often goes wrong on a first PGF case. If a run already misbehaves, start with the table of symptoms. Otherwise read the tips that match your case; each one stands on its own.

## When the numbers go wrong

| Symptom | Likely cause | What to try |
|---|---|---|
| Negative temperatures | time step too large, or aggressive reaction parameters | reduce `deltaT`, `maxCo`, `maxDi` or `initialChemicalTimeStep` |
| Porosity above 1 or below 0 | solid moves too far in one step | reduce `deltaT`, or adjust `solidRegimes/connectedAboveSolidFraction` |
| Gas mass fractions do not sum to 1 | `0/Ydefault` missing, or a gas species without a `0/` file | add the missing files |
| The run stops with `The solve of gas species … failed` | the linear solver of `Yi` broke down, which `PBiCG` can do, or the time step is too large | set `PBiCGStab` for `Yi` in `system/fvSolution`, or reduce `deltaT` ([#582](https://github.com/trymarz/porousGasificationFoam/issues/582)) |
| Slow pressure convergence | tight PIMPLE settings | increase `nCorrectors`, or relax the `p` tolerance |

A gas cell much hotter than the flame could be has its own check: [hot spots and the adiabatic limit](#hot-spots-and-the-adiabatic-limit). If the run is only slow, see [time-step coupling](#time-step-coupling-between-gas-and-solid-chemistry).

## The bed and its solid

### Biomass distribution (initial `porosityF`)

The usual way to place the bed is OpenFOAM's `setFields`. A `setFieldsDict` sets `porosityF` inside a cell zone to the void fraction you want and leaves the rest at `1.0`. Other fields (`T`, `Ts`, the solid mass fractions, …) can be set the same way.

- **A more involved selection:** add `setSet` in batch mode. `buildCase688.sh` in `tutorials/cases/macroTGA_688K`, which its `Allrun` calls, shows a chain `blockMesh` → `setSet` → `refineHexMesh` → `setFields`.
- **A complex bed shape:** build an STL of the porous region in Salome or Blender, and pass it to `setSet` or `setFields` through a `surfaceToCell` selector.

### Solid thermophysical properties: skeletal density, not bulk

The entries in `solidThermophysicalProperties` (`rho`, `K`, `Cp`, `Hf`) describe the **pure solid**, the material at `porosityF = 0`. The literature often reports bulk values instead, so check which density a source gives:

| Density | Mass of solid per volume of | In PGF |
|---|---|---|
| *skeletal*, $\rho_s$ | the material without its pores | `rho` |
| *apparent* (envelope) | one particle, internal pores included | `rhoApparent` |
| *bulk* | the bed, gaps between particles included | not entered: PGF computes it as $\rho_s (1 - \varepsilon)$ from `porosityF` |

The skeletal density is the largest of the three and the bulk density the smallest. A bulk density entered as `rho` understates the solid by a factor of $(1 - \varepsilon)$.

**When `rhoApparent` is needed.** Every solid specie needs it in a case with `limitApparentVolume on`, and under `lambdaMode apparentVolume`; the run stops at start-up naming any specie without it. A given value must be positive.

- *For the packing cap* (`maxApparentVolumeFraction`, [theory → solid motion](theory-solid.md#solid-motion)) its absolute value matters, because the cap counts particle volume. With `rho` 1050 and `rhoApparent` 630, a bed of particles filling 0.6 of a cell has a skeletal solid fraction of 0.6 × 630/1050 = 0.36, so porosity 0.64. Set a moving bed's starting porosity from the particle volume, or the run stops at start-up above the cap.
- *For the DEM shrink rate alone* only the ratios between species matter.

**Where to find values.** Material data lives in one database, `thermoData/solidThermoData`: one entry per material with its source, and a file header stating the basis of each value. A case includes it and maps its reaction names onto entries:

```
#include "${PGF_ROOT:-../../../..}/thermoData/solidThermoData"
woodCoeffs { $park2010Wood; }
```

pgf exports `PGF_ROOT` as the checkout, so a case copied anywhere still finds the database. The fallback after `:-` is a path relative to the including file, used when the case runs inside the checkout without pgf. Numerical fixtures may keep local values instead.

## Reactions and their heat

### Gas species without JANAF data

Pyrolysis pseudo-species, such as a lumped `tar` or `targas`, generally have no JANAF coefficients. In `thermo.compressibleGas`, pick an existing species from `$FOAM_ETC/thermoData` whose molar mass and `Cp(T)` are the best available proxy. Note the substitution in the case, so the assumption can be checked later.

### Heat of reaction at reaction temperature

Give `heatOfReaction` at reaction temperature (for example from a TGA/DSC fit), not as a 298 K standard value: [theory → reaction heat](theory-exchange-energy.md#reaction-heat) says why. What the constant means, its sign and basis, and its limits: [heat of reaction](heat-of-reaction.md). How to choose the value, with literature values: [choose a `heatOfReaction`](choose-heat-of-reaction.md).

### Consistent `Hf` and `heatOfReaction`

Each solid's formation enthalpy may be fixed only once; fixed twice with different values, it makes or destroys energy ([reaction energy → one rule](theory-reaction-energy-rule.md#one-rule-each-chemical-energy-is-booked-once)). A recipe:

1. **One zero for all.** Count every `Hf` from the elements at 298.15 K, in J/kg. The gas JANAF data count from the same zero, and enthalpy mode adds the two up.
2. **Fuel.** For a fuel with a known higher heating value (HHV) and ultimate analysis, use complete combustion to CO₂ and liquid H₂O:

    $$
    H_{f,\mathrm{fuel}} = \mathrm{HHV} + 3.664\,Y_C\,H_{f,\mathrm{CO_2}} + 8.936\,Y_H\,H_{f,\mathrm{H_2O(l)}}
    $$

    with $H_{f,\mathrm{CO_2}}$ = −8.94 MJ/kg and $H_{f,\mathrm{H_2O(l)}}$ = −15.87 MJ/kg. $Y_C$ and $Y_H$ are the mass fractions of carbon and hydrogen, on the same basis as the HHV: both dry, or both as received, with the moisture counted as H₂O(l). Ash, if any, adds $Y_\mathrm{ash} H_{f,\mathrm{ash}}$.

    To check: graphite (HHV 32.76 MJ/kg) gives 0, as it should. Dry wood with $Y_C$ = 0.50, $Y_H$ = 0.06 and HHV = 20 MJ/kg gives about −4.9 MJ/kg.

3. **Char with ash.** Build a solid that holds ash from the same ash `Hf` it releases: per kg, $H_{f,\mathrm{char}} = (1 - x) H_{f,\mathrm{C}} + x H_{f,\mathrm{ash}}$, with $x$ the ash fraction.

4. **With `solidReactionEnergyFromEnthalpy false`**, each `heatOfReaction` fixes its solid's `Hf` once more ([reaction energy → fixed twice](theory-reaction-energy-rule.md#one-rule-each-chemical-energy-is-booked-once)). Two reactions of the same solid, or a reaction and the solid's `Hf`, can then imply different values. Choose one and derive the others from it.

    To check, compare `heatOfReaction` with the products' `Hf` minus the reactants' at 298.15 K (ν in kg per kg of substrate), plus the Kirchhoff shift to $T_s$. That shift is not small ([theory → reaction heat](theory-exchange-energy.md#reaction-heat)).

### Reaction inputs from before #201

Before #201, non-stoichiometric mode divided every coefficient of a solid reaction by the sum of its reactant coefficients, Σ (2.33 in `char + 1.33 O2 = 2.33 CO`). Inputs written for that rule keep their kinetics with `A/Σ` and `heatOfReaction·Σ`, as the bundled tutorials now do. The rule now: [theory → solid reaction rates](theory-exchange.md#solid-reaction-rates).

## Parameters without a good source

### Radiation parameters are the hardest to source

The heterogeneous radiation coefficients (`a`, `as`, `borderAs`, `borderL`, `E`) rarely appear in the literature with the right meaning. A workable approach is to tune them on a small TGA-like case until the simulated heating rate matches an experiment. Then reuse the tuned values across geometries with the same surface chemistry and pellet morphology.

### Starting values for `exactDifferential`

For `exactDifferential`, a physically defensible starting `dlambdaOverDYmi` is nearer `1e-3` [m⁴/kg]: the order of magnitude for a particle that loses about a third of its length over full conversion of ~140 kg/m³ of solid. The fixtures use values ~400× smaller, tuned to keep both terms visible at their short-run scale; do not copy them into a real case.

## Time step and run time

### Time-step coupling between gas and solid chemistry

Gas-phase reactions are typically orders of magnitude faster than heterogeneous solid reactions. When both are active, the gas chemistry sets the chemistry time step. That can make slow processes, such as gasifying a whole bed, very expensive. For such processes, prefer a mechanism with only as much gas-phase detail as the result you care about needs.

`maxCo`, `maxDi` and `initialChemicalTimeStep` (in `controlDict` and `chemistryProperties`) interact, so tightening any one of them can hide the real bottleneck. Check in the solver log which limit is binding before you tune ([how Δt is chosen](code-map.md#per-time-step-flow)).

### Time a run

The solver log gives only the total `ExecutionTime` and `ClockTime` after each step. To see where the time goes, turn on OpenFOAM's *profiling* in `system/controlDict`:

```
profiling
{
    active      true;
}
```

Each written time then holds `uniform/profiling` (under `processor*/` in a parallel run): a tree of the timed stages with their call counts and total and own times.

- **PGF's stages** are named `pgf::…`, for the gas equations, the solid step and the DEM exchange. The timers in `porousGasificationFoam.C`, `volPyrolysis::evolveRegion` and `pgfDemCoupler::exchange` list them.
- **OpenFOAM's own** include `fvMatrix::solve.<field>` for each linear solve.

With profiling off, the timers cost nothing.

Two function objects of OpenFOAM's `utilityFunctionObjects` complete the picture ([#511](https://github.com/trymarz/porousGasificationFoam/issues/511)):

- `timeInfo` with `perTimeStep true` writes the CPU and clock time of every step to `postProcessing/`, which separates the cost of a step from the number of steps.
- `parProfiling` reports the time spent in MPI calls at the end of a parallel run.

`utilities/perf/bench.sh` does all of this for a tutorial: it copies it, turns on profiling and `timeInfo`, runs it a few times and writes a summary per run; `utilities/perf/timeMap.py` turns the summaries into a table of the time split. Each script's header lists its options.

## Check the result

### Hot spots and the adiabatic limit

Lean gas cannot be hotter than the adiabatic equilibrium of its own enthalpy and elements: burning everything in it gives no more heat. A lean cell above that temperature has energy and species out of step, which is a numerical error, not a flame ([#488](https://github.com/trymarz/porousGasificationFoam/issues/488)).

`uv run utilities/adiabaticCheck.py <caseDir> --times all` checks every lean cell of the written times against it and exits with 1 if any is hotter; its header lists the options.

Rich cells are skipped and counted: reforming CH4 and tar takes heat, so their equilibrium can be colder than a correct state. Irreversible global steps can also run past equilibrium at high temperature, so with them a small excess is the gas set, not the solver.

[← Back to the table of contents](README.md)
