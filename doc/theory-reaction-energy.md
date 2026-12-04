# Reaction energy: absolute and sensible books

This page is the second of three on the energy of solid reactions. [Theory → reaction heat](theory.md#reaction-heat) gives the short form: the heat is booked once, in the solid, as `S_chem`, and its figure closes the balance with a hatched source, chemical enthalpy that the reaction turns into sensible enthalpy where it happens. This page explains that source, for both settings of `solidReactionEnergyFromEnthalpy`. The [next page](heat-of-reaction.md) explains the single constant that mode `false` uses instead.

In short:

- **Two sets of books.** A species can carry its *absolute* enthalpy, chemical bonds included, or only its *sensible* enthalpy. In absolute books the bands balance by themselves; in sensible books a source, $-\sum_i \nu_i \Delta h_{f,i}$, closes the balance. Both give the same heats.
- **One rule.** Each species' chemical energy is released by the reaction that destroys it and taken by the one that makes it, once.
- **PGF** keeps sensible books in both phases. It computes a solid reaction's heat `S_chem` from absolute enthalpies and gives it to the solid.

Two reactions show this, each drawn in both books to scale with NIST-JANAF numbers. Click a figure to open it full size.

## Three enthalpies

A species' *sensible enthalpy* is the heat that warms it from the standard temperature, 298.15 K, to `T` without changing it chemically:

$$
h_{s,i}(T) = \int_{298.15\,\mathrm{K}}^{T} c_{p,i}\,dT'
$$

Its *formation enthalpy* `Δh_f,i` is the heat taken in when one mole of it forms from its elements, all at 298.15 K and 1 bar. Elements in their standard state (graphite, O₂) have `Δh_f = 0` by definition; CO has −110.5 kJ/mol, so forming it from graphite and O₂ releases 110.5 kJ per mol.

The *absolute enthalpy* is the sum of the two, $h_{a,i}(T) = \Delta h_{f,i} + h_{s,i}(T)$: all the energy the species carries. It depends only on the species and its state, never on the reaction that made it, so the first law for any open system needs no reaction term. What flows in equals what flows out:

$$
\sum_{\mathrm{in}} \dot n_i\,h_{a,i}(T_{\mathrm{in}}) + \sum Q_{\mathrm{in}} = \sum_{\mathrm{out}} \dot n_i\,h_{a,i}(T_{\mathrm{out}}) + \sum Q_{\mathrm{out}}
$$

A model can let each species carry its absolute enthalpy, or only its sensible one. These are the two sets of books.

The figures below draw the chemical part of each band from a different zero than the tables do. That is allowed, because the zero of enthalpy is a choice:

??? note "Where the zero lies: elements, or heating values"
    Only differences of enthalpy are measured, so the zero is a choice, a *gauge*. One constant per element can be added to every species' `h_a` without changing any balance, since a reaction keeps every atom it starts with. A constant per species cannot: that would change the reaction heat.

    The thermodynamic tables put the elements at zero, and so does PGF: the gas formation enthalpies come from the JANAF data, so a solid's `Hf` must be counted from the elements at 298.15 K too.

    The figures use another gauge, only to draw: they put the products of complete combustion at zero, CO₂ and O₂ here (and H₂O(l) for fuels with hydrogen). This adds 393.5 kJ to each C atom, so every species' chemical part becomes its *heating value*, the heat its complete combustion releases: 393.5 kJ/mol for C, 283.0 for CO, 0 for O₂ and CO₂. The physics is the same in both gauges; in this one every band is positive and can be drawn.

## Example 1: char burns to CO

C(s) + ½O₂ → CO releases heat and leaves no solid behind. Follow one mole of carbon through the interface of the [theory figure](theory.md#reaction-heat), with the gas at `T_g` = 1000 K and the solid at `T_s` = 1200 K. The numbers in the figures come from a small table:

??? note "The data: NIST-JANAF values for C + ½O₂ → CO"
    Per mol of C, in kJ, from the NIST-JANAF tables (graphite, O₂, CO, CO₂), rounded to 0.1 kJ so the printed sums close. Graphite stands in for char: PGF's char is a solid with a constant `c_p` and a user-given `Hf`, so the code's values differ.

    | | ½ O₂ at `T_g` | ½ O₂ at `T_s` | C(s) at `T_s` | CO at `T_s` |
    |---|---|---|---|---|
    | Sensible enthalpy, `h_s` | 11.4 | 14.9 | 16.2 | 28.4 |
    | Formation enthalpy, `Δh_f` | 0 | 0 | 0 | −110.5 |
    | Heating value | 0 | 0 | 393.5 | 283.0 |

### In absolute enthalpy

In absolute books every band carries its species' whole enthalpy, and the bands balance by themselves.

[![C(s) + ½O₂ → CO in absolute enthalpy, kJ per mol C: every band carries its species' whole enthalpy, chemical part hatched, and the bands in equal the bands out](img/solid-reaction-energy-absolute.svg)](img/solid-reaction-energy-absolute.svg "Open full size")

A band's width is the enthalpy it carries. Green is gas, brown is solid, gold is heat; the hatched part of a band is its chemical part (its heating value), the plain part its sensible part. Node 1 warms the O₂ from `T_g` to `T_s` with heat taken from the solid: 11.4 + 3.5 = 14.9. Node 2 is the reaction at `T_s`. The interface holds nothing, so at each node and overall the bands in equal the bands out:

$$
\underbrace{11.4}_{\text{O}_2} + \underbrace{3.5}_{Q_{\mathrm{reac},s}} + \underbrace{393.5 + 16.2}_{\text{C}} \;=\; 424.6 \;=\; \underbrace{283.0 + 28.4}_{\text{CO}} + \underbrace{113.2}_{S_{\mathrm{chem}}}
$$

Of the 393.5 kJ of chemical energy in the carbon, 283.0 stay in the CO and 110.5 turn into heat.

### In sensible enthalpy

In sensible books each species carries only `h_s`. The chemical energy is then in no band, and the balance closes only with a source:

$$
\sum_{\mathrm{in}} \dot n_i\,h_{s,i}(T_{\mathrm{in}}) + \sum Q_{\mathrm{in}} \;-\; \dot r \sum_i \nu_i\,\Delta h_{f,i} = \sum_{\mathrm{out}} \dot n_i\,h_{s,i}(T_{\mathrm{out}}) + \sum Q_{\mathrm{out}}
$$

`ν_i` is the stoichiometric coefficient, positive for products and negative for reactants, and `ṙ` the reaction rate; the figures use 1 mol of C reacted. For this reaction $-\sum_i \nu_i \Delta h_{f,i} = -(-110.5 - 0 - 0) = 110.5$. This source crosses no boundary: it is chemical enthalpy turned into sensible enthalpy where the reaction happens. It needs no gauge either, because the constant per element cancels in $\sum_i \nu_i$.

[![C(s) + ½O₂ → CO in sensible enthalpy, kJ per mol C: the species carry only their sensible enthalpy, and the source −Σν Δh_f, which is not a flow, closes the balance](img/solid-reaction-energy-sensible.svg)](img/solid-reaction-energy-sensible.svg "Open full size")

The purple band is the source; it enters node 2 from nowhere. The balance:

$$
\underbrace{11.4}_{\text{O}_2} + \underbrace{3.5}_{Q_{\mathrm{reac},s}} + \underbrace{16.2}_{\text{C}} + \underbrace{110.5}_{-\sum\nu\Delta h_f} \;=\; 141.6 \;=\; \underbrace{28.4}_{\text{CO}} + \underbrace{113.2}_{S_{\mathrm{chem}}}
$$

The two figures are drawn to different scales, 0.3 and 1.2 px per kJ, so that the thin bands stay visible, and no band is drawn thinner than 3 px; the numbers, not the widths, compare across them.

### What both books agree on

Every heat and every temperature is the same in both figures: `Q_reac,s` = 3.5 and `S_chem` = 113.2. A heat is a difference of enthalpies, so neither the gauge nor the choice of books changes it. What differs is only what a species band carries: "the bands in equal the bands out" holds for the species and heat bands alone only in absolute books; in sensible books it needs the source. A figure or an equation is exact only if it says which books it keeps.

The reaction heat at `T_s` comes out the same both ways:

- In absolute enthalpy, reactants minus products at `T_s`: $S_{\mathrm{chem}} = -\Delta H_r(T_s) = (393.5 + 16.2 + 14.9) - (283.0 + 28.4) = 113.2$.
- In sensible enthalpy, the source plus the sensible heat the reactants bring, minus what the products take away: $110.5 + (16.2 + 14.9) - 28.4 = 113.2$.

The second line is *Kirchhoff's law*, $\Delta H_r(T_s) = \Delta H_r(298.15\,\mathrm{K}) + \int_{298.15\,\mathrm{K}}^{T_s} \Delta c_p\,dT = -110.5 - 2.7$: the heat at `T_s` is the standard heat plus the difference in sensible enthalpy of products and reactants. What that means for a constant `heatOfReaction` is on the [next page](heat-of-reaction.md#temperature-dependence).

The interface splits the path at `T_s`: first warm the gas, then react. One might ask whether another split would change the heat the solid gets:

??? note "The split at `T_s` does not change the solid's net gain"
    Hess's law makes the total independent of the path. The solid's net gain, `S_chem − Q_reac,s` = 113.2 − 3.5 = 109.7, equals the open-system balance with each stream at its own temperature: what flows in, O₂ at `T_g` and C at `T_s`, minus what flows out, CO at `T_s`: (11.4 + 393.5 + 16.2) − (283.0 + 28.4) = 109.7. Another split temperature would move heat between `Q_reac,s` and `S_chem`, never change their difference.

## Example 2: char gasified by CO₂

Char + CO₂ → 2 CO + ash differs from the first example in two ways. It takes heat in instead of giving it out, so the source becomes a sink. And it leaves a solid product, the ash, which passes through unchanged. Char is taken as 0.9 C + 0.1 ash by mass, with the same `T_g` and `T_s` as before. At 298.15 K the reaction takes in $\Delta H_r = \sum_i \nu_i \Delta h_{f,i} = -221.0 - (-393.5) = +172.5$ kJ per mol of C: it is endothermic, the Boudouard reaction.

??? note "The data: char with 10 % ash"
    Each mol of C (12.011 g) comes with 1.335 g of ash. The ash is inert, with an assumed `c_p` = 1 kJ/(kg·K); its value cancels from every balance. kJ per mol of C, NIST-JANAF data rounded to 0.1 per molecule; the 2 CO column is twice the rounded CO value, so that the printed sums close:

    | | CO₂ at `T_g` | CO₂ at `T_s` | C in char at `T_s` | ash at `T_s` | 2 CO at `T_s` |
    |---|---|---|---|---|---|
    | Sensible enthalpy, `h_s` | 33.4 | 44.5 | 16.2 | 1.2 | 56.8 |
    | Formation enthalpy, `Δh_f` | −393.5 | −393.5 | 0 | any, unchanged | −221.0 |
    | Heating value | 0 | 0 | 393.5 | 0 | 566.0 |

In absolute books the heat band now runs the other way: the solid pays for the reaction.

??? note "In absolute enthalpy: the solid pays for the reaction"
    [![char + CO₂ → 2 CO + ash in absolute enthalpy, kJ per mol C: the solid gives heat to the reaction, the ash passes through, and the bands in equal the bands out](img/solid-reaction-energy-boudouard-absolute.svg)](img/solid-reaction-energy-boudouard-absolute.svg "Open full size")

    Node 1 warms the CO₂ to `T_s` with 11.1 from the solid: 33.4 + 11.1 = 44.5. The reaction at node 2 needs more energy than its reactants bring, so the heat band runs from the solid into the reaction: $-S_{\mathrm{chem}} = \Delta H_r(T_s) = (566.0 + 56.8) - (393.5 + 16.2 + 44.5) = 168.6$. The ash enters with 1.2 and leaves with 1.2. In equals out:

    $$
    \underbrace{33.4}_{\text{CO}_2} + \underbrace{11.1}_{Q_{\mathrm{reac},s}} + \underbrace{393.5 + 16.2}_{\text{C}} + \underbrace{1.2}_{\text{ash}} + \underbrace{168.6}_{-S_{\mathrm{chem}}} \;=\; 624.0 \;=\; \underbrace{566.0 + 56.8}_{2\,\text{CO}} + \underbrace{1.2}_{\text{ash}}
    $$

    The carbon's 393.5 kJ of chemical energy all go into the CO, and 172.5 of sensible enthalpy join them, 168.6 of it the solid's heat and 3.9 the surplus the reactants bring: two CO hold 566.0.

    The figure is drawn at 0.25 px per kJ; bands thinner than 3 px (the ash, `Q_reac,s`) are drawn 3 px wide.

In sensible books the purple band reverses too: the source becomes a sink, sensible enthalpy turned into chemical enthalpy.

??? note "In sensible enthalpy: the source turns into a sink"
    [![char + CO₂ → 2 CO + ash in sensible enthalpy, kJ per mol C: the heat from the solid ends mostly in a sink, the sum of ν Δh_f, which is not a flow](img/solid-reaction-energy-boudouard-sensible.svg)](img/solid-reaction-energy-boudouard-sensible.svg "Open full size")

    The term $-\sum_i \nu_i \Delta h_{f,i}$ is now −172.5. The figure draws it as a purple band that leaves node 2 into nowhere, the mirror of the first example's source. The balance:

    $$
    \underbrace{33.4}_{\text{CO}_2} + \underbrace{11.1}_{Q_{\mathrm{reac},s}} + \underbrace{16.2}_{\text{C}} + \underbrace{1.2}_{\text{ash}} + \underbrace{168.6}_{-S_{\mathrm{chem}}} \;=\; 230.5 \;=\; \underbrace{56.8}_{2\,\text{CO}} + \underbrace{1.2}_{\text{ash}} + \underbrace{172.5}_{\sum\nu\Delta h_f}
    $$

    The figure is drawn at 1.0 px per kJ; the ash band is drawn 3 px wide.

Both books again give the same heat. Kirchhoff's law: $\Delta H_r(T_s) = 172.5 + (56.8 - 16.2 - 44.5) = 172.5 - 3.9 = 168.6$. The solid loses `−S_chem + Q_reac,s` = 168.6 + 11.1 = 179.7 in all, which is again the open-system balance with each stream at its own temperature: (566.0 + 56.8 + 1.2) − (33.4 + 393.5 + 16.2 + 1.2) = 179.7. Per kg of char: 1 kg char + 3.298 kg CO₂ → 4.198 kg CO + 0.1 kg ash, and the sink is 12.9 MJ, which is (1 − 0.1) times the reaction's 14.36 MJ per kg of carbon reacted.

The ash passed through unchanged in both figures. That is not automatic: it holds only if the char's `Hf` is built to say so.

??? note "Ash passes through only if the char's `Hf` says so"
    The ash's formation enthalpy is the same before and after the reaction, so it cancels, but only if the char's `Hf` contains it. Per kg, with an ash fraction `x`:

    $$
    H_{f,\mathrm{char}} = (1-x)\,H_{f,\mathrm{C}} + x\,H_{f,\mathrm{ash}}
    $$

    Break the rule and the ash's formation enthalpy turns into heat. Take an ash like SiO₂, −15.16 MJ/kg, but give the char `Hf` = 0, as if it were pure carbon. In enthalpy mode the reaction then finds 0.1 × 15.16 = 1.52 MJ per kg char that is not there: the sink of 12.9 MJ/kg shrinks by 12%. Any ash `Hf` is fine, as long as the char's `Hf` is built from the same one.

The ash's heat capacity is a separate, smaller matter:

??? note "One `c_p` for the char"
    PGF gives the char one `c_p`, so its sensible enthalpy need not equal $(1-x)\,h_{s,\mathrm{C}} + x\,h_{s,\mathrm{ash}}$. Kirchhoff's correction then gains $x\,h_{s,\mathrm{ash}} - \bigl[h_{s,\mathrm{char}} - (1-x)\,h_{s,\mathrm{C}}\bigr]$. That is a choice of how the heat capacity is modelled, not a gap in the energy balance.

## One rule: each chemical energy is booked once

The reaction that destroys a species releases its chemical energy; the reaction that makes it takes it. In between, the energy travels with the species, booked or not.

In the first example's sensible figure the CO leaves with 28.4; its 283.0 are not drawn, but they are not lost. They travel unbooked with the CO until a gas reaction, CO + ½O₂ → CO₂, releases them as its own source, $-\sum_i \nu_i \Delta h_{f,i} = -(-393.5 + 110.5) = 283.0$. Over both reactions the sources add up to 110.5 + 283.0 = 393.5, the heating value of carbon. The second example shows the same from the other side: the CO's 566.0 are carbon's 393.5 plus the 172.5 the sink took from sensible enthalpy, mostly the solid's heat. When the CO burns later, the gas gets both back.

The rule can be broken in two ways. The first is to count an energy twice: booking carbon's full heating value, 393.5, as the heat of C + ½O₂ → CO, while the gas then also burns the CO for 283.0, releases 676.5 kJ from a fuel that holds 393.5. The second is subtler, and it is the one that concerns `heatOfReaction`:

??? note "Fixed twice: a `heatOfReaction` and an `Hf` for the same solid"
    A `heatOfReaction` is not a second source of energy: it fixes the solid's `Δh_f` as the value that makes it equal $\sum_i \nu_i h_{a,i}$ at `T_s`, that is $\sum_i \nu_i \Delta h_{f,i}$ plus the Kirchhoff shift, with `ν_i` in kg per kg of substrate.

    Energy comes from nothing only when the same solid's `Δh_f` is fixed a second time to another value: by another reaction of that solid with a different heat, or by its `Hf` once `solidReactionEnergyFromEnthalpy` is switched. The heat released from fuel to CO₂ then differs from the fuel's heating value by the mismatch.

How to give `Hf` and `heatOfReaction` so that neither happens: [case guide → consistent `Hf` and `heatOfReaction`](case-guide.md#consistent-hf-and-heatofreaction).

## In PGF's code

The code keeps sensible books in both phases. Each reaction's source enters where the reaction happens: a gas reaction's in the gas energy equation, a solid reaction's in `S_chem`. In enthalpy mode (`true`) the code computes `S_chem` with absolute enthalpies, as in the absolute figures, and hands it to the solid as one heat; the species then move on in sensible books. Both give the same heat, as [both books agree](#what-both-books-agree-on). The gas products enter the gas with `h_s` only, so their chemical energy waits for a gas reaction to release it, as the rule asks. In mode `false` the user's constant takes the place of that computation.

Each part of the books has one place in the code:

??? note "Which code keeps which part of the books"
    Paths are below `porousGasificationMedia/`, except `porousGasificationFoam/EEqn.H` at the repository root; `ODESolid…` is `thermophysicalModels/porousSolidChemistryModel/porousSolidChemistryModel/ODESolidHeterogeneousChemistryModel/`, `volPyrolysis/` is `pyrolysisModels/pyrolysisModel/volPyrolysis/`.

    | Part of the books | What the code does | Where |
    |---|---|---|
    | Gas species | carry sensible enthalpy `h_s`; mass crossing the interface brings it at the donor's temperature | `porousGasificationFoam/EEqn.H:3`; `volPyrolysis/gasSolidHeatExchange/` |
    | Gas reactions | add the source $-\sum_i \nu_i \Delta h_{f,i}$, from each species' formation enthalpy | OpenFOAM's `Qdot`, added at `EEqn.H:77` |
    | Solid species | carry `c_p T_s`, counted from 0 K, in the solid's storage; converted mass leaves with it | `volPyrolysis/solidEnergy/solidEnergy.C` |
    | Warming gas reactants | `Q_reac,s`, taken from the solid | `SolidEnergy::solidSources`, `solidEnergy.C:237` |
    | Solid reaction, `solidReactionEnergyFromEnthalpy true` | `S_chem` from the absolute enthalpies of all participants at the step-start `T_s`: the solid's $c_p (T - T_{\mathrm{std}}) + H_f$ and the gas's `Ha` | `ODESolid…/ODESolidHeterogeneousChemistryModel.C:756` (`Sh`); `thermophysicalModels/solid/thermo/const/constSolidThermoI.H:98` |
    | Solid reaction, `false` | `S_chem` = −rate × `heatOfReaction`, integrated with the species in the same ODE step | `ODESolidHeterogeneousChemistryModel.C:784` (`Sh`), from the ODE's heat state |

The enthalpies `S_chem` is evaluated with are those at the step-start `T_s`. Inside the chemistry step, `T_s` itself moves between sub-steps, and in enthalpy mode that has one known gap:

??? note "Open gap: the in-step `T_s` in enthalpy mode ([#409](https://github.com/trymarz/porousGasificationFoam/issues/409))"
    Inside the chemistry step, enthalpy mode moves `T_s` between sub-steps with the solids' `Hf` only, not the gas species' (`solidTemperatureIncrement`, `ODESolidHeterogeneousChemistryModel.C:1149`). This changes the rates within the step, and through them `S_chem`. The gap is one of enthalpy mode only ([heat of reaction](heat-of-reaction.md#reaction-heat-and-formation-enthalpies) says why).

## Next: the constant of mode `false`

In mode `false` none of the formation enthalpies above enter the energy. One number per reaction, `heatOfReaction`, stands for the whole of $-S_{\mathrm{chem}}$ per kg of reactant. What that number means, why it depends on temperature and on the states of the products, and what one constant cannot represent: [heat of reaction](heat-of-reaction.md).

Sources: NIST-JANAF Thermochemical Tables, <https://janaf.nist.gov>; S. R. Turns, *An Introduction to Combustion*, ch. 2 (formation enthalpy, heat of reaction, heating values); T. Poinsot and D. Veynante, *Theoretical and Numerical Combustion*, ch. 1 (energy equations in absolute and in sensible enthalpy).
