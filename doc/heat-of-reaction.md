# Heat of reaction

This is the last of three pages on the energy of solid reactions. [Theory → reaction heat](theory.md#reaction-heat) says where the heat is booked; [reaction energy](theory-reaction-energy.md) shows how its chemical energy is booked, in both modes. This page takes mode `solidReactionEnergyFromEnthalpy false`, where each solid reaction's heat is one constant, `heatOfReaction`, times its rate, and explains what that number means physically: which states it refers to, why it depends on temperature, and what one constant can and cannot represent.

In short:

- **A difference of two states.** The heat is the enthalpy of the products minus that of the reactants, all at the solid temperature `T_s`, per kg of solid reactant, **positive when endothermic**.
- **It depends on temperature.** It changes with `T` by the difference in heat capacity between products and reactants (Kirchhoff). A constant is exact at one temperature only, so it belongs to the temperature where the reaction runs.
- **It depends on the states of the products.** Water as vapour or as liquid changes it by the heat of condensation.
- **For pyrolysis it depends on the scheme.** A lumped pyrolysis step has no fixed products, so its heat is tied to the char yield of the scheme it belongs to.

## What the number means

`heatOfReaction` answers one question: how much heat must the solid supply for 1 kg of reactant to turn into products, when everything starts and ends at `T_s`?

| Property | Meaning | Where in the code |
|---|---|---|
| States | every reactant and product at `T_s` | [theory → reaction heat](theory.md#reaction-heat) |
| Sign | positive = endothermic: the reaction takes `rate × heat` out of the solid | `ODESolidHeterogeneousChemistryModel.C:460-463` |
| Basis | J per kg of rate: per kg of solid reactant consumed; with no solid reactant, per kg of gas reactants | `solidReactionStoichiometry.H:34-42` |
| Water | the gas H₂O is vapour, so the heat is on a lower-heating-value (LHV) basis | `H2O` in `$FOAM_ETC/thermoData/thermoData` |

Because the start and end states are fixed, the heat is a state function: by Hess's law it does not depend on the path or on intermediate steps. Two reactions in series have the sum of their heats, provided both are written at the same `T_s` and on consistent bases.

The states start at `T_s` for the gas reactants too, though they arrive from the gas at `T_g`. Why their warming must stay out of the constant:

??? note "Gas reactants: their warming is not part of the heat"
    Gas reactants arrive at `T_g`, not at `T_s`. PGF brings them to `T_s` with a separate term, `Q_reac,s` (`gasSolidHeatExchange.C:333-345`), before the reaction books its heat ([theory → reaction heat](theory.md#reaction-heat), step 1 of the figure). A heat that already included that warming would count it twice. The total from gas at `T_g` to products at `T_s` is the same either way (Hess's law); the code only splits it so that each part has one sender and one receiver.

## Reaction heat and formation enthalpies

The heat of a reaction is the difference of the formation enthalpies, carried to the reaction's temperature:

$$
\Delta H_r(T) = \sum_{\text{products}} \nu_i\,h_i(T) - \sum_{\text{reactants}} \nu_i\,h_i(T),
\qquad h_i(T) = \Delta h_{f,i} + \int_{T_\text{ref}}^{T} c_{p,i}\,\mathrm{d}T
$$

with ν in kg per kg of the solid reactant. The two modes of PGF use the two sides of this equation:

- **`true`**: the code takes the right-hand side. Each species brings its formation enthalpy (`Hf` for solids) and its `c_p`, and the reaction heat follows, at whatever `T_s` the reaction runs.
- **`false`**: the user gives the left-hand side directly, as one number. The solids' `Hf` then do not enter the energy at all (`solidTemperatureIncrement`, `ODESolidHeterogeneousChemistryModel.C:1169-1183`; the same split at `:515-530`).

So in mode `false` the solids' `Hf` are not used, but they are not free either: `heatOfReaction` and `Hf` describe the same chemical energy, and a mismatch shows as soon as the case is switched to `true` ([reaction energy → fixed twice](theory-reaction-energy.md#one-rule-each-chemical-energy-is-booked-once)).

## Temperature dependence

Differentiate the equation above:

$$
\frac{\mathrm{d}\,\Delta H_r}{\mathrm{d}T} = \sum_{\text{products}} \nu_i\,c_{p,i} - \sum_{\text{reactants}} \nu_i\,c_{p,i} = \Delta c_p
$$

This is Kirchhoff's law. If the products hold more heat per kelvin than the reactants, the reaction becomes more endothermic as `T` rises. The reason is a closed cycle: heating the reactants and then reacting gives the same end state as reacting and then heating the products.

The [reaction-energy page](theory-reaction-energy.md#what-both-books-agree-on) shows the integrated form for one reaction at 1200 K. How large the shift is depends on `Δc_p` relative to the heat itself. For the four char and gas reactions:

| Reaction | ΔH 298 K [kJ/mol] | ΔH 1000 K [kJ/mol] | Change 298 → 1000 K |
|---|---|---|---|
| C + ½O₂ → CO | −110.5 | −112.0 | −1.3 % |
| C + O₂ → CO₂ | −393.5 | −394.6 | −0.3 % |
| C + CO₂ → 2CO | +172.4 | +170.6 | −1.1 % |
| C + H₂O(g) → CO + H₂ | +131.3 | +135.9 | +3.4 % |

The values are computed from the same tables as PGF's gas thermo:

??? note "How the table was computed"
    From the NASA-polynomial fits in OpenFOAM's `etc/thermoData/thermoData` (v2406): `C<GR>`, `O2`, `CO`, `CO2`, `H2`, `H2O`, the same data PGF's gas thermo uses. Each ΔH is Σν h(T) of the products minus that of the reactants, all at the same T.

For these char and gas reactions the heat is large and `Δc_p` small, so the shift is a few percent. For a pyrolysis step it is the other way round: the heat is small, a few hundred kJ/kg, while `Δc_p` is of the order of 1 kJ/kg/K. The `macroTGA` wood → gas step, with the cases' own `c_p`, has `Δc_p ≈ −0.7 kJ/kg/K`; between 298 K and 700 K that shifts the heat by about −0.3 MJ/kg, more than the heat itself, sign included. This is why PGF does not correct the constant with temperature, and asks for it at reaction temperature instead ([theory → reaction heat](theory.md#reaction-heat)).

### Which temperature a constant belongs to

A constant is exact at one temperature only. A reaction, though, does not run at every temperature: its Arrhenius rate is negligible below some temperature and its reactant is used up above another. It runs within a window around its peak-rate temperature, `T_peak`, a few tens of kelvin wide for a single pyrolysis step.

Within that window the error of a constant is linear in `T − T_0`, where `T_0` is the temperature it was taken at. Weighted by the rate, it averages to `Δc_p (T̄ − T_0)`, with `T̄` the rate-weighted mean temperature of the reaction. So a constant taken near `T̄` is nearly exact for the reaction as a whole, even if it is off at the window's edges.

What sets `T_peak` is the kinetics *and* the heating rate. A faster-heated solid reaches the temperatures where the reaction runs before much has reacted, so the window moves up; for a single first-order step, by tens of kelvin per tenfold increase in heating rate. A constant taken from an experiment at one heating rate and used in a case heated much faster or slower is therefore taken at the wrong temperature.

## The states of the products

The heat is defined between states, and a different state is a different heat. The one that matters most in practice is water:

- PGF's gas carries water as **vapour**. A heat consistent with it treats any water formed as vapour, which is the basis of the **lower heating value** (LHV).
- A heat derived from **higher heating values** (HHV) assumes the water ends as liquid, and so includes its heat of condensation: 2.44 MJ per kg of water at 25 °C.
- For C + H₂O → CO + H₂, writing the water as liquid instead of vapour changes the heat by 44 kJ/mol, a third of it.

Formation enthalpies derived from HHV with liquid water are not wrong, as long as the water is counted as liquid on both sides ([case guide](case-guide.md#consistent-hf-and-heatofreaction)). What breaks the balance is mixing the two bases.

The same holds for the solid states. A char is not graphite: it carries hydrogen, oxygen and ash. A heat computed for pure carbon applies per kg of carbon, not per kg of char; ash that passes through a reaction unchanged must appear on both sides ([reaction energy](theory-reaction-energy.md), example 2).

## Heterogeneous reactions and pyrolysis

The two kinds of solid reaction differ in what their heat is.

- **Heterogeneous reactions** of char with O₂, CO₂ or H₂O have defined reactants and products. Their heat follows from tabulated enthalpies, and only the composition of the char and the reaction temperature need care.
- **Pyrolysis steps** are lumps. "Wood → gas" or "wood → char" stands for many reactions, whose products and their amounts change with temperature and heating rate. The heat of such a step is not a property of wood; it belongs to one scheme.

The main reason is char. Forming char from volatiles is exothermic, and releasing volatiles is endothermic. A step that makes more char is therefore less endothermic, or even exothermic. A pyrolysis heat fitted together with one scheme's char yield is consistent with that scheme; moved to a scheme that makes a different amount of char, it can have the wrong size and the wrong sign.

The heat of pyrolysis also cannot be found as the difference of heating values. Wood, char and volatiles each have heating values of several tens of MJ/kg known to a few percent, while their difference is a few hundred kJ/kg. Heating values fix the formation enthalpies, not the small heat between them.

## The limits of one constant

One constant per reaction is a model with these physical limits:

- **Temperature.** The Kirchhoff shift is ignored. Small for char and gas reactions; for pyrolysis it is small only if the constant is taken near the reaction's mean temperature at the case's heating rate.
- **Composition.** A lumped step's products are fixed, though in reality they shift with temperature and heating rate, and the heat with them.
- **Heat capacity.** The solid `c_p` are constants. This does not change the heat itself, but it changes `T_s`, and so where a reaction runs and which temperature its constant belongs to. A Kirchhoff shift computed from these `c_p` is only as good as they are.

This closes the three pages. Choosing a value for a given case is the subject of a how-to guide, still to come ([#411](https://github.com/trymarz/porousGasificationFoam/issues/411)); until then, [case guide → heat of reaction at reaction temperature](case-guide.md#heat-of-reaction-at-reaction-temperature).
