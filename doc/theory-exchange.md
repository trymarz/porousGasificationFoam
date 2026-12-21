# Gas–solid mass exchange

This page is part of the [theory](theory.md): the [notation](theory.md#notation) and the colour of each kind of term are there. It explains how solid reactions move mass between the phases and how their rates are defined. Read it before the [energy exchange](theory-exchange-energy.md), which uses these rates.

## Mass

A solid reaction may have solid and gas species on both sides: solid and gas reactants turn into solid and gas products. In gasification, for example, char reacts with a gasifying agent such as O₂ or CO₂ to give gases; in pyrolysis, wood gives char and volatiles. Each reaction must conserve mass; this is checked when it is read. The inert gas species must not take part in a solid reaction. Nothing checks this, and its mass would enter gas continuity but not the species equations ([#225](https://github.com/trymarz/porousGasificationFoam/issues/225)).

![One solid reaction in a cell: gas and solid reactants go in, gas and solid products come out; the three rates R_k, S_ρ,i and S_ρ describe the flow](img/solid-reaction-mass.svg)

The solid chemistry reports this per cell as three rates, each in kg per m³ of cell per second:

| Rate | Code | Meaning | Drives |
|---|---|---|---|
| `R_k` | `RRs(k)` | solid species `k` made (> 0) or consumed (< 0) | solid species |
| `S_ρ,i` | `RRg(i)` | gas species `i` entering the gas as a product (> 0) or leaving it as a reactant (< 0) | gas species |
| `S_ρ` | `Srho` | net gas mass gained, `Σᵢ S_ρ,i` | gas continuity |

`S_ρ,i` is 0 for gas species that take part in no solid reaction.

All three come from one chemistry ODE per cell, integrated over the time step at the start of the solid step; they are the mean rates over that step. The gas and solid equations use the same values, so both sides see one consistent exchange.

<details>
<summary>Where the rates are defined in detail</summary>

What each rate is normalised by, how it is split among species and which quantities stay fixed while the ODE is integrated: the `Description` at `ODESolid…/ODESolidHeterogeneousChemistryModel.H:27` (paper Eq. 4–6, 10, 12).

Inside the step the rates follow the ODE's own state, so a reactant that runs out stops reacting before the step ends ([#209](https://github.com/trymarz/porousGasificationFoam/issues/209)).

</details>

## Solid reaction rates

Each solid reaction's rate is defined per kg of its solid substrate (Żuk et al. 2022, Eq. 4–5), or of its gas reactants if it has no solid one, and every coefficient is a mass per kg of that substrate (`ODESolidHeterogeneousChemistryModel.H:31`). In `hem = 0.6 CH4 + 0.4 char`, 1 kg of hem gives 0.4 kg of char. So:

- **A lone solid substrate's coefficient has no effect.** `2 wood = 2 tar` behaves like `wood = tar`. The solver warns about it at start-up when the reaction has no gas reactant (`ODESolid…/ODESolidHeterogeneousChemistryModel.C:315`). To split one solid among competing branches, give each branch its own reaction and put the branch fraction into its `A`.
- **Gas substrates count per kg of solid too** (Eq. 6). In `char + 1.33 O2 = 2.33 CO`, each kg of char consumed takes 1.33 kg of O₂ and gives 2.33 kg of CO, and `heatOfReaction` is per kg of char.

<details>
<summary>Inputs written before this convention, and the road not taken</summary>

- **Gas reactants in the divisor.** Until [#201](https://github.com/trymarz/porousGasificationFoam/issues/201) the code divided each rate by the sum of the solid *and* gas coefficients, so every reaction with a gas reactant ran that many times slower than Eq. 6. Inputs written for it need a rescale: [tips → reaction inputs from before #201](case-tips.md#reaction-inputs-from-before-201).
- **A lone solid coefficient that scales the rate.** This would break the per-kg convention the inputs assume ([#92](https://github.com/trymarz/porousGasificationFoam/issues/92)). A mass-based extent of reaction, in which `2 wood = 2 tar` would run twice as fast, is parked as a possible opt-in ([#204](https://github.com/trymarz/porousGasificationFoam/issues/204), open).

</details>

<details>
<summary>The diffusion limit, and how it departs from the paper's Eq. 10</summary>

With `diffusionLimitedReactions`, each gas reactant's resistance in Eq. 10, 1/Ω_diff, is multiplied by its mass coefficient (ξ_a/Σ, e.g. 1.33 for O₂ above). At the diffusion limit the reactant consumed then equals what Eq. 9 delivers (`solidReactionRate/solidReactionRate.C:82`, in the folder above `ODESolid…`).

This departs from the literal Eq. 10, under which the consumption would be ξ_a/Σ times the delivery. Stoichiometric mode does the same with the gas reactant's mass coefficient in that mode, e.g. 16/12 = 1.33 kg of O₂ per kg of char in `char + 0.5 O2 = CO` ([#209](https://github.com/trymarz/porousGasificationFoam/issues/209)).

</details>

The energy that travels with this mass, and convection and radiation between the phases: [gas–solid energy exchange](theory-exchange-energy.md).

Where each piece lives in the source, and the order the solver runs them: [code map](code-map.md).

[← Back to the table of contents](README.md)
