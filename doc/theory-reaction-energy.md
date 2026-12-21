# Reaction energy: absolute and sensible books

The second of four pages on the energy of solid reactions. [Theory → reaction heat](theory-exchange-energy.md#reaction-heat) closes a solid reaction's balance with a hatched source, chemical enthalpy turned sensible where the reaction happens. This page explains that source, in both settings of `solidReactionEnergyFromEnthalpy`; the [last page](heat-of-reaction.md) explains the constant that mode `false` uses instead.

In short:

- **Two sets of books.** A species carries its *absolute* enthalpy, chemical bonds included, or only its *sensible* one. Absolute books balance by themselves; sensible books need a source, $-\sum_i \nu_i \Delta h_{f,i}$. Both give the same heats.
- **One rule.** A species' chemical energy is taken by the reaction that makes it and released by the one that destroys it, once.
- **PGF** keeps sensible books, but computes a solid reaction's heat `S_chem` from absolute enthalpies.

Two reactions show this, drawn in both books to scale with NIST-JANAF numbers; click a figure to enlarge it. The first is on this page, the second on the [next one](theory-reaction-energy-rule.md).

## Three enthalpies

A species' *sensible enthalpy* is the heat that warms it from 298.15 K to `T`:

$$
h_{s,i}(T) = \int_{298.15\,\mathrm{K}}^{T} c_{p,i}\,dT'
$$

Its *formation enthalpy* `Δh_f,i` is the heat taken in when one mole forms from its elements at 298.15 K and 1 bar: zero for graphite and O₂, −110.5 kJ/mol for CO.

The *absolute enthalpy*, $h_{a,i}(T) = \Delta h_{f,i} + h_{s,i}(T)$, is all the energy the species carries. It depends only on the species and its state, so the first law needs no reaction term:

$$
\sum_{\mathrm{in}} \dot n_i\,h_{a,i}(T_{\mathrm{in}}) + \sum Q_{\mathrm{in}} = \sum_{\mathrm{out}} \dot n_i\,h_{a,i}(T_{\mathrm{out}}) + \sum Q_{\mathrm{out}}
$$

Letting each species carry `h_a`, or only `h_s`, gives the two sets of books. The figures below count the chemical part from another zero than the tables do, which is allowed:

??? note "Where the zero lies: elements, or heating values"
    Only differences of enthalpy are measured, so the zero is a choice, a *gauge*. One constant per element can be added to every species' `h_a` without changing any balance, since a reaction keeps every atom it starts with. A constant per species cannot: that would change the reaction heat.

    The thermodynamic tables put the elements at zero, and so does PGF: the gas formation enthalpies come from the JANAF data, so a solid's `Hf` must be counted from the elements at 298.15 K too.

    The figures use another gauge, only to draw: they put the products of complete combustion at zero, CO₂ and O₂ here (and H₂O(l) for fuels with hydrogen). This adds 393.5 kJ to each C atom, so every species' chemical part becomes its *heating value*, the heat its complete combustion releases: 393.5 kJ/mol for C, 283.0 for CO, 0 for O₂ and CO₂. The physics is the same in both gauges; in this one every band is positive and can be drawn.

---

## Example 1: char burns to CO

C(s) + ½O₂ → CO releases heat and leaves no solid. Follow one mole of carbon through the interface of the [theory figure](theory-exchange-energy.md#reaction-heat), gas at `T_g` = 1000 K, solid at `T_s` = 1200 K. The numbers behind the figures:

??? note "The data: NIST-JANAF values for C + ½O₂ → CO"
    Per mol of C, in kJ, from the NIST-JANAF tables (graphite, O₂, CO, CO₂), rounded to 0.1 kJ so the printed sums close. Graphite stands in for char: PGF's char is a solid with a constant `c_p` and a user-given `Hf`, so the code's values differ.

    The two figures are drawn to different scales, 0.3 and 1.2 px per kJ, so that the thin bands stay visible, and no band is drawn thinner than 3 px; the numbers, not the widths, compare across them.

    | | ½ O₂ at `T_g` | ½ O₂ at `T_s` | C(s) at `T_s` | CO at `T_s` |
    |---|---|---|---|---|
    | Sensible enthalpy, `h_s` | 11.4 | 14.9 | 16.2 | 28.4 |
    | Formation enthalpy, `Δh_f` | 0 | 0 | 0 | −110.5 |
    | Heating value | 0 | 0 | 393.5 | 283.0 |

### In absolute enthalpy

In absolute books every band carries its species' whole enthalpy and the bands balance by themselves.

[![C(s) + ½O₂ → CO in absolute enthalpy, kJ per mol C: every band carries its species' whole enthalpy, chemical part hatched, and the bands in equal the bands out](img/solid-reaction-energy-absolute.svg)](img/solid-reaction-energy-absolute.svg "Open full size")

Green is gas, brown solid, gold heat; a band's hatched part is its chemical part (heating value). Node 1 warms the O₂ to `T_s` with heat from the solid, node 2 is the reaction. The interface holds nothing, so in equals out:

$$
\underbrace{11.4}_{\text{O}_2} + \underbrace{3.5}_{Q_{\mathrm{reac},s}} + \underbrace{393.5 + 16.2}_{\text{C}} \;=\; 424.6 \;=\; \underbrace{283.0 + 28.4}_{\text{CO}} + \underbrace{113.2}_{S_{\mathrm{chem}}}
$$

Of the 393.5 kJ of chemical energy in the carbon, 283.0 stay in the CO and 110.5 turn into heat.

### In sensible enthalpy

In sensible books the chemical energy is in no band, and the balance closes only with a source:

$$
\sum_{\mathrm{in}} \dot n_i\,h_{s,i}(T_{\mathrm{in}}) + \sum Q_{\mathrm{in}} \;-\; \dot r \sum_i \nu_i\,\Delta h_{f,i} = \sum_{\mathrm{out}} \dot n_i\,h_{s,i}(T_{\mathrm{out}}) + \sum Q_{\mathrm{out}}
$$

with `ν_i` positive for products, negative for reactants, and `ṙ` the rate. Here the source is $-(-110.5) = 110.5$: chemical enthalpy turned sensible where the reaction happens, crossing no boundary. It needs no gauge, since the constant per element cancels in $\sum_i \nu_i$.

[![C(s) + ½O₂ → CO in sensible enthalpy, kJ per mol C: the species carry only their sensible enthalpy, and the source −Σν Δh_f, which is not a flow, closes the balance](img/solid-reaction-energy-sensible.svg)](img/solid-reaction-energy-sensible.svg "Open full size")

The purple band is the source, entering node 2 from nowhere:

$$
\underbrace{11.4}_{\text{O}_2} + \underbrace{3.5}_{Q_{\mathrm{reac},s}} + \underbrace{16.2}_{\text{C}} + \underbrace{110.5}_{-\sum\nu\Delta h_f} \;=\; 141.6 \;=\; \underbrace{28.4}_{\text{CO}} + \underbrace{113.2}_{S_{\mathrm{chem}}}
$$

### What both books agree on

Both figures have the same heats, `Q_reac,s` = 3.5 and `S_chem` = 113.2: a heat is a difference of enthalpies, so neither gauge nor books change it. Only what a band carries differs, so a figure or equation is exact only if it says which books it keeps. The heat at `T_s` both ways:

- In absolute enthalpy, reactants minus products at `T_s`: $S_{\mathrm{chem}} = -\Delta H_r(T_s) = (393.5 + 16.2 + 14.9) - (283.0 + 28.4) = 113.2$.
- In sensible enthalpy, the source plus the sensible heat the reactants bring, minus what the products take away: $110.5 + (16.2 + 14.9) - 28.4 = 113.2$.

The second line is *Kirchhoff's law*, $\Delta H_r(T_s) = \Delta H_r(298.15\,\mathrm{K}) + \int_{298.15\,\mathrm{K}}^{T_s} \Delta c_p\,dT = -110.5 - 2.7$; what it means for a constant `heatOfReaction`: [next page](heat-of-reaction.md#temperature-dependence).

The interface warms the gas first, then reacts. Would another split change what the solid gets?

??? note "The split at `T_s` does not change the solid's net gain"
    Hess's law makes the total independent of the path. The solid's net gain, `S_chem − Q_reac,s` = 113.2 − 3.5 = 109.7, equals the open-system balance with each stream at its own temperature: what flows in, O₂ at `T_g` and C at `T_s`, minus what flows out, CO at `T_s`: (11.4 + 393.5 + 16.2) − (283.0 + 28.4) = 109.7. Another split temperature would move heat between `Q_reac,s` and `S_chem`, never change their difference.


## Where it goes on

A second reaction, the rule that each chemical energy is booked once, and where the code keeps each part of the books: [reaction energy: a second example, the one rule and the code](theory-reaction-energy-rule.md).

[← Back to the table of contents](README.md)
