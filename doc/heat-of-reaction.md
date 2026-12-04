# Heat of reaction

The last of three pages on the energy of solid reactions. [Theory → reaction heat](theory.md#reaction-heat) says where the heat is booked; [reaction energy](theory-reaction-energy.md) shows how its chemical energy is booked, in both modes. This page takes mode `solidReactionEnergyFromEnthalpy false`, where each solid reaction's heat is one constant, `heatOfReaction`, times its rate, and explains what that number means.

In short:

- **A difference of two states.** Products minus reactants, all at the solid temperature `T_s`, per kg of solid reactant, **positive when endothermic**.
- **It depends on temperature** (Kirchhoff), so a constant belongs to the temperature where the reaction runs.
- **It depends on the states of the products**: water as vapour or liquid differs by the heat of condensation.
- **For pyrolysis it depends on the scheme**: a lumped step's heat is tied to the scheme's char yield.

## What the number means

`heatOfReaction` is the heat the solid must supply for 1 kg of reactant to turn into products, everything starting and ending at `T_s`.

| Property | Meaning | Where in the code |
|---|---|---|
| States | every reactant and product at `T_s` | [theory → reaction heat](theory.md#reaction-heat) |
| Sign | positive = endothermic: the reaction takes `rate × heat` out of the solid | `ODESolidHeterogeneousChemistryModel.C:484-487` |
| Basis | J per kg of rate: per kg of solid reactant consumed; with no solid reactant, per kg of gas reactants | `solidReactionStoichiometry.H:34-42` |
| Water | the gas H₂O is vapour, so the heat is on a lower-heating-value (LHV) basis | `H2O` in `$FOAM_ETC/thermoData/thermoData` |

With fixed start and end states the heat is a state function (Hess's law): two reactions in series have the sum of their heats, if both are written at the same `T_s` and on consistent bases.

The gas reactants, too, start at `T_s`, though they arrive at `T_g`. Why their warming stays out of the constant:

??? note "Gas reactants: their warming is not part of the heat"
    Gas reactants arrive at `T_g`, not at `T_s`. PGF brings them to `T_s` with a separate term, `Q_reac,s` (`gasSolidHeatExchange.C:333-345`), before the reaction books its heat ([theory → reaction heat](theory.md#reaction-heat), step 1 of the figure). A heat that already included that warming would count it twice. The total from gas at `T_g` to products at `T_s` is the same either way (Hess's law); the code only splits it so that each part has one sender and one receiver.

## Reaction heat and formation enthalpies

The heat of a reaction is the difference of the formation enthalpies, carried to the reaction's temperature, with ν in kg per kg of the solid reactant:

$$
\Delta H_r(T) = \sum_{\text{products}} \nu_i\,h_i(T) - \sum_{\text{reactants}} \nu_i\,h_i(T),
\qquad h_i(T) = \Delta h_{f,i} + \int_{T_\text{ref}}^{T} c_{p,i}\,\mathrm{d}T
$$

- **`true`**: the code computes the right-hand side from each species' formation enthalpy (`Hf` for solids) and `c_p`, at whatever `T_s` the reaction runs.
- **`false`** (the default): the user gives the left-hand side as one number. The solids' `Hf` then do not enter the energy at all, so they can be left out; for a real feedstock it is usually not known (`solidTemperatureIncrement`, `ODESolidHeterogeneousChemistryModel.C:1223-1241`; the same split at `:539-556`).

Unused is not free: `heatOfReaction` and `Hf` describe the same chemical energy, and a mismatch shows once the case is switched to `true`. Give a solid `Hf` only when it is known and consistent with `heatOfReaction`; mode `true` stops with an error naming any solid that has none ([reaction energy → fixed twice](theory-reaction-energy.md#one-rule-each-chemical-energy-is-booked-once)).

## Temperature dependence

Differentiating the equation above gives Kirchhoff's law:

$$
\frac{\mathrm{d}\,\Delta H_r}{\mathrm{d}T} = \sum_{\text{products}} \nu_i\,c_{p,i} - \sum_{\text{reactants}} \nu_i\,c_{p,i} = \Delta c_p
$$

If the products hold more heat per kelvin than the reactants, the reaction grows more endothermic as `T` rises. The [reaction-energy page](theory-reaction-energy.md#what-both-books-agree-on) shows the integrated form at 1200 K. For the char and gas reactions:

| Reaction | ΔH 298 K [kJ/mol] | ΔH 1000 K [kJ/mol] | Change 298 → 1000 K |
|---|---|---|---|
| C + ½O₂ → CO | −110.5 | −112.0 | −1.3 % |
| C + O₂ → CO₂ | −393.5 | −394.6 | −0.3 % |
| C + CO₂ → 2CO | +172.4 | +170.6 | −1.1 % |
| C + H₂O(g) → CO + H₂ | +131.3 | +135.9 | +3.4 % |

The values come from the same tables as PGF's gas thermo:

??? note "How the table was computed"
    From the NASA-polynomial fits in OpenFOAM's `etc/thermoData/thermoData` (v2406): `C<GR>`, `O2`, `CO`, `CO2`, `H2`, `H2O`, the same data PGF's gas thermo uses. Each ΔH is Σν h(T) of the products minus that of the reactants, all at the same T.

Here the heat is large and `Δc_p` small, so the shift is a few percent. Pyrolysis is the other way round. The `macroTGA` wood → gas step, with the cases' own `c_p`, has `Δc_p ≈ −0.7 kJ/kg/K`: between 298 K and 700 K the heat shifts by about −0.3 MJ/kg, more than the heat itself. Hence PGF asks for the constant at reaction temperature ([theory → reaction heat](theory.md#reaction-heat)).

### Which temperature a constant belongs to

A reaction runs only within a window around its peak-rate temperature `T_peak`, a few tens of kelvin wide for one pyrolysis step: below it the rate is negligible, above it the reactant is gone. Within the window the error of a constant taken at `T_0` is linear in `T − T_0`, and weighted by the rate it averages to `Δc_p (T̄ − T_0)`, with `T̄` the rate-weighted mean temperature. A constant taken near `T̄` is nearly exact for the reaction as a whole.

`T_peak` is set by the kinetics *and* the heating rate. Faster heating moves the window up, for a single first-order step by tens of kelvin per tenfold rate. A constant from an experiment at one heating rate, used in a case heated much faster or slower, belongs to the wrong temperature.

## The states of the products

A different state is a different heat. In practice it is mostly water:

- PGF's gas carries water as **vapour**, the basis of the **lower heating value** (LHV).
- A heat from **higher heating values** (HHV) ends with liquid water and includes its condensation, 2.44 MJ per kg of water at 25 °C. For C + H₂O → CO + H₂ that is 44 kJ/mol, a third of the heat.

HHV-based formation enthalpies are fine if the water is liquid on both sides ([case guide](case-guide.md#consistent-hf-and-heatofreaction)); mixing the two bases is what breaks the balance. Solids likewise: char is not graphite, so a heat for pure carbon is per kg of carbon, not of char, and ash must pass through unchanged ([reaction energy](theory-reaction-energy.md), example 2).

## Heterogeneous reactions and pyrolysis

- **Heterogeneous reactions** of char with O₂, CO₂ or H₂O have defined reactants and products. Their heat follows from tabulated enthalpies; only the char's composition and the reaction temperature need care.
- **Pyrolysis steps** are lumps. "Wood → gas" stands for many reactions whose products shift with temperature and heating rate, so its heat is not a property of wood but of one scheme.

The reason is char. Releasing volatiles is endothermic, forming char from them exothermic, so a step that makes more char is less endothermic, or exothermic. A heat fitted with one scheme's char yield, moved to a scheme with another, can have the wrong size and sign.

Nor can the heat of pyrolysis be found from heating values: wood, char and volatiles each hold tens of MJ/kg known to a few percent, while their difference is a few hundred kJ/kg. Heating values fix formation enthalpies, not the small heat between them.

## The limits of one constant

- **Temperature.** The Kirchhoff shift is ignored: small for char and gas reactions; for pyrolysis, small only with the constant taken near the reaction's mean temperature at the case's heating rate.
- **Composition.** A lumped step's products are fixed, though real ones shift with temperature and heating rate, and the heat with them.
- **Heat capacity.** The solid `c_p` are constants. That leaves the heat alone but changes `T_s`, so where a reaction runs and which temperature its constant belongs to; a Kirchhoff shift from these `c_p` is only as good as they are.

Choosing a value for a given case is the subject of a how-to guide still to come ([#411](https://github.com/trymarz/porousGasificationFoam/issues/411)); until then, [case guide → heat of reaction at reaction temperature](case-guide.md#heat-of-reaction-at-reaction-temperature).
