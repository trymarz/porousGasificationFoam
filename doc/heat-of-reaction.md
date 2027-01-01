# Heat of reaction

This page explains what the input `heatOfReaction` means physically, and what one constant per reaction cannot represent. It applies to mode `solidReactionEnergyFromEnthalpy false`, the default, where the heat of each solid reaction is that constant times its rate. To pick a value, go to [choose a `heatOfReaction`](choose-heat-of-reaction.md).

It is the last of four pages on the energy of solid reactions, after [theory → reaction heat](theory-exchange-energy.md#reaction-heat), which says where the heat is booked, and [reaction energy](theory-reaction-energy.md), which shows where it comes from.

In short:

- **A difference of two states.** Products minus reactants, all at the solid temperature $T_s$, per kg of solid reactant, **positive when endothermic**.
- **It depends on temperature** (Kirchhoff), so a constant belongs to the temperature where the reaction runs.
- **It depends on the states of the products**: water as vapour or liquid differs by the heat of condensation.
- **For pyrolysis it depends on the scheme**: a lumped step's heat is tied to the scheme's char yield.

## What the number means

`heatOfReaction` is the heat the solid must supply for 1 kg of reactant to turn into products, everything starting and ending at $T_s$.

| Property | Meaning | Where in the code |
|---|---|---|
| States | every reactant and product at $T_s$ | [theory → reaction heat](theory-exchange-energy.md#reaction-heat) |
| Sign | positive = endothermic: the reaction takes `rate × heat` out of the solid | `ODESolidHeterogeneousChemistryModel.C:478-481` |
| Basis | J per kg of rate: per kg of solid reactant consumed; with no solid reactant, per kg of gas reactants | `solidReactionStoichiometry.H:34-42` |
| Water | the gas H₂O is vapour, so the heat is on a lower-heating-value (LHV) basis | `H2O` in `$FOAM_ETC/thermoData/thermoData` |

With fixed start and end states the heat is a state function (Hess's law): two reactions in series have the sum of their heats, if both are written at the same $T_s$ and on consistent bases.

The gas reactants, too, start at $T_s$, though they arrive at $T_g$: PGF books their warming separately, so leave it out of the constant.

<details>
<summary>Gas reactants: their warming is not part of the heat</summary>

Gas reactants arrive at $T_g$, not at $T_s$. PGF brings them to $T_s$ with a separate term, $Q_{\mathrm{reac},s}$ (`gasSolidHeatExchange.C:333-345`), before the reaction books its heat ([theory → reaction heat](theory-exchange-energy.md#reaction-heat), step 1 of the figure). A heat that already included that warming would count it twice. The total from gas at $T_g$ to products at $T_s$ is the same either way (Hess's law); the code only splits it so that each part has one sender and one receiver.

</details>

## Reaction heat and formation enthalpies

The heat of a reaction is the difference of the formation enthalpies, carried to the reaction's temperature, with ν in kg per kg of the solid reactant:

$$
\Delta H_r(T) = \sum_{\text{products}} \nu_i\,h_i(T) - \sum_{\text{reactants}} \nu_i\,h_i(T),
\qquad h_i(T) = \Delta h_{f,i} + \int_{T_\text{ref}}^{T} c_{p,i}\,\mathrm{d}T
$$

- **`true`**: the code computes the right-hand side from each species' formation enthalpy (`Hf` for solids) and $c_p$, at whatever $T_s$ the reaction runs.
- **`false`** (the default): the user gives the left-hand side as one number. The solids' `Hf` then do not enter the energy at all, so they can be left out. That helps, since the `Hf` of a real feedstock is usually not known.

*Source:* `solidTemperatureIncrement`, `ODESolidHeterogeneousChemistryModel.C:1217-1236`; the same split at `:533-550`.

An `Hf` that is not used can still do harm later. `heatOfReaction` and `Hf` describe the same chemical energy, and a mismatch shows once the case is switched to `true`. So give a solid `Hf` only when it is known and consistent with `heatOfReaction`. Mode `true` stops with an error naming any solid that has none ([reaction energy → fixed twice](theory-reaction-energy-rule.md#one-rule-each-chemical-energy-is-booked-once)).

## Temperature dependence

Differentiating the equation above gives Kirchhoff's law:

$$
\frac{\mathrm{d}\,\Delta H_r}{\mathrm{d}T} = \sum_{\text{products}} \nu_i\,c_{p,i} - \sum_{\text{reactants}} \nu_i\,c_{p,i} = \Delta c_p
$$

If the products hold more heat per kelvin than the reactants, the reaction grows more endothermic as $T$ rises. The [reaction-energy page](theory-reaction-energy.md#what-both-books-agree-on) shows the integrated form at 1200 K. For the char and gas reactions:

| Reaction | ΔH 298 K [kJ/mol] | ΔH 1000 K [kJ/mol] | Change 298 → 1000 K |
|---|---|---|---|
| C + ½O₂ → CO | −110.5 | −112.0 | −1.3 % |
| C + O₂ → CO₂ | −393.5 | −394.6 | −0.3 % |
| C + CO₂ → 2CO | +172.4 | +170.6 | −1.1 % |
| C + H₂O(g) → CO + H₂ | +131.3 | +135.9 | +3.4 % |

<details>
<summary>How the table was computed</summary>

From the NASA-polynomial fits in OpenFOAM's `etc/thermoData/thermoData` (v2406): `C<GR>`, `O2`, `CO`, `CO2`, `H2`, `H2O`, the same data PGF's gas thermo uses. Each ΔH is Σν h(T) of the products minus that of the reactants, all at the same T.

</details>

Here the heat is large and $\Delta c_p$ small, so the shift is a few percent.

**Pyrolysis is the other way round:** its heat is small and the shift large. The `macroTGA` wood → gas step, with the cases' own $c_p$, has $\Delta c_p \approx -0.7$ kJ/kg/K. Between 298 K and 700 K its heat shifts by about −0.3 MJ/kg, more than the heat itself, 0.11 MJ/kg. Hence PGF asks for the constant at reaction temperature ([theory → reaction heat](theory-exchange-energy.md#reaction-heat)).

### Which temperature a constant belongs to

A reaction runs only within a window of temperature. Below it the rate is negligible, above it the reactant is gone. For one pyrolysis step the window is a few tens of kelvin wide, around the temperature where the rate peaks.

Take the constant near the *rate-weighted mean temperature* $\bar T$ of that window. A constant taken at another temperature $T_0$ is wrong by $\Delta c_p (T - T_0)$ at each moment, which averages over the reaction to

$$
\Delta c_p\,(\bar T - T_0)
$$

With $T_0 = \bar T$ the errors before and after cancel, so the constant is nearly exact for the reaction as a whole.

**The window moves with the heating rate.** Faster heating moves it up, for a single first-order step by tens of kelvin per tenfold rate. So a constant from an experiment at one heating rate belongs to the wrong temperature in a case heated much faster or slower.

## The states of the products

The same reaction has a different heat if a product ends in a different state. In practice this matters mostly for water:

- PGF's gas carries water as **vapour**, the basis of the **lower heating value** (LHV).
- A heat from **higher heating values** (HHV) ends with liquid water and includes its condensation, 2.44 MJ per kg of water at 25 °C. For C + H₂O → CO + H₂ that is 44 kJ/mol, a third of the heat.

Formation enthalpies based on HHV are fine if the water is liquid on both sides ([tips](case-tips.md#consistent-hf-and-heatofreaction)). Mixing the two bases is what breaks the balance.

Solids need the same care. Char is not graphite, so a heat for pure carbon is per kg of carbon, not of char. Ash must pass through unchanged ([reaction energy, example 2](theory-reaction-energy-rule.md)).

## Heterogeneous reactions and pyrolysis

- **Heterogeneous reactions** of char with O₂, CO₂ or H₂O have defined reactants and products. Their heat follows from tabulated enthalpies; only the char's composition and the reaction temperature need care.
- **Pyrolysis steps** are lumps. "Wood → gas" stands for many reactions whose products shift with temperature and heating rate, so its heat is not a property of wood but of one scheme.

The reason is char. Releasing volatiles takes heat in, and forming char from them gives heat out. So a step that makes more char is less endothermic, or even exothermic. A heat fitted with one scheme's char yield, moved to a scheme with another, can have the wrong size and sign.

Nor can the heat of pyrolysis be found from heating values. Wood, char and volatiles each hold tens of MJ/kg, known to a few percent, while their difference is a few hundred kJ/kg: about as large as that error.

## The limits of one constant

- **Temperature.** The Kirchhoff shift is ignored. That is a small error for char and gas reactions. For pyrolysis it is small only with the constant taken near the reaction's mean temperature at the case's heating rate.
- **Composition.** A lumped step's products are fixed, though real ones shift with temperature and heating rate, and the heat with them.
- **Heat capacity.** The solid $c_p$ are constants. They do not enter the heat, but they set how fast $T_s$ rises, and so when and how hot a reaction runs. A Kirchhoff shift worked out from these $c_p$ is only as good as they are.

Choosing a value for a given case, with literature values: [choose a `heatOfReaction`](choose-heat-of-reaction.md).
