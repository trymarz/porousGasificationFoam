# Reaction energy: a second example, the one rule and the code

The third of four pages on the energy of solid reactions, the second half of [reaction energy](theory-reaction-energy.md). It repeats the books for a gasification reaction, states the rule that keeps chemical energy from being counted twice or not at all, and maps it to the code. Read the [first half](theory-reaction-energy.md) first.

---

## Example 2: char gasified by CO₂

Char + CO₂ → 2 CO + ash differs in two ways: it takes heat in, so the source becomes a sink, and it leaves a solid product, ash, that passes through unchanged. Char is 0.9 C + 0.1 ash by mass, temperatures as before.

At 298.15 K it takes in $-221.0 - (-393.5) = +172.5$ kJ per mol of C: the endothermic Boudouard reaction.

??? note "The data: char with 10 % ash"
    Each mol of C (12.011 g) comes with 1.335 g of ash. The ash is inert, with an assumed `c_p` = 1 kJ/(kg·K); its value cancels from every balance. kJ per mol of C, NIST-JANAF data rounded to 0.1 per molecule; the 2 CO column is twice the rounded CO value, so that the printed sums close:

    | | CO₂ at `T_g` | CO₂ at `T_s` | C in char at `T_s` | ash at `T_s` | 2 CO at `T_s` |
    |---|---|---|---|---|---|
    | Sensible enthalpy, `h_s` | 33.4 | 44.5 | 16.2 | 1.2 | 56.8 |
    | Formation enthalpy, `Δh_f` | −393.5 | −393.5 | 0 | any, unchanged | −221.0 |
    | Heating value | 0 | 0 | 393.5 | 0 | 566.0 |

In absolute books the heat band runs the other way:

??? note "In absolute enthalpy: the solid pays for the reaction"
    [![char + CO₂ → 2 CO + ash in absolute enthalpy, kJ per mol C: the solid gives heat to the reaction, the ash passes through, and the bands in equal the bands out](img/solid-reaction-energy-boudouard-absolute.svg)](img/solid-reaction-energy-boudouard-absolute.svg "Open full size")

    Node 1 warms the CO₂ to `T_s` with 11.1 from the solid: 33.4 + 11.1 = 44.5. The reaction at node 2 needs more energy than its reactants bring, so the heat band runs from the solid into the reaction: $-S_{\mathrm{chem}} = \Delta H_r(T_s) = (566.0 + 56.8) - (393.5 + 16.2 + 44.5) = 168.6$. The ash enters with 1.2 and leaves with 1.2. In equals out:

    $$
    \underbrace{33.4}_{\text{CO}_2} + \underbrace{11.1}_{Q_{\mathrm{reac},s}} + \underbrace{393.5 + 16.2}_{\text{C}} + \underbrace{1.2}_{\text{ash}} + \underbrace{168.6}_{-S_{\mathrm{chem}}} \;=\; 624.0 \;=\; \underbrace{566.0 + 56.8}_{2\,\text{CO}} + \underbrace{1.2}_{\text{ash}}
    $$

    The carbon's 393.5 kJ of chemical energy all go into the CO, and 172.5 of sensible enthalpy join them, 168.6 of it the solid's heat and 3.9 the surplus the reactants bring: two CO hold 566.0.

    The figure is drawn at 0.25 px per kJ; bands thinner than 3 px (the ash, `Q_reac,s`) are drawn 3 px wide.

In sensible books the purple band reverses too, sensible enthalpy turned chemical:

