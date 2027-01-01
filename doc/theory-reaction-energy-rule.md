# Reaction energy: a second example, the one rule and the code

This page shows what happens to chemical energy when a reaction takes heat in, states the rule that keeps that energy from being counted twice or not at all, and maps the rule to the code. It is the third of four pages on the energy of solid reactions; read [reaction energy](theory-reaction-energy.md), which explains absolute and sensible books, first.

---

## Example 2: char gasified by CO₂

Char + CO₂ → 2 CO + ash, the *Boudouard reaction*, differs from the [first example](theory-reaction-energy.md#example-1-char-burns-to-co) in two ways:

- **It takes heat in**, $-221.0 - (-393.5) = +172.5$ kJ per mol of C at 298.15 K. So the source becomes a sink.
- **It leaves a solid product**, ash, which passes through unchanged.

The char is 0.9 C + 0.1 ash by mass. The temperatures are as before: gas at $T_g$ = 1000 K, solid at $T_s$ = 1200 K.

<details>
<summary>The data: char with 10 % ash</summary>

Each mol of C (12.011 g) comes with 1.335 g of ash. The ash is inert, with an assumed $c_p$ = 1 kJ/(kg·K); its value cancels from every balance. kJ per mol of C, NIST-JANAF data rounded to 0.1 per molecule; the 2 CO column is twice the rounded CO value, so that the printed sums close:

| | CO₂ at $T_g$ | CO₂ at $T_s$ | C in char at $T_s$ | ash at $T_s$ | 2 CO at $T_s$ |
|---|---|---|---|---|---|
| Sensible enthalpy, $h_s$ | 33.4 | 44.5 | 16.2 | 1.2 | 56.8 |
| Formation enthalpy, $\Delta h_f$ | −393.5 | −393.5 | 0 | any, unchanged | −221.0 |
| Heating value | 0 | 0 | 393.5 | 0 | 566.0 |

The two figures below are drawn to different scales, 0.25 and 1.0 px per kJ. Bands thinner than 3 px (the ash in both, $Q_{\mathrm{reac},s}$ in the first) are drawn 3 px wide.

</details>

### In absolute enthalpy: the solid pays for the reaction

The heat band now runs the other way, from the solid into the reaction:

[![char + CO₂ → 2 CO + ash in absolute enthalpy, kJ per mol C: the solid gives heat to the reaction, the ash passes through, and the bands in equal the bands out](img/solid-reaction-energy-boudouard-absolute.svg)](img/solid-reaction-energy-boudouard-absolute.svg "Open full size")

- **Node 1** warms the CO₂ to $T_s$ with 11.1 from the solid: 33.4 + 11.1 = 44.5.
- **Node 2** needs more energy than its reactants bring. The solid supplies the rest:

$$
-S_{\mathrm{chem}} = \Delta H_r(T_s) = (566.0 + 56.8) - (393.5 + 16.2 + 44.5) = 168.6
$$

- **The ash** enters with 1.2 and leaves with 1.2.

What goes in comes out:

$$
\underbrace{33.4}_{\text{CO}_2} + \underbrace{11.1}_{Q_{\mathrm{reac},s}} + \underbrace{393.5 + 16.2}_{\text{C}} + \underbrace{1.2}_{\text{ash}} + \underbrace{168.6}_{-S_{\mathrm{chem}}} \;=\; 624.0 \;=\; \underbrace{566.0 + 56.8}_{2\,\text{CO}} + \underbrace{1.2}_{\text{ash}}
$$

The two CO hold 566.0 kJ of chemical energy: all of the carbon's 393.5, and 172.5 of sensible enthalpy turned chemical. Of that, 168.6 is the solid's heat and 3.9 the surplus the reactants bring.

### In sensible enthalpy: the source turns into a sink

The term $-\sum_i \nu_i \Delta h_{f,i}$ is now −172.5. The figure draws it as a purple band that leaves node 2 into nowhere, the mirror of the first example's source:

[![char + CO₂ → 2 CO + ash in sensible enthalpy, kJ per mol C: the heat from the solid ends mostly in a sink, the sum of ν Δh_f, which is not a flow](img/solid-reaction-energy-boudouard-sensible.svg)](img/solid-reaction-energy-boudouard-sensible.svg "Open full size")

$$
\underbrace{33.4}_{\text{CO}_2} + \underbrace{11.1}_{Q_{\mathrm{reac},s}} + \underbrace{16.2}_{\text{C}} + \underbrace{1.2}_{\text{ash}} + \underbrace{168.6}_{-S_{\mathrm{chem}}} \;=\; 230.5 \;=\; \underbrace{56.8}_{2\,\text{CO}} + \underbrace{1.2}_{\text{ash}} + \underbrace{172.5}_{\sum\nu\Delta h_f}
$$

Kirchhoff's law gives the same heat as the absolute books:

$$
\Delta H_r(T_s) = 172.5 + (56.8 - 16.2 - 44.5) = 172.5 - 3.9 = 168.6
$$

<details>
<summary>What the solid loses in all, checked from the outside</summary>

The solid pays for both nodes: $-S_{\mathrm{chem}} + Q_{\mathrm{reac},s}$ = 168.6 + 11.1 = 179.7. That is again the open-system balance with each stream at its own temperature, what flows out minus what flows in: (566.0 + 56.8 + 1.2) − (33.4 + 393.5 + 16.2 + 1.2) = 179.7.

</details>

### Per kg of char

Both books give 168.6 kJ per mol of C. The sink of 172.5 kJ per mol of C is 14.36 MJ per kg of carbon. The char is 90 % carbon, so per kg of char (1 kg char + 3.298 kg CO₂ → 4.198 kg CO + 0.1 kg ash) it is 0.9 × 14.36 = 12.9 MJ.

The ash does not pass through unchanged by itself: the char's inputs must be consistent with it.

<details>
<summary>Ash passes through only if the char's <code>Hf</code> says so</summary>

The ash's formation enthalpy is the same before and after the reaction, so it cancels, but only if the char's `Hf` contains it. Per kg, with an ash fraction $x$:

$$
H_{f,\mathrm{char}} = (1-x)\,H_{f,\mathrm{C}} + x\,H_{f,\mathrm{ash}}
$$

Break the rule and the ash's formation enthalpy turns into heat. Take an ash like SiO₂, −15.16 MJ/kg, but give the char `Hf` = 0, as if it were pure carbon. In enthalpy mode the reaction then finds 0.1 × 15.16 = 1.52 MJ per kg char that is not there: the sink of 12.9 MJ/kg shrinks by 12%. Any ash `Hf` is fine, as long as the char's `Hf` is built from the same one.

</details>

<details>
<summary>The ash and the char's single <code>c_p</code></summary>

PGF gives the char one $c_p$, so its sensible enthalpy need not equal $(1-x)\,h_{s,\mathrm{C}} + x\,h_{s,\mathrm{ash}}$. Kirchhoff's correction then gains $x\,h_{s,\mathrm{ash}} - \bigl[h_{s,\mathrm{char}} - (1-x)\,h_{s,\mathrm{C}}\bigr]$. That is a choice of how the heat capacity is modelled, not a gap in the energy balance.

</details>

---

## One rule: each chemical energy is booked once

The reaction that makes a species takes up its chemical energy, and the one that destroys it releases it. In between, the energy travels with the species.

The two examples show it, in kJ per mol of C:

| | Example 1: C + ½O₂ → CO | Example 2: C + CO₂ → 2 CO |
|---|---|---|
| At the solid reaction | 110.5 released | 172.5 taken up |
| Travels with the CO | 283.0 | 566.0 |
| When the gas burns the CO to CO₂ | 283.0 released | 566.0 released |
| In all | 393.5 | 393.5 |

Either way the total is 393.5, the heating value of carbon.

The rule can be broken in two ways:

- **Counted twice.** Suppose the full 393.5 is booked as the heat of C + ½O₂ → CO, while the gas also burns the CO for 283.0. Then 676.5 kJ come out of a fuel that holds 393.5.
- **Fixed twice.** This one is subtler. It happens when a `heatOfReaction` and an `Hf`, or two reactions, give the same solid different formation enthalpies.

<details>
<summary>Fixed twice: a <code>heatOfReaction</code> and an <code>Hf</code> for the same solid</summary>

A `heatOfReaction` is not a second source of energy: it fixes the solid's $\Delta h_f$ as the value that makes it equal $\sum_i \nu_i h_{a,i}$ at $T_s$, that is $\sum_i \nu_i \Delta h_{f,i}$ plus the Kirchhoff shift, with $\nu_i$ in kg per kg of substrate.

Energy comes from nothing only when the same solid's $\Delta h_f$ is fixed a second time to another value: by another reaction of that solid with a different heat, or by its `Hf` once `solidReactionEnergyFromEnthalpy` is switched. The heat released from fuel to CO₂ then differs from the fuel's heating value by the mismatch.

</details>

How to avoid both, step by step: [tips → consistent `Hf` and `heatOfReaction`](case-tips.md#consistent-hf-and-heatofreaction).

---

## In PGF's code

The code keeps sensible books in both phases. Each source enters where its reaction happens: that of a gas reaction in the gas energy equation, that of a solid reaction in $S_{\mathrm{chem}}$.

- **In mode `true`**, $S_{\mathrm{chem}}$ is computed from absolute enthalpies, as in the absolute figures, and handed to the solid as one heat ([both books agree](theory-reaction-energy.md#what-both-books-agree-on)). Gas products enter the gas with $h_s$ only. Their chemical energy is left for a gas reaction, as the rule asks.
- **In mode `false`**, the user's constant replaces that computation.

<details>
<summary>Which code keeps which part of the books</summary>

Paths are below `porousGasificationMedia/`, except `porousGasificationFoam/EEqn.H` at the repository root; `ODESolid…` is `thermophysicalModels/porousSolidChemistryModel/porousSolidChemistryModel/ODESolidHeterogeneousChemistryModel/`, `volPyrolysis/` is `pyrolysisModels/pyrolysisModel/volPyrolysis/`.

| Part of the books | What the code does | Where |
|---|---|---|
| Gas species | carry sensible enthalpy $h_s$; mass crossing the interface brings it at the donor's temperature | `porousGasificationFoam/EEqn.H:3`; `volPyrolysis/gasSolidHeatExchange/` |
| Gas reactions | add the source $-\sum_i \nu_i \Delta h_{f,i}$, from each species' formation enthalpy | OpenFOAM's `Qdot`, added at `EEqn.H:96` |
| Solid species | carry $c_p T_s$, counted from 0 K, in the solid's storage; converted mass leaves with it | `volPyrolysis/solidEnergy/solidEnergy.C` |
| Warming gas reactants | $Q_{\mathrm{reac},s}$, taken from the solid | `SolidEnergy::solidSources`, `solidEnergy.C:237` |
| Solid reaction, `solidReactionEnergyFromEnthalpy true` | $S_{\mathrm{chem}}$ from the absolute enthalpies of all participants at the step-start $T_s$: the solid's $c_p (T - T_{\mathrm{std}}) + H_f$ and the gas's `Ha` | `ODESolid…/ODESolidHeterogeneousChemistryModel.C:765` (`reactionEnthalpyRelease`, used by `Sh`); `thermophysicalModels/solid/thermo/const/constSolidThermoI.H:101` |
| Solid reaction, `false` | $S_{\mathrm{chem}}$ = −rate × `heatOfReaction`, integrated with the species in the same ODE step | `ODESolidHeterogeneousChemistryModel.C:832` (`Sh`), from the ODE's heat state |

</details>

<details>
<summary>How <code>T_s</code> moves within the chemistry step</summary>

$S_{\mathrm{chem}}$ uses the enthalpies at the step-start $T_s$, but $T_s$ moves between the chemistry sub-steps. In both modes it moves with the same reaction heat as $S_{\mathrm{chem}}$:

- in mode `true`, the heat of all participants, solid and gas (`reactionEnthalpyRelease`, used by `solidTemperatureIncrement`; [#409](https://github.com/trymarz/porousGasificationFoam/issues/409));
- in mode `false`, the ODE's heat state.

</details>

---

## Next: the constant of mode `false`

In mode `false` no formation enthalpy above enters the energy: one number per reaction, `heatOfReaction`, stands for $-S_{\mathrm{chem}}$ per kg of reactant. What it means and what it cannot represent: [heat of reaction](heat-of-reaction.md).

Sources: NIST-JANAF Thermochemical Tables, <https://janaf.nist.gov>; S. R. Turns, *An Introduction to Combustion*, ch. 2 (formation enthalpy, heat of reaction, heating values); T. Poinsot and D. Veynante, *Theoretical and Numerical Combustion*, ch. 1 (energy equations in absolute and in sensible enthalpy).

[← Back to the table of contents](README.md)
