# Gas–solid mass exchange

This page is part of the [theory](theory.md): the [notation](theory.md#notation) and the colour of each kind of term are there. It explains how solid reactions move mass between the phases and how their rates are defined. Read it before the [energy exchange](theory-exchange-energy.md), which uses these rates.

## Mass

A solid reaction may have solid and gas species on both sides. In pyrolysis, wood gives char and volatiles; in gasification, char reacts with a gasifying agent such as O₂ or CO₂ to give gases.

![One solid reaction in a cell: gas and solid reactants go in, gas and solid products come out; the three rates R_k, S_ρ,i and S_ρ describe the flow](img/solid-reaction-mass.svg)

The solid chemistry reports this per cell as three rates, each in kg per m³ of cell per second:

| Rate | Code | Meaning | Drives |
|---|---|---|---|
| $R_k$ | `RRs(k)` | solid species $k$ made (> 0) or consumed (< 0) | solid species |
| $S_{\rho,i}$ | `RRg(i)` | gas species $i$ entering the gas as a product (> 0) or leaving it as a reactant (< 0) | gas species |
| $S_\rho$ | `Srho` | net gas mass gained, $\sum_i S_{\rho,i}$ | gas continuity |

$S_{\rho,i}$ is 0 for gas species that take part in no solid reaction.

All three come from one chemistry ODE per cell, integrated over the time step at the start of the solid step; they are the mean rates over that step. The gas and solid equations use the same values, so what one phase loses the other gains.

Each reaction must conserve mass, which is checked when it is read. The inert gas species must not take part in a solid reaction, and nothing checks this: its mass would enter gas continuity but not the species equations ([#225](https://github.com/trymarz/porousGasificationFoam/issues/225)).

<details>
<summary>Where the rates are defined in detail</summary>

What each rate is normalised by, how it is split among species and which quantities stay fixed while the ODE is integrated: the `Description` at `ODESolid…/ODESolidHeterogeneousChemistryModel.H:27` (paper Eq. 4–6, 10, 12).

Inside the step the rates follow the ODE's own state, so a reactant that runs out stops reacting before the step ends ([#209](https://github.com/trymarz/porousGasificationFoam/issues/209)).

</details>

## Solid reaction rates

The rate $r$ of a solid reaction is the mass of its solid reactant converted, in kg per m³ of *solid* per second. It follows an Arrhenius law in the solid temperature, times a power of each reactant's mass fraction:

$$
r = A\,e^{-T_a/T_s}\;\rho_s \prod_m x_m^{\,n_m}, \qquad r = 0 \;\text{ for }\; T_s < T_{\mathrm{crit}}
$$

- $A$, $T_a$, $T_{\mathrm{crit}}$ and the exponents $n_m$ are the numbers given with the reaction in `chemistryProperties` ([solid and chemistry files](case-solid.md#constantchemistryproperties)).
- $x_m$ is the mass fraction of reactant $m$ in its own phase, solid or gas.
- A reaction with no solid reactant uses the gas density $\rho_g$ in place of $\rho_s$, and its rate counts the gas reactants converted.

*Source:* `solidReactionRate/solidReactionRate.H:27`, in the folder above `ODESolid…`; paper Eq. 4–5.

The rate per volume of cell is $(1 - \varepsilon)\,r$. Each species then gets its share through its coefficient in the reaction, which PGF reads as kg per kg of solid reactant (of all solid reactants together, if there are several). In `hem = 0.6 CH4 + 0.4 char`, 1 kg of hem gives 0.4 kg of char. Two things follow:

- **Gas reactants count per kg of solid too** (Eq. 6). In `char + 1.33 O2 = 2.33 CO`, each kg of char consumed takes 1.33 kg of O₂ and gives 2.33 kg of CO, and `heatOfReaction` is per kg of char.
- **A lone solid reactant's coefficient has no effect.** `2 wood = 2 tar` behaves like `wood = tar`. The solver warns about it at start-up when the reaction has no gas reactant (`ODESolidHeterogeneousChemistryModel.C:315`). To split one solid among competing branches, give each branch its own reaction and put the branch fraction into its $A$.

*Source:* `ODESolid…/ODESolidHeterogeneousChemistryModel.H:31`.

With `stoichiometricReactions true` the gas coefficients are molar instead, weighted by each gas's molar mass.

<details>
<summary>Inputs written before this convention, and the road not taken</summary>

- **Gas reactants in the divisor.** Until [#201](https://github.com/trymarz/porousGasificationFoam/issues/201) the code divided each rate by the sum of the solid *and* gas coefficients, so every reaction with a gas reactant ran that many times slower than Eq. 6. Inputs written for it need a rescale: [tips → reaction inputs from before #201](case-tips.md#reaction-inputs-from-before-201).
- **A lone solid coefficient that scales the rate.** This would break the per-kg convention the inputs assume ([#92](https://github.com/trymarz/porousGasificationFoam/issues/92)). A mass-based extent of reaction, in which `2 wood = 2 tar` would run twice as fast, is parked as a possible opt-in ([#204](https://github.com/trymarz/porousGasificationFoam/issues/204), open).

</details>

<details>
<summary>The diffusion limit, and how it departs from the paper's Eq. 10</summary>

A gas reactant must first reach the solid surface. With `diffusionLimitedReactions`, the time this takes adds to the time the reaction takes, like two resistances in series:

$$
\frac{1}{r} = \frac{1}{r_{\mathrm{kin}}} + \sum_a \frac{\nu_a}{\Omega_a}, \qquad \Omega_a = h_{\mathrm{ST}}\,\rho_g\,x_a
$$

Here $r_{\mathrm{kin}}$ is the rate above, $\Omega_a$ the most that diffusion can deliver of gas reactant $a$, $h_{\mathrm{ST}}$ the transfer coefficient per m³ of solid from [`specieTransferProperties`](case-transport.md#constantspecietransferproperties), and $\nu_a$ the kg of $a$ used per kg of solid, e.g. 1.33 for O₂ above. A gas reactant that is absent stops the reaction.

The factor $\nu_a$ departs from the paper's literal Eq. 10. With it, the gas reactant consumed at the diffusion limit equals what Eq. 9 delivers; without it, the consumption would be $\nu_a$ times the delivery. Stoichiometric mode does the same with the coefficient in that mode, e.g. 16/12 = 1.33 kg of O₂ per kg of char in `char + 0.5 O2 = CO` ([#209](https://github.com/trymarz/porousGasificationFoam/issues/209)).

*Source:* `solidReactionRate/solidReactionRate.C:82`, in the folder above `ODESolid…`.

</details>

The energy that travels with this mass, and convection and radiation between the phases: [gas–solid energy exchange](theory-exchange-energy.md).

Where each piece lives in the source, and the order the solver runs them: [code map](code-map.md).

[← Back to the table of contents](README.md)