??? note "In sensible enthalpy: the source turns into a sink"
    [![char + CO₂ → 2 CO + ash in sensible enthalpy, kJ per mol C: the heat from the solid ends mostly in a sink, the sum of ν Δh_f, which is not a flow](img/solid-reaction-energy-boudouard-sensible.svg)](img/solid-reaction-energy-boudouard-sensible.svg "Open full size")

    The term $-\sum_i \nu_i \Delta h_{f,i}$ is now −172.5. The figure draws it as a purple band that leaves node 2 into nowhere, the mirror of the first example's source. The balance:

    $$
    \underbrace{33.4}_{\text{CO}_2} + \underbrace{11.1}_{Q_{\mathrm{reac},s}} + \underbrace{16.2}_{\text{C}} + \underbrace{1.2}_{\text{ash}} + \underbrace{168.6}_{-S_{\mathrm{chem}}} \;=\; 230.5 \;=\; \underbrace{56.8}_{2\,\text{CO}} + \underbrace{1.2}_{\text{ash}} + \underbrace{172.5}_{\sum\nu\Delta h_f}
    $$

    Kirchhoff's law gives the absolute books' heat: $\Delta H_r(T_s) = 172.5 + (56.8 - 16.2 - 44.5) = 172.5 - 3.9 = 168.6$. The solid loses `−S_chem + Q_reac,s` = 168.6 + 11.1 = 179.7 in all, again the open-system balance with each stream at its own temperature: (566.0 + 56.8 + 1.2) − (33.4 + 393.5 + 16.2 + 1.2) = 179.7.

    The figure is drawn at 1.0 px per kJ; the ash band is drawn 3 px wide.

Both books give the same heat, 168.6 kJ per mol of C. Per kg of char (1 kg char + 3.298 kg CO₂ → 4.198 kg CO + 0.1 kg ash) the sink is 12.9 MJ, (1 − 0.1) times the 14.36 MJ per kg of carbon.

The ash passing through unchanged is not automatic:

??? note "Ash passes through only if the char's `Hf` says so"
    The ash's formation enthalpy is the same before and after the reaction, so it cancels, but only if the char's `Hf` contains it. Per kg, with an ash fraction `x`:

    $$
    H_{f,\mathrm{char}} = (1-x)\,H_{f,\mathrm{C}} + x\,H_{f,\mathrm{ash}}
    $$

    Break the rule and the ash's formation enthalpy turns into heat. Take an ash like SiO₂, −15.16 MJ/kg, but give the char `Hf` = 0, as if it were pure carbon. In enthalpy mode the reaction then finds 0.1 × 15.16 = 1.52 MJ per kg char that is not there: the sink of 12.9 MJ/kg shrinks by 12%. Any ash `Hf` is fine, as long as the char's `Hf` is built from the same one.

Its heat capacity is a separate, smaller matter:

??? note "One `c_p` for the char"
    PGF gives the char one `c_p`, so its sensible enthalpy need not equal $(1-x)\,h_{s,\mathrm{C}} + x\,h_{s,\mathrm{ash}}$. Kirchhoff's correction then gains $x\,h_{s,\mathrm{ash}} - \bigl[h_{s,\mathrm{char}} - (1-x)\,h_{s,\mathrm{C}}\bigr]$. That is a choice of how the heat capacity is modelled, not a gap in the energy balance.

---

## One rule: each chemical energy is booked once

The reaction that makes a species takes its chemical energy, the one that destroys it releases it; in between, the energy travels with the species.

In example 1 the CO's 283.0 travel unbooked until the gas burns it to CO₂, whose source is $-(-393.5 + 110.5) = 283.0$; with the 110.5 before, that is 393.5, carbon's heating value.

In example 2 the CO's 566.0 hold carbon's 393.5 plus the 172.5 the sink took, and the gas gets both back when it burns.

The rule breaks in two ways. *Counted twice*: booking carbon's full 393.5 as the heat of C + ½O₂ → CO, while the gas also burns the CO for 283.0, releases 676.5 kJ from a fuel holding 393.5. *Fixed twice* is subtler, and concerns `heatOfReaction`:

??? note "Fixed twice: a `heatOfReaction` and an `Hf` for the same solid"
    A `heatOfReaction` is not a second source of energy: it fixes the solid's `Δh_f` as the value that makes it equal $\sum_i \nu_i h_{a,i}$ at `T_s`, that is $\sum_i \nu_i \Delta h_{f,i}$ plus the Kirchhoff shift, with `ν_i` in kg per kg of substrate.

    Energy comes from nothing only when the same solid's `Δh_f` is fixed a second time to another value: by another reaction of that solid with a different heat, or by its `Hf` once `solidReactionEnergyFromEnthalpy` is switched. The heat released from fuel to CO₂ then differs from the fuel's heating value by the mismatch.

