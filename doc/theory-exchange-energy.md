# Gas–solid energy exchange

This page is part of the [theory](theory.md). It explains how the gas and the solid trade energy: by convection, by the mass that crosses between them, by the heat of the solid reactions and by radiation. Read it after [gas–solid mass exchange](theory-exchange.md), whose rates it uses.

## Overview

Gas and solid each have their own temperature, $T_g$ and $T_s$. This table shows where each energy term goes; the sections below explain them.

| Term | Gas | Solid |
|---|---|---|
| Convection | $+Q_{\mathrm{conv}}$ | $-Q_{\mathrm{conv}}$ |
| Gas products | $+Q_{\mathrm{prod}}$ | leave with the converted mass |
| Gas reactants | $+Q_{\mathrm{reac}}$ (< 0) | $-Q_{\mathrm{reac},s}$ |
| Reaction heat | | $+S_{\mathrm{chem}}$ |
| Radiation | $+S_{\mathrm{rad}}$ | $+S_{\mathrm{rad},s}$ |

Three rules hold:

- **Both phases read the same values.** The convection terms and those of the crossing gas are computed once per step, from the temperatures at its start, and stored. What one phase loses, the other gains in the same step.
- **Only connected solid exchanges heat.** In a cell whose solid is not [connected](theory-solid.md#solid-regimes) at the start of the step, every term but the gas's own radiation is zero.
- **`frozenTemperature` turns every term off.** With this switch (in `pyrolysisCoeffs`) no energy equation is solved, and each phase keeps its initial temperature.

Which code computes each term: [code map](code-map.md#gassolid-energy-terms).

## Convection

Heat flows from the hotter phase to the colder one, in proportion to the temperature difference:

$$
Q_{\mathrm{conv}} = h_v\,(T_s - T_g)
$$

The *volumetric heat transfer coefficient* $h_v$ [W/m³/K] is the usual coefficient per area of solid surface times that area per volume of cell. It comes from the model chosen in [`heatTransferProperties`](case-transport.md#constantheattransferproperties).

When $h_v$ is large, this plain form can overshoot: in one step the gas would be heated past the solid. `subintegrateHeatTransfer` avoids that. It computes how the two temperatures approach each other over the step, which stays stable however large $h_v$ is.

*Source:* `volPyrolysis/gasSolidHeatExchange/gasSolidHeatExchange.H:32`.

<details>
<summary>What the exact relaxation computes</summary>

Over one step, the cell's gas and solid are taken as two heat capacities joined by $h_v$, with nothing else acting:

$$
C_g = \varepsilon\,\rho_g c_{p,g}, \qquad C_s = (1-\varepsilon)\,\rho_s c_{p,s}, \qquad \tau = \frac{C_g C_s}{h_v\,(C_g + C_s)}
$$

Both temperatures then relax towards their capacity-weighted mean with the time constant $\tau$, and the gas's change over the step is booked as the exchange:

$$
Q_{\mathrm{conv}} = \frac{C_g\,\Delta T_g}{\Delta t}, \qquad \Delta T_g = \frac{C_s}{C_g + C_s}\,(T_s - T_g)\,\bigl(1 - e^{-\Delta t/\tau}\bigr)
$$

For $\Delta t \ll \tau$ this is $h_v (T_s - T_g)$. The plain form instead carries the gas past $T_s$ in one step once $\Delta t > C_g/h_v$, while the relaxed form stops at the common temperature. $C_g$ is small where the cell is nearly all solid; there the gas fraction is floored at 10⁻⁴ to keep it finite.

Most tutorials switch it on; `canonical/noSubintegration` tests the plain form.

*Source:* `GasSolidHeatExchange::relaxedGasTemperatureChange`, `gasSolidHeatExchange.C:218`.

</details>

## Mass crossing the interface

Gas that crosses between the phases takes its energy along. It carries its sensible enthalpy $h_i$ at the temperature of the phase it leaves, the *donor*. The sign of $S_{\rho,i}$ says which phase that is:

- A gas product ($S_{\rho,i} > 0$) is born in the solid and enters the gas at $T_s$.
- A gas reactant ($S_{\rho,i} < 0$) leaves the gas at $T_g$. The solid then warms it to $T_s$, where it reacts.

$$
Q_{\mathrm{prod}} = \sum_{S_{\rho,i}>0} S_{\rho,i}\,h_i(T_s), \qquad
Q_{\mathrm{reac}} = \sum_{S_{\rho,i}<0} S_{\rho,i}\,h_i(T_g)
$$

$$
Q_{\mathrm{reac},s} = \sum_{S_{\rho,i}<0} |S_{\rho,i}|\,\bigl(h_i(T_s) - h_i(T_g)\bigr)
$$

$Q_{\mathrm{prod}}$ and $Q_{\mathrm{reac}}$ go into the gas energy equation. Both are enthalpies $h$ even when the gas solves for internal energy $e$, since entering mass brings its flow work. $Q_{\mathrm{reac},s}$, the heat that warms the reactants, is taken from the solid.

*Source:* `volPyrolysis/gasSolidHeatExchange/gasSolidHeatExchange.H:38`.

<details>
<summary>Why the solid has no term for its gas products</summary>

The solid's storage terms use the pre-reaction mass, and $H$ is then stored on the mass that remains. Together they equal $\frac{dH}{dt} - \sum_k R_k c_{p,k} T_s$, so the converted solid leaves with its sensible heat at $T_s$. An explicit term would count it twice.

Without this the heat of the converted mass stays behind. 100 kg/m³ of solid at 600 K that turns 1 kg/m³ into gas would read $T_s = 600 \cdot 100/99 \approx 606$ K with no heat added; repeated every step, $T_s$ runs away ([#98](https://github.com/trymarz/porousGasificationFoam/issues/98)).

</details>

<details>
<summary>Why the mass enters at the donor's temperature</summary>

The gas energy equation is conservative: it solves for the energy in the cell, $\varepsilon\rho_g h_g$ (`fvm::ddt(porosityRho, he) + fvm::div(phi, he)`, `EEqn.H`). Mass added by $S_\rho$ without a matching energy source would arrive with $h = 0$, which for sensible enthalpy is 298.15 K. Fixing this closed most of the gap between `macroTGA_879K` and the paper: the mass left at 160 s went from 0.497 to 0.375 of the initial mass, against the paper's 0.370 ([#212](https://github.com/trymarz/porousGasificationFoam/issues/212), [#213](https://github.com/trymarz/porousGasificationFoam/issues/213)).

The alternative, adding the gas at $T_g$ with the local mixture's enthalpy, was rejected. It agrees with the donor rule only to first order in $T_s - T_g$, and it uses the mixture's $c_p$ instead of each released species' own.

In the non-conservative form, $\rho_g\,Dh_g/Dt$, the same omission is silent: new mass takes the cell's $h$, as if born at $T_g$. OpenFOAM's compressible solvers (`rhoPimpleFoam`, `reactingFoam`) use the conservative form too.

</details>

## Reaction heat

The heat of a solid reaction, $S_{\mathrm{chem}}$, goes to the solid, once, with every participant at $T_s$. `solidReactionEnergyFromEnthalpy` in `chemistryProperties` picks one of two ways to compute it.

**From enthalpies (`true`).** The heat is what the enthalpies of all participants leave over at $T_s$:

$$
S_{\mathrm{chem}} = -\sum_k R_k\,h_k(T_s) - \sum_i S_{\rho,i}\,h_{a,i}(T_s)
$$

Here $h_k$ is the enthalpy of solid species $k$ and $h_{a,i}$ the absolute enthalpy of gas $i$, both formation plus sensible. $S_{\mathrm{chem}} - Q_{\mathrm{reac},s}$ is then the solid's full balance, with gas reactants in at $T_g$ and products out at $T_s$.

*Source:* `ODESolid…/ODESolidHeterogeneousChemistryModel.C:765`.

**From a constant (`false`, the default).** The heat is each reaction's `heatOfReaction` times its rate. Give the value *at reaction temperature*, for example from a TGA/DSC fit, not a 298 K standard value: the constant is not corrected with temperature. It must hold with all participants at $T_s$, since $Q_{\mathrm{reac},s}$ already brings the gas reactants there.

*Source:* `ODESolid…/ODESolidHeterogeneousChemistryModel.C:832`, from the heat the ODE integrates with the species.

### The reaction, step by step

The figure below puts these terms together. Picture the reaction in an interface between gas and solid that holds nothing: what enters it also leaves it.

- **Step 1: warm.** Gas reactants come down at $T_g$, and heat from the solid warms them to $T_s$ ($Q_{\mathrm{reac},s}$). Solid reactants come up from the solid at $T_s$.
- **Step 2: react.** The reaction turns all reactants into products at $T_s$ and exchanges its heat with the solid ($S_{\mathrm{chem}}$, negative when endothermic). Gas products go up to the gas, solid products down to the solid.

Each band's width is the energy it carries. The species bands carry sensible enthalpy, as the code does, so they balance only with the hatched band: chemical enthalpy that the reaction turns into sensible enthalpy where it happens. It is a source, not a flow.

![A solid reaction as an interface that holds nothing: the solid warms the gas reactants (step 1), then the reaction turns all reactants into products and heat (step 2); a hatched source, the chemical enthalpy turned sensible, closes the balance](img/solid-reaction-energy.svg)

In char oxidation, C + ½O₂ → CO, O₂ is the gas reactant, C the solid reactant and CO the gas product. By Hess's law the direct route from O₂ at $T_g$ to CO at $T_s$ gives the same total; the code books it in steps so that each has one sender and one receiver.

<details>
<summary>Why <code>heatOfReaction</code> is not corrected with temperature</summary>

A Kirchhoff correction would shift `heatOfReaction` by $\Delta c_p (T_s - T_{\mathrm{ref}})$. The values users give come from TGA/DSC fits at reaction temperature, as in the paper, and the solid $c_p$ are constants, so the correction would be about as uncertain as `heatOfReaction` itself. Hence the rule to give the value at reaction temperature ([#212](https://github.com/trymarz/porousGasificationFoam/issues/212)). The shift is not small; how large, and which temperature a constant belongs to: [heat of reaction → temperature dependence](heat-of-reaction.md#temperature-dependence). A per-species correction that reaches both phases is a parked plan ([#105](https://github.com/trymarz/porousGasificationFoam/issues/105), open).

</details>

<details>
<summary>Reference temperatures: the gas from 298.15 K, the solid from 0 K</summary>

The gas $h_i$ counts from 298.15 K, the solid $H$ from 0 K. The offset is absorbed in `heatOfReaction` (it is defined at $T_s$) or, in enthalpy mode, in the $-c_{p,k} T_{\mathrm{std}}$ term of the solid $h_k(T)$; no temperature depends on it. It cancels exactly only for constant $c_p$ ([#173](https://github.com/trymarz/porousGasificationFoam/issues/173)).

</details>

Two pages take this further, in order:

1. [Reaction energy: absolute and sensible books](theory-reaction-energy.md) explains where the hatched band's energy comes from, in both modes, with two reactions worked to scale.
2. [Heat of reaction](heat-of-reaction.md) explains the constant of mode `false`: what it means physically, and its limits.

## Radiation

Radiation gives the gas the source $S_{\mathrm{rad}}$ and the solid the source $S_{\mathrm{rad},s}$. The model is set in `radiationProperties` ([keys](case-transport.md#constantradiationproperties)); with `none` both are zero.

With `heterogeneousP1`, PGF solves one equation, the P1 approximation, for the *incident radiation* $G$ [W/m²]: the radiation arriving at a point from all directions together. Each phase absorbs from $G$ and emits at its own temperature:

$$
\begin{aligned}
S_{\mathrm{rad}} &= a\,\bigl(G - 4\sigma T_g^4\bigr) - E \\
S_{\mathrm{rad},s} &= a_s\,\bigl(G - 4\sigma T_s^4\bigr)
\end{aligned}
$$

- $a$ is the gas absorption coefficient, and $E$ an extra constant sink, zero unless you mean to remove heat.
- $a_s$ is the solid's absorption coefficient: `as` in every cell with more than trace solid, plus `borderAs` in cells at the edge of the bed, scaled by the thickness `borderL` of the surface layer over the cell size.
- $\sigma$ is the Stefan–Boltzmann constant.

The same emission terms feed the $G$ equation, so a gas or solid at $4\sigma T^4 = G$ neither gains nor loses heat (with $E = 0$). The solid absorbs and emits only in [connected cells](theory-solid.md#solid-regimes); elsewhere $S_{\mathrm{rad},s}$ is zero.

*Source:* `radiation/heterogeneousP1/heterogeneousP1.C:363` (solid and $G$) and `:403` (gas); called each step from `porousGasificationFoam/radiation.H`.

<details>
<summary><code>heterogeneousMeanTemp</code>: the solid's edge sees the walls</summary>

`heterogeneousMeanTemp` solves no equation for $G$. The gas gets no radiation source ($S_{\mathrm{rad}} = 0$). The solid in connected cells at the edge of the bed exchanges radiation with the walls, at $T_w$, the area-weighted mean temperature of the `wall` patches:

$$
S_{\mathrm{rad},s} = 4\,a_b\,\sigma\bigl(T_w^4 - T_s^4\bigr)
$$

Here $a_b$ is `borderAs`, scaled as for `heterogeneousP1`. A case without a `wall` patch stops with an error.

*Source:* `radiation/heterogeneousMeanTemp/heterogeneousMeanTemp.H:28`.

</details>

Where each piece lives in the source, and the order the solver runs them: [code map](code-map.md).

[← Back to the table of contents](README.md)
