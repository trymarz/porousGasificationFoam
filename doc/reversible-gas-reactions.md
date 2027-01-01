# Write reversible gas reactions

This page makes the gas oxidation and shift steps of a case reversible, so that chemical equilibrium limits the flame temperature. Do this whenever the oxidant is pure or nearly pure O₂, or the gas can get hotter than about 2000 K. The changes are in `constant/reactions` and one line of `constant/chemistryProperties`; the gas equations stay as they are.

In short:

- Change `type` from `irreversibleArrheniusReaction` to `reversibleArrheniusReaction` on the H₂ and CO oxidation and on the water-gas shift. Keep `A`, `beta` and `Ta`.
- Keep the steps irreversible whose species have only proxy JANAF data (a lumped `tar`), and the CH₄ steps, whose reverse is negligible where they run.
- Set `method fullJacobian;` in `chemistryType` ([why](#use-the-full-jacobian)). Without it, fast reversible oxidation crashes.

A ready set is [`canonical/flameEquilibrium/base/constant/reactions`](../tutorials/cases/canonical/flameEquilibrium/base/constant/reactions): a gasification gas set fitted to detailed chemistry, with those three steps reversible ([rates and limits](gas-reaction-check.md#the-fitted-set)).

## Why an irreversible set overheats

With every step irreversible, CO and H₂ meeting O₂ burn to CO₂ and H₂O completely, whatever the temperature. In air the N₂ takes up enough heat to keep the flame moderate. With pure O₂ nothing does, and the gas can heat up to the end of the JANAF range, 6000 K, where the solver stops.

A real flame is held near 3000 K because CO₂ and H₂O dissociate back as it heats. A reverse step supplies that heat sink. No floor or clamp on `T` replaces it.

## What a reversible step does

The reverse rate follows from the forward one and the equilibrium:

$$
k_r = \frac{k_f}{K_c}
$$

Here $k_f$ is the forward Arrhenius rate constant and $K_c$ the equilibrium constant, computed from the species' JANAF data in `constant/thermo.compressibleGas`. The net rate is zero exactly at equilibrium. So the forward kinetics set how fast the gas gets there, and the thermodynamic data alone set where it ends.

*Source:* `ReversibleReaction::kr` in OpenFOAM's `src/thermophysicalModels/specie/reaction/Reactions/ReversibleReaction/ReversibleReaction.C`.

The equilibrium constants of the gas set, from the JANAF data of the ready set, show where reversal matters:

| Reaction | $\log_{10} K_p$ at 1000 K | 1500 K | 2000 K | 2500 K | 3000 K |
|---|---|---|---|---|---|
| 2 CO + O₂ = 2 CO₂ | 20.4 | 10.6 | 5.8 | 2.9 | 1.0 |
| 2 H₂ + O₂ = 2 H₂O | 20.1 | 11.5 | 7.1 | 4.5 | 2.7 |
| CO + H₂O = CO₂ + H₂ | 0.16 | −0.41 | −0.66 | −0.79 | −0.87 |

The oxidation steps are irreversible in effect below about 2000 K, and reversible above. The shift is near equilibrium at every temperature, so it should always be reversible; an irreversible shift is only harmless where its high activation temperature freezes it.

## Requirements on a reversible step

1. **Real thermodynamic data.** $K_c$ is only as good as the JANAF data of every species in the step, up to the temperatures reached. A proxy (`tar` as benzene, [tips → gas species without JANAF data](case-tips.md#gas-species-without-janaf-data)) gives a meaningless $K_c$: keep such steps irreversible.
2. **Orders equal to the coefficients.** Write the reaction without `^` exponents, so each species' order is its stoichiometric coefficient. With global orders (`CO^1 + O2^0.25`), the rates no longer vanish where the concentrations satisfy $K_c$, and the cell settles at a wrong composition.
3. **Element balance.** The step must balance in elements, or the equilibrium it drives to is not that of any real mixture.

## What the reverse global steps leave out

A reverse global step returns CO₂ to CO and O₂, and H₂O to H₂ and O₂. Real dissociation also makes the radicals O, H and OH, which absorb more heat. The flameEquilibrium cells below show the size of the gap, from [`flameEquilibriumReference.py`](../applications/test/regression/tools/flameEquilibriumReference.py):

| Cell, from 1500 K at constant volume | Complete conversion | Equilibrium, case species | Equilibrium with O, H, OH (GRI-Mech 3.0 and its own data) |
|---|---|---|---|
| 2 CO + O₂ + 2 CO₂ | 4072 K | 2808 K | 2785 K |
| 2 H₂ + O₂ + 2 H₂O | 4101 K | 3224 K | 2946 K |

The reverse steps remove most of the overshoot and keep the gas well inside the JANAF range. For CO-rich gas they are within a few tens of kelvin of the full equilibrium. For hot H₂-rich gas they stay about 10 % high. A case that needs that flame temperature right needs the radicals and their elementary reactions, which the gasification set does not have.

## Use the full Jacobian

```cpp
chemistryType
{
    solver      ode;
    method      fullJacobian;
}
```

Near equilibrium the forward and reverse rates are both large and nearly cancel. To step over such a *stiff* balance, the gas ODE solver needs the *Jacobian*: how each rate responds to each concentration and to the temperature.

OpenFOAM's own model (`method standard`, the default) leaves one row of it at zero, the response of the temperature. The solver then does not see that burning heats the gas, which shifts the equilibrium, and a fast exothermic step overshoots until the run stops with a floating point exception.

`fullJacobian` is PGF's model that fills in that row, [`gasChemistryModel/`](../porousGasificationMedia/thermophysicalModels/gasChemistryModel/). Rates and heat release are OpenFOAM's, and so are the ODE solvers, so a case that runs with `standard` ends in the same state. Every tutorial with gas reactions selects it; a case without the line gets `standard`.

Use it with `seulex`: the `rodas*` and `Rosenbrock*` solvers still fail more often on these sets.

### When a trial step leaves the valid range

An ODE solver judges a step only after it has evaluated the rates along the way. In a hot cell with fast reactions a trial state can land on an impossible temperature, even below 0 K, and the rates there are a floating point exception. With `fullJacobian` such a step is undone and repeated with a tenth of its size, for every ODE solver in `odeCoeffs`. The valid range is the one all species share in the thermo data (`Tlow` to `Thigh`); with constant heat capacities it is any temperature above zero.

No value is made up or clamped. If no step size stays in the range, the run stops with `No gas chemistry step keeps the temperature within the thermo data`, the last trial temperature and the state of the cell. A flame that really gets hotter than `Thigh` stops this way too, so check the gas set and the time step first.

One failure is left. An order below one, such as `0.5 O2`, has an infinitely steep rate at zero concentration, so a cell with almost no O₂ can still stop the ODE solver. Whole-number orders avoid it.

<details>
<summary>How often the one-cell tests fail</summary>

One sealed cell in PGF, 8 mixtures from 4 start temperatures (32 runs per set), 1 ms step, `seulex` ([#470](https://github.com/trymarz/porousGasificationFoam/issues/470)):

| Reversible oxidation written as | `standard` | `fullJacobian` |
|---|---|---|
| `2 CO + O2`, `2 H2 + O2`, with the slow rates the tutorials had then | 0 | 0 |
| the same, 100 times faster | 9 | 0 |
| `CO + 0.5 O2`, `H2 + 0.5 O2` | 23 | 2 |

</details>

## Time step and stiffness

- The ODE solver takes more sub-steps in hot cells, which costs run time but does not shorten the flow time step.
- $K_c$ here is in concentrations, so the equilibrium shifts with pressure: dissociation is stronger at low pressure.
- The flameEquilibrium cells reach equilibrium within 5 ms at a fixed 1 ms step, with `initialChemicalTimeStep 1e-5`. Where a case still blows up, check which limit sets the step before tuning ([tips → time-step coupling](case-tips.md#time-step-coupling-between-gas-and-solid-chemistry)).

## The canonical check

[`tutorials/cases/canonical/flameEquilibrium`](../tutorials/cases/canonical/flameEquilibrium) checks all this in eight sealed, adiabatic one-cell cases in the fast tier. The cell is rigid, so it conserves internal energy and volume, and the energy is solved as `e`.

| Cases | Gas set | What must happen |
|---|---|---|
| `COO2`, `H2O2` | the ready set | each cell ends at Cantera's equilibrium, within 0.1 K and 5·10⁻⁵ in each mass fraction |
| `COO2Fast`, `H2O2Fast` | oxidation written as `CO + 0.5 O2` and `H2 + 0.5 O2` | the same equilibrium within the same tolerances; with `method standard` both crash |
| `H2O2Stiff` | a much faster H₂ oxidation | the same, although the ODE solver tries [an impossible temperature](#when-a-trial-step-leaves-the-valid-range) on the way |
| `H2O2NarrowThermo` | as `H2O2Stiff`, with thermo data that end at 3000 K | the equilibrium is out of range, so the run must stop with the message above |
| `COO2Irreversible`, `H2O2Irreversible` | the ready set with its reversible steps made irreversible | each cell overshoots the equilibrium by over 0.9 of the gap to complete conversion: by 1263 K (CO) and 875 K (H₂) at 3 s |

On the first run the cells with the ready set ended 0.000 K (CO) and 0.014 K (H₂) from the equilibrium.

**Where the reference comes from.** [`applications/test/regression/tools/flameEquilibriumReference.py`](../applications/test/regression/tools/flameEquilibriumReference.py) (run it with `uv run`) builds the gas in Cantera from the case's own JANAF coefficients and writes the end states to `reference.json`. `flameCell.py` checks each run against it without Cantera.

## Which tutorials keep an irreversible step

`charOnlyMoveCases/*` and `solidAdvection` have the same reversible set as flameEquilibrium.

These keep one irreversible step, `2 CO + O2 = 2 CO2`, with a high rate chosen for the fixture, so do not copy that rate into a real case:

- `canonical/gasification`;
- `canonical/conservation/gasReactionPorosity`, which checks against a forward Arrhenius rate;
- the `interfaceEnthalpy*` cases next to it that burn CO.

They check energy and mass against hand calculations. Their recorded temperatures stay near 1000 K or lower, where $\log_{10} K_p$ of the step is about 20 and a reverse rate changes nothing.

[← Back to the table of contents](README.md)