How to avoid both: [tips → consistent `Hf` and `heatOfReaction`](case-tips.md#consistent-hf-and-heatofreaction).

---

## In PGF's code

The code keeps sensible books in both phases; each source enters where its reaction happens, a gas reaction's in the gas energy equation, a solid reaction's in `S_chem`.

In mode `true`, `S_chem` is computed with absolute enthalpies, as in the absolute figures, and handed to the solid as one heat ([both books agree](theory-reaction-energy.md#what-both-books-agree-on)); gas products enter the gas with `h_s` only, their chemical energy left for a gas reaction, as the rule asks.

In mode `false` the user's constant replaces that computation. Where each part lives:

??? note "Which code keeps which part of the books"
    Paths are below `porousGasificationMedia/`, except `porousGasificationFoam/EEqn.H` at the repository root; `ODESolid…` is `thermophysicalModels/porousSolidChemistryModel/porousSolidChemistryModel/ODESolidHeterogeneousChemistryModel/`, `volPyrolysis/` is `pyrolysisModels/pyrolysisModel/volPyrolysis/`.

    | Part of the books | What the code does | Where |
    |---|---|---|
    | Gas species | carry sensible enthalpy `h_s`; mass crossing the interface brings it at the donor's temperature | `porousGasificationFoam/EEqn.H:3`; `volPyrolysis/gasSolidHeatExchange/` |
    | Gas reactions | add the source $-\sum_i \nu_i \Delta h_{f,i}$, from each species' formation enthalpy | OpenFOAM's `Qdot`, added at `EEqn.H:77` |
    | Solid species | carry `c_p T_s`, counted from 0 K, in the solid's storage; converted mass leaves with it | `volPyrolysis/solidEnergy/solidEnergy.C` |
    | Warming gas reactants | `Q_reac,s`, taken from the solid | `SolidEnergy::solidSources`, `solidEnergy.C:237` |
    | Solid reaction, `solidReactionEnergyFromEnthalpy true` | `S_chem` from the absolute enthalpies of all participants at the step-start `T_s`: the solid's $c_p (T - T_{\mathrm{std}}) + H_f$ and the gas's `Ha` | `ODESolid…/ODESolidHeterogeneousChemistryModel.C:765` (`reactionEnthalpyRelease`, used by `Sh`); `thermophysicalModels/solid/thermo/const/constSolidThermoI.H:101` |
    | Solid reaction, `false` | `S_chem` = −rate × `heatOfReaction`, integrated with the species in the same ODE step | `ODESolidHeterogeneousChemistryModel.C:832` (`Sh`), from the ODE's heat state |

`S_chem` uses the enthalpies at the step-start `T_s`, but `T_s` moves between the chemistry sub-steps. In both modes it moves with the same reaction heat as `S_chem`: in mode `true` the heat of all participants, solid and gas (`reactionEnthalpyRelease`, used by `solidTemperatureIncrement`; [#409](https://github.com/trymarz/porousGasificationFoam/issues/409)), in mode `false` the ODE's heat state.

---

## Next: the constant of mode `false`

In mode `false` no formation enthalpy above enters the energy: one number per reaction, `heatOfReaction`, stands for $-S_{\mathrm{chem}}$ per kg of reactant. What it means and what it cannot represent: [heat of reaction](heat-of-reaction.md).

Sources: NIST-JANAF Thermochemical Tables, <https://janaf.nist.gov>; S. R. Turns, *An Introduction to Combustion*, ch. 2 (formation enthalpy, heat of reaction, heating values); T. Poinsot and D. Veynante, *Theoretical and Numerical Combustion*, ch. 1 (energy equations in absolute and in sensible enthalpy).

[← Back to the table of contents](README.md)
