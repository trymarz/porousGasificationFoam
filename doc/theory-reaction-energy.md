# Reaction energy: absolute and sensible books

A solid reaction turns chemical energy into heat, or heat into chemical energy. This page explains how to keep account of that energy so that none is lost or counted twice. It is the second of four pages on the energy of solid reactions, after [theory → reaction heat](theory-exchange-energy.md#reaction-heat).

There, the energy balance of a reaction closes only with a hatched source: chemical enthalpy turned sensible. Here is where that source comes from. In short:

- **Two ways to keep the books.** In *absolute* books a species carries all its enthalpy, chemical bonds included. In *sensible* books it carries only the part that depends on temperature. Absolute books balance by themselves; sensible books need a source, $-\sum_i \nu_i \Delta h_{f,i}$. Both give the same heats.
- **One rule.** The reaction that makes a species takes up its chemical energy, and the one that destroys it releases it, once.
- **What PGF does.** It keeps sensible books. With `solidReactionEnergyFromEnthalpy true` it computes the heat of a solid reaction, $S_{\mathrm{chem}}$, from absolute enthalpies; with `false` you give that heat as a [constant](heat-of-reaction.md).

Two reactions show this, drawn in both books to scale with NIST-JANAF numbers; click a figure to enlarge it. The first is on this page, the second on the [next one](theory-reaction-energy-rule.md).

## Three enthalpies

Three enthalpies appear below; the third is the sum of the first two.

A species' *sensible enthalpy* is the heat that warms it from 298.15 K to $T$:

$$
h_{s,i}(T) = \int_{298.15\,\mathrm{K}}^{T} c_{p,i}\,dT'
$$

Its *formation enthalpy* $\Delta h_{f,i}$ is the heat taken in when one mole forms from its elements at 298.15 K and 1 bar: zero for graphite and O₂, −110.5 kJ/mol for CO.

The *absolute enthalpy*, $h_{a,i}(T) = \Delta h_{f,i} + h_{s,i}(T)$, is all the energy the species carries. It depends only on the species and its state, so the first law needs no reaction term:

$$
\sum_{\mathrm{in}} \dot n_i\,h_{a,i}(T_{\mathrm{in}}) + \sum Q_{\mathrm{in}} = \sum_{\mathrm{out}} \dot n_i\,h_{a,i}(T_{\mathrm{out}}) + \sum Q_{\mathrm{out}}
$$

Letting each species carry $h_a$, or only $h_s$, gives the two sets of books. The figures below count the chemical part from another zero than the tables do, which is allowed:

<details>
<summary>Where the zero lies: elements, or heating values</summary>

Only differences of enthalpy are measured, so the zero is a choice, a *gauge*. One constant per element can be added to every species' $h_a$ without changing any balance, since a reaction keeps every atom it starts with. A constant per species cannot: that would change the reaction heat.

The thermodynamic tables put the elements at zero, and so does PGF: the gas formation enthalpies come from the JANAF data, so a solid's `Hf` must be counted from the elements at 298.15 K too.

The figures use another gauge, only to draw: they put the products of complete combustion at zero, CO₂ and O₂ here (and H₂O(l) for fuels with hydrogen). This adds 393.5 kJ to each C atom, so every species' chemical part becomes its *heating value*, the heat its complete combustion releases: 393.5 kJ/mol for C, 283.0 for CO, 0 for O₂ and CO₂. The physics is the same in both gauges; in this one every band is positive and can be drawn.

</details>

---

## Example 1: char burns to CO

C(s) + ½O₂ → CO releases heat and leaves no solid. Follow one mole of carbon through the interface of the [theory figure](theory-exchange-energy.md#reaction-heat), gas at $T_g$ = 1000 K, solid at $T_s$ = 1200 K.

The numbers behind the figures:

<details>
<summary>The data: NIST-JANAF values for C + ½O₂ → CO</summary>

Per mol of C, in kJ, from the NIST-JANAF tables (graphite, O₂, CO, CO₂), rounded to 0.1 kJ so the printed sums close. Graphite stands in for char: PGF's char is a solid with a constant $c_p$ and a user-given `Hf`, so the code's values differ.

The two figures are drawn to different scales, 0.3 and 1.2 px per kJ, so that the thin bands stay visible, and no band is drawn thinner than 3 px; the numbers, not the widths, compare across them.

| | ½ O₂ at $T_g$ | ½ O₂ at $T_s$ | C(s) at $T_s$ | CO at $T_s$ |
|---|---|---|---|---|
| Sensible enthalpy, $h_s$ | 11.4 | 14.9 | 16.2 | 28.4 |
| Formation enthalpy, $\Delta h_f$ | 0 | 0 | 0 | −110.5 |
| Heating value | 0 | 0 | 393.5 | 283.0 |

</details>

### In absolute enthalpy

In absolute books every band carries its species' whole enthalpy and the bands balance by themselves.

[![C(s) + ½O₂ → CO in absolute enthalpy, kJ per mol C: every band carries its species' whole enthalpy, chemical part hatched, and the bands in equal the bands out](img/solid-reaction-energy-absolute.svg)](img/solid-reaction-energy-absolute.svg "Open full size")

How to read the figure:

- Green bands are gas, brown solid and gold heat. The hatched part of a band is its chemical part, the heating value.
- At node 1, heat from the solid warms the O₂ to $T_s$. Node 2 is the reaction.

The interface holds nothing, so what goes in comes out:

$$
\underbrace{11.4}_{\text{O}_2} + \underbrace{3.5}_{Q_{\mathrm{reac},s}} + \underbrace{393.5 + 16.2}_{\text{C}} \;=\; 424.6 \;=\; \underbrace{283.0 + 28.4}_{\text{CO}} + \underbrace{113.2}_{S_{\mathrm{chem}}}
$$

Of the 393.5 kJ of chemical energy in the carbon, 283.0 stay in the CO and 110.5 turn into heat.

### In sensible enthalpy

In sensible books no band carries the chemical energy, and the balance closes only with a source:

$$
\sum_{\mathrm{in}} \dot n_i\,h_{s,i}(T_{\mathrm{in}}) + \sum Q_{\mathrm{in}} \;-\; \dot r \sum_i \nu_i\,\Delta h_{f,i} = \sum_{\mathrm{out}} \dot n_i\,h_{s,i}(T_{\mathrm{out}}) + \sum Q_{\mathrm{out}}
$$

Here $\nu_i$ is the coefficient of species $i$, positive for products and negative for reactants, and $\dot r$ the rate.

For this reaction the source is $-(-110.5) = 110.5$: chemical enthalpy turned sensible where the reaction happens. It crosses no boundary. Nor does it depend on where the zero of enthalpy lies, since a constant per element cancels in the sum over $\nu_i$.

[![C(s) + ½O₂ → CO in sensible enthalpy, kJ per mol C: the species carry only their sensible enthalpy, and the source −Σν Δh_f, which is not a flow, closes the balance](img/solid-reaction-energy-sensible.svg)](img/solid-reaction-energy-sensible.svg "Open full size")

The purple band is the source, entering node 2 from nowhere:

$$
\underbrace{11.4}_{\text{O}_2} + \underbrace{3.5}_{Q_{\mathrm{reac},s}} + \underbrace{16.2}_{\text{C}} + \underbrace{110.5}_{-\sum\nu\Delta h_f} \;=\; 141.6 \;=\; \underbrace{28.4}_{\text{CO}} + \underbrace{113.2}_{S_{\mathrm{chem}}}
$$

### What both books agree on

Both figures have the same heats, $Q_{\mathrm{reac},s}$ = 3.5 and $S_{\mathrm{chem}}$ = 113.2. A heat is a difference of enthalpies, so the choice of books cannot change it. Only what a band carries differs; that is why a figure or an equation must say which books it keeps.

The reaction heat at $T_s$, worked out both ways:

**In absolute enthalpy** it is the reactants minus the products, all at $T_s$:

$$
S_{\mathrm{chem}} = -\Delta H_r(T_s) = (393.5 + 16.2 + 14.9) - (283.0 + 28.4) = 113.2
$$

**In sensible enthalpy** it is the source, plus the sensible heat the reactants bring, minus what the products take away:

$$
S_{\mathrm{chem}} = 110.5 + (16.2 + 14.9) - 28.4 = 113.2
$$

The second line is *Kirchhoff's law*, which carries a heat of reaction from 298.15 K to another temperature:

$$
\Delta H_r(T_s) = \Delta H_r(298.15\,\mathrm{K}) + \int_{298.15\,\mathrm{K}}^{T_s} \Delta c_p\,dT = -110.5 - 2.7 = -113.2
$$

What it means for a constant `heatOfReaction`: [heat of reaction → temperature dependence](heat-of-reaction.md#temperature-dependence).

The interface warms the gas first, then reacts. Would another split change what the solid gets?

<details>
<summary>The split at <code>T_s</code> does not change the solid's net gain</summary>

Hess's law makes the total independent of the path. The solid's net gain, $S_{\mathrm{chem}} - Q_{\mathrm{reac},s}$ = 113.2 − 3.5 = 109.7, equals the open-system balance with each stream at its own temperature: what flows in, O₂ at $T_g$ and C at $T_s$, minus what flows out, CO at $T_s$: (11.4 + 393.5 + 16.2) − (283.0 + 28.4) = 109.7. Another split temperature would move heat between $Q_{\mathrm{reac},s}$ and $S_{\mathrm{chem}}$, never change their difference.

</details>

## Where it goes on

The [next page](theory-reaction-energy-rule.md) works through a second reaction, one that takes heat in. It then states the rule that each chemical energy is booked once, and shows where the code keeps each part of the books.

[← Back to the table of contents](README.md)
