# Gas–solid exchange

This page is part of the [theory](theory.md): the [notation](theory.md#notation) and the colour of each kind of term are there.

Gas and solid exchange mass through the solid reactions, and energy through convection, the mass that crosses between them, and radiation.

## Mass

A solid reaction may have solid and gas species on both sides: solid and gas reactants turn into solid and gas products. In gasification, for example, char reacts with a gasifying agent such as O₂ or CO₂ to give gases; in pyrolysis, wood gives char and volatiles. Each reaction must conserve mass; this is checked when it is read. The inert gas species must not take part in a solid reaction. Nothing checks this, and its mass would enter gas continuity but not the species equations ([#225](https://github.com/trymarz/porousGasificationFoam/issues/225)).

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

## Energy

Gas and solid each have their own temperature, `T_g` and `T_s`. This table shows where each energy term goes; the paragraphs below explain them.

| Term | Gas | Solid |
|---|---|---|
| Convection | $+Q_{\mathrm{conv}}$ | $-Q_{\mathrm{conv}}$ |
| Gas products | $+Q_{\mathrm{prod}}$ | leave with the converted mass |
| Gas reactants | $+Q_{\mathrm{reac}}$ (< 0) | $-Q_{\mathrm{reac},s}$ |
| Reaction heat | | $+S_{\mathrm{chem}}$ |
| Radiation | $+S_{\mathrm{rad}}$ | $+S_{\mathrm{rad},s}$ |

The convection and interface terms are computed once per step, from the step-start temperatures, in cells whose solid is connected at the start of the step. Gas and solid read the same stored values, so what one phase loses the other gains in the same step. Which code computes each term: [code map](code-map.md#gassolid-energy-terms).

With `frozenTemperature` (in `pyrolysisCoeffs`) no energy equation is solved at all: both temperatures stay at their initial values, each phase its own, and all these terms are zero.

### Convection

$Q_{\mathrm{conv}} = h_v\,(T_s - T_g)$, where `h_v` [W/m³/K] is the volumetric heat transfer coefficient from the model chosen in `heatTransferProperties`; it is zero where there is no solid. With `subintegrateHeatTransfer` the code uses the exact two-temperature relaxation over the step instead, which stays stable for large `h_v` (`volPyrolysis/gasSolidHeatExchange/gasSolidHeatExchange.H:32`).

<details>
<summary>What the exact relaxation computes</summary>

Over one step, the cell's gas and solid are taken as two heat capacities joined by `h_v`, with nothing else acting:

$$
C_g = \varepsilon\,\rho_g c_{p,g}, \qquad C_s = (1-\varepsilon)\,\rho_s c_{p,s}, \qquad \tau = \frac{C_g C_s}{h_v\,(C_g + C_s)}
$$

Both temperatures then relax towards their capacity-weighted mean with the time constant `τ`, and the gas's change over the step is booked as the exchange:

$$
Q_{\mathrm{conv}} = \frac{C_g\,\Delta T_g}{\Delta t}, \qquad \Delta T_g = \frac{C_s}{C_g + C_s}\,(T_s - T_g)\,\bigl(1 - e^{-\Delta t/\tau}\bigr)
$$

For `Δt ≪ τ` this is `h_v (T_s − T_g)`. The plain form instead carries the gas past `T_s` in one step once `Δt > C_g/h_v`, while the relaxed form stops at the common temperature. `C_g` is small where the cell is nearly all solid; there the gas fraction is floored at 10⁻⁴ to keep it finite.

Most tutorials switch it on; `canonical/noSubintegration` tests the plain form. Source: `GasSolidHeatExchange::relaxedGasTemperatureChange`, `gasSolidHeatExchange.C:218`.

</details>

### Mass crossing the interface

Gas that crosses carries its sensible enthalpy `h_i` at the temperature of the phase it leaves, the donor. The sign of `S_ρ,i` picks the donor:

- A gas product (`S_ρ,i > 0`) is born in the solid and enters the gas at `T_s`.
- A gas reactant (`S_ρ,i < 0`) leaves the gas at `T_g`. The solid then warms it to `T_s`, where it reacts.

$$
Q_{\mathrm{prod}} = \sum_{S_{\rho,i}>0} S_{\rho,i}\,h_i(T_s), \qquad
Q_{\mathrm{reac}} = \sum_{S_{\rho,i}<0} S_{\rho,i}\,h_i(T_g)
$$

$$
Q_{\mathrm{reac},s} = \sum_{S_{\rho,i}<0} |S_{\rho,i}|\,\bigl(h_i(T_s) - h_i(T_g)\bigr)
$$

`Q_prod` and `Q_reac` go into the gas energy equation; both are `h` even when the gas solves for `e`, since entering mass brings its flow work. `Q_reac,s` is taken from the solid energy equation. Source: `gasSolidHeatExchange.H:38`.

<details>
<summary>Why the solid has no term for its gas products</summary>

The solid's storage terms use the pre-reaction mass, and `H` is then stored on the mass that remains. Together they equal $\frac{dH}{dt} - \sum_k R_k c_{p,k} T_s$, so the converted solid leaves with its sensible heat at `T_s`. An explicit term would count it twice.

Without this the heat of the converted mass stays behind. 100 kg/m³ of solid at 600 K that turns 1 kg/m³ into gas would read `T_s = 600 · 100/99 ≈ 606 K` with no heat added; repeated every step, `T_s` runs away ([#98](https://github.com/trymarz/porousGasificationFoam/issues/98)).

</details>

<details>
<summary>Why the mass enters at the donor's temperature</summary>

The gas energy equation is conservative: it solves for the energy in the cell, `ερ_g h_g` (`fvm::ddt(porosityRho, he) + fvm::div(phi, he)`, `EEqn.H`). Mass added by `S_ρ` without a matching energy source would arrive with `h = 0`, which for sensible enthalpy is 298.15 K. Fixing this closed most of the gap between `macroTGA_879K` and the paper: the mass left at 160 s went from 0.497 to 0.375 of the initial mass, against the paper's 0.370 ([#212](https://github.com/trymarz/porousGasificationFoam/issues/212), [#213](https://github.com/trymarz/porousGasificationFoam/issues/213)).

The alternative, adding the gas at `T_g` with the local mixture's enthalpy, was rejected. It agrees with the donor rule only to first order in `T_s − T_g`, and it uses the mixture's `c_p` instead of each released species' own.

In the non-conservative form, `ρ_g Dh_g/Dt`, the same omission is silent: new mass takes the cell's `h`, as if born at `T_g`. OpenFOAM's compressible solvers (`rhoPimpleFoam`, `reactingFoam`) use the conservative form too.

</details>

### Reaction heat

The reaction heat is booked once, in the solid, as `S_chem`, with every participant at `T_s`. `solidReactionEnergyFromEnthalpy` in `chemistryProperties` (default `false`) picks how it is computed:

- `true`: from the enthalpies of all participants at `T_s`, with `h_a,i` the gas absolute enthalpy (formation plus sensible):

    $$
    S_{\mathrm{chem}} = -\sum_k R_k\,h_k(T_s) - \sum_i S_{\rho,i}\,h_{a,i}(T_s)
    $$

    Then $S_{\mathrm{chem}} - Q_{\mathrm{reac},s}$ is the solid's open-system balance, with gas reactants in at `T_g` and products out at `T_s`; `Q_reac,s` only splits it into two terms. Source: `ODESolid…/ODESolidHeterogeneousChemistryModel.C:765`.

- `false`: each reaction's `heatOfReaction` times its rate. `heatOfReaction` must then be the heat of reaction with all participants at `T_s`; `Q_reac,s` is what brings the gas reactants there. It is a constant, not corrected with temperature, so give the value at reaction temperature (e.g. from a TGA/DSC fit), not a 298 K standard value. Source: `ODESolidHeterogeneousChemistryModel.C:832`, from the heat the ODE integrates with the species.

The figure puts these terms together. Picture the reaction in an interface between gas and solid that holds nothing: what enters it also leaves it.

- **Step 1.** Gas reactants come down at `T_g`; heat from the solid warms them to `T_s` (`Q_reac,s`). Solid reactants come up from the solid at `T_s`.
- **Step 2.** The reaction turns all reactants into products at `T_s` and exchanges its heat with the solid (`S_chem`, negative when endothermic). Gas products go up to the gas, solid products down to the solid.

Each band's width is the energy it carries. The species bands carry sensible enthalpy, as the code does, so they balance only with the hatched band: chemical enthalpy that the reaction turns into sensible enthalpy where it happens. It is a source, not a flow.

![A solid reaction as an interface that holds nothing: the solid warms the gas reactants (step 1), then the reaction turns all reactants into products and heat (step 2); a hatched source, the chemical enthalpy turned sensible, closes the balance](img/solid-reaction-energy.svg)

In char oxidation, C + ½O₂ → CO, O₂ is the gas reactant, C the solid reactant and CO the gas product. By Hess's law the direct route from O₂ at `T_g` to CO at `T_s` gives the same total; the code books it in steps so that each has one sender and one receiver.

<details>
<summary>Why <code>heatOfReaction</code> is not corrected with temperature</summary>

A Kirchhoff correction would shift `heatOfReaction` by `Δc_p (T_s − T_ref)`. The values users give come from TGA/DSC fits at reaction temperature, as in the paper, and the solid `c_p` are constants, so the correction would be about as uncertain as `heatOfReaction` itself. Hence the rule to give the value at reaction temperature ([#212](https://github.com/trymarz/porousGasificationFoam/issues/212)). The shift is not small; how large, and which temperature a constant belongs to: [heat of reaction → temperature dependence](heat-of-reaction.md#temperature-dependence). A per-species correction that reaches both phases is a parked plan ([#105](https://github.com/trymarz/porousGasificationFoam/issues/105), open).

</details>

<details>
<summary>Reference temperatures: the gas from 298.15 K, the solid from 0 K</summary>

The gas `h_i` counts from 298.15 K, the solid `H` from 0 K. The offset is absorbed in `heatOfReaction` (it is defined at `T_s`) or, in enthalpy mode, in the `−c_p,k T_std` term of the solid `h_k(T)`; no temperature depends on it. It cancels exactly only for constant `c_p` ([#173](https://github.com/trymarz/porousGasificationFoam/issues/173)).

</details>

Two pages take this further, in order. [Reaction energy: absolute and sensible books](theory-reaction-energy.md) explains where the hatched band's energy comes from and what keeps it from being counted twice or not at all, in both modes, with two reactions worked to scale and a map of which code keeps which part of the books. [Heat of reaction](heat-of-reaction.md) then explains the constant of mode `false`: what it means physically and its limits.

### Radiation

`S_rad` and `S_rad,s` are the radiation sources of the gas and the solid (`porousGasificationFoam/radiation.H`). The model is set in `radiationProperties` ([keys](case-transport.md#constantradiationproperties)); with `none` both are zero.

With `heterogeneousP1`, PGF solves the P1 equation for the incident radiation `G`. The gas and the solid each absorb from it and emit at their own temperature:

$$
\begin{aligned}
S_{\mathrm{rad}} &= a\,\bigl(G - 4\sigma T_g^4\bigr) - E \\
S_{\mathrm{rad},s} &= a_s\,\bigl(G - 4\sigma T_s^4\bigr)
\end{aligned}
$$

- `a` is the gas absorption coefficient, and `E` an extra constant sink, zero unless you mean to remove heat.
- `a_s` is the solid's absorption coefficient: `as` in every cell with more than trace solid, plus `borderAs` in cells at the edge of the bed, scaled by the thickness `borderL` of the surface layer over the cell size.
- The solid absorbs and emits only in [connected cells](theory-solid.md#solid-regimes); elsewhere `S_rad,s` is zero.

The same emission terms feed the `G` equation, so a gas or solid at `G = 4σT⁴` has no net source. Source: `radiation/heterogeneousP1/heterogeneousP1.C:363` (solid, `G`) and `:403` (gas).

<details>
<summary><code>heterogeneousMeanTemp</code>: the solid's edge sees the walls</summary>

`heterogeneousMeanTemp` solves no equation for `G`. The gas gets no radiation source (`S_rad = 0`). The solid in connected cells at the edge of the bed exchanges radiation with the walls, at `T_w`, the area-weighted mean temperature of the `wall` patches:

$$
S_{\mathrm{rad},s} = 4\,a_b\,\sigma\bigl(T_w^4 - T_s^4\bigr)
$$

Here `a_b` is `borderAs`, scaled as for `heterogeneousP1`. A case without a `wall` patch stops with an error. Source: `radiation/heterogeneousMeanTemp/heterogeneousMeanTemp.H:28`.

</details>

---

Where each piece lives in the source, and the order the solver runs them: [code map](code-map.md).

[← Back to the table of contents](README.md)
