# Choose a `heatOfReaction`

This page picks the number to enter for each solid reaction in mode `solidReactionEnergyFromEnthalpy false`; what that number means, and why one constant has limits, is on [heat of reaction](heat-of-reaction.md). Here the steps are practical: check the sign, basis and temperature, then follow the recipe for your kind of reaction.

In short:

- **Char and gas reactions** (char with O₂, CO₂ or H₂O): compute the heat from tabulated enthalpies near the reaction's temperature, with water as vapour, then scale it to the char.
- **Pyrolysis steps**: take the heat from the same source as the kinetics, with that source's char yield. Convert its sign and basis.
- **Drying**: the latent heat of water at the drying temperature, plus the sorption heat of bound water if the wood starts below fibre saturation.

```mermaid
flowchart TD
  Q{"What does the step do?"} -->|"char + O₂, CO₂ or H₂O"| A["Char and gas reactions<br>tabulated enthalpies at T_s, water as vapour"]
  Q -->|"wood → char + volatiles"| B["Pyrolysis steps<br>same source as the kinetics"]
  Q -->|"moisture → vapour"| C["Drying<br>latent heat, plus sorption heat"]
  A & B & C --> D["Check sign, basis, temperature"]
```

The details and the literature values are in folded boxes.

## Check the number before you enter it

Every `heatOfReaction` must pass five checks. [Heat of reaction → what the number means](heat-of-reaction.md#what-the-number-means) explains each; the code that sets them is cited there.

1. **Position.** It is the 4th entry of `(A Ta Tcrit heatOfReaction n1 …)` ([solid and chemistry files](case-solid.md)).
2. **Sign.** Positive is endothermic. A paper's sign convention varies, so read it from the text ("endothermic", "exothermic"), not from the sign alone.
3. **Unit and basis.** J per kg of the reaction's solid reactant, as consumed; with no solid reactant, per kg of the gas reactants. Papers give kJ/kg, kJ/g or kJ/mol, per kg of wood, of a component, or of char or volatiles formed: convert.
4. **States.** Every reactant and product at the solid temperature `T_s`, water as vapour (lower heating value, LHV). Leave out the warming of gas reactants from `T_g` to `T_s`; PGF adds it separately.
5. **Temperature.** Take the value near the temperature where the reaction runs in *your* case, not at 298 K and not at an experiment's heating rate far from yours.

<details>
<summary>Inputs written for the rule before #201</summary>

Older inputs in mass-based mode carry `heatOfReaction·Σ`, with Σ the sum of the reactant coefficients. Convert them as [tips → reaction inputs from before #201](case-tips.md#reaction-inputs-from-before-201) says before comparing them with a literature value.

</details>

## Char and gas reactions

Compute the heat from tabulated enthalpies at the reaction's temperature, then scale it to your char.

1. Pick the value for the reaction from the table below, at 1000 K. Over 900–1100 K each changes by less than 1 %; for C + H₂O → CO + H₂ even the 298 K value is within 3.5 %.
2. Multiply by the char's carbon mass fraction `Y_C`, if the rest of the char is ash that passes through unchanged ([reaction energy](theory-reaction-energy.md), example 2).
3. Convert MJ/kg to J/kg for the input.

| Reaction | Heat at 1000 K [MJ per kg C] |
|---|---|
| C + ½O₂ → CO | −9.32 |
| C + O₂ → CO₂ | −32.85 |
| C + CO₂ → 2CO | +14.21 |
| C + H₂O(g) → CO + H₂ | +11.31 |

For example, a char of 85 % carbon and 15 % inert ash, gasified by CO₂, gets 0.85 × 14.21 = 12.08 MJ/kg, so `heatOfReaction` = `1.208e7`.

<details>
<summary>How the table was computed</summary>

From the NASA-polynomial fits in OpenFOAM's `etc/thermoData/thermoData` (v2606): `C<GR>`, `O2`, `CO`, `CO2`, `H2`, `H2O`, the same data PGF's gas thermo uses. Each heat is Σν h(T) of the products minus that of the reactants at 1000 K, divided by 12.011 g/mol of carbon. The same reactions in kJ/mol at 298 K and 1000 K: [heat of reaction → temperature dependence](heat-of-reaction.md#temperature-dependence).

</details>

<details>
<summary>When the char is more than carbon and ash</summary>

A char that still holds hydrogen and oxygen releases them too, and a heat per kg of carbon misses that part. Then derive the heat from formation enthalpies instead: the char's `Hf` from its heating value and ultimate analysis ([tips → consistent `Hf` and `heatOfReaction`](case-tips.md#consistent-hf-and-heatofreaction)), carried to the reaction temperature.

</details>

## Pyrolysis steps

Take the heat from the paper that gives the kinetics, together with its char yield.

1. **Same source as the kinetics.** A lumped step's heat belongs to its scheme and that scheme's char yield ([heat of reaction → heterogeneous reactions and pyrolysis](heat-of-reaction.md#heterogeneous-reactions-and-pyrolysis)). Do not combine kinetics from one paper with a heat from another.
2. **Sign from the text.** Note which steps the paper calls endothermic and which exothermic. Enter endothermic as positive.
3. **Basis per kg of the step's solid reactant.** A heat per kg of char formed is multiplied by the step's char yield; one per kg of initial wood is divided by the fraction of wood that goes through the step.
4. **Temperature.** A heat fitted to an experiment belongs to that experiment's heating rate. If your case heats much faster or slower, the reaction runs at another temperature; estimate the shift as `Δc_p × ΔT` (below) and decide whether it matters.
5. **Not from heating values.** Wood, char and volatiles each hold tens of MJ/kg, known to a few percent, while the heat of pyrolysis is a few hundred kJ/kg. The difference of heating values does not give it, not even its sign.

<details>
<summary>Worked example: the <code>macroTGA</code> tutorials</summary>

The `macroTGA` cases use Park's model 3 (Park, Atreya & Baum 2010, Table 9): wood → tar, wood → intermediate solid, and intermediate solid → 0.65 char + 0.35 gas. Park calls the tar step endothermic, gives the intermediate-solid step zero heat, and the char-forming step exothermic, with 110, 0 and 210 kJ/kg, each per kg of the reacting solid. In PGF's sign that is:

```cpp
wood  = targas                 (2.0e10  1.78e4 300  1.10e5 1)
wood  = char1                  (2.51e7  1.4e4  300  0e5    1)
char1 = 0.65 char + 0.35 gas   (1.38e10 1.9e4  300 -2.1e5  1)
```

The PGF paper's validation uses the same values ([Żuk et al. 2022](https://doi.org/10.1016/j.cpc.2022.108407), Table 5). Park fitted them, with the kinetics, to the centre temperatures of 25.4 mm dry maple spheres in a furnace at 638–879 K; they are not DSC measurements. Park's proposed model (Table 10) has other heats; they belong to its other steps and do not fit model 3.

</details>

<details>
<summary>How far the reaction temperature moves with heating rate</summary>

Integrating the `macroTGA` scheme at a constant heating rate gives where each step runs: the peak-rate temperature, the rate-weighted mean temperature, and the 10–90 % conversion window.

| Heating rate | wood → targas | wood → char1 | char1 → char + gas |
|---|---|---|---|
| 0.1 K/s | peak 602 K, mean 594 K (562–621) | 597 K, 586 K (551–617) | 660 K, 653 K (622–680) |
| 1 K/s | 653 K, 643 K (607–675) | 648 K, 635 K (594–671) | 713 K, 706 K (672–737) |
| 10 K/s | 712 K, 701 K (658–738) | 706 K, 691 K (643–733) | 776 K, 768 K (729–804) |

Each tenfold heating rate moves a step by about 55 K. The wood → targas step, with the cases' `c_p` (wood 1800, gas about 1100 J/kg/K), has `Δc_p ≈ −0.70 kJ/kg/K`, so a value taken at a heating rate ten times off is wrong by about 0.70 × 55 ≈ 38 kJ/kg: 35 % of its 110 kJ/kg. Take the constant near the mean temperature at your case's heating rate; within one reaction the error then largely cancels ([heat of reaction → which temperature](heat-of-reaction.md#which-temperature-a-constant-belongs-to)).

</details>

## Drying

A drying step takes the latent heat of water at the temperature where it dries, about 100 °C at atmospheric pressure.

| Quantity | Value | Basis |
|---|---|---|
| Latent heat at 25 °C | 2.44 MJ/kg | per kg of water evaporated, endothermic |
| Latent heat at 100 °C | 2.26 MJ/kg | per kg of water evaporated, endothermic |
| Extra heat of bound water, near dry wood | about 14 kJ/mol, about 0.8 MJ/kg | per kg of water, falls to near zero towards fibre saturation |

The basis depends on how the step is written. With the moisture as its own solid component (`moisture = H2O`), the rate is per kg of water, and the heat is the latent heat. With a wet wood that splits (`wetwood = 0.9 wood + 0.1 H2O`), the rate is per kg of wet wood, and the heat is the latent heat times the water fraction, 0.1. Moisture evaporation as a model of its own: [#115](https://github.com/trymarz/porousGasificationFoam/issues/115).

## Literature values

Each value below was checked against its source. Use it only together with that source's kinetics and char yield.

| Source | Steps | Heat | Basis, sign |
|---|---|---|---|
| Park, Atreya & Baum 2010, *Combust. Flame* 157:481, [doi:10.1016/j.combustflame.2009.10.006](https://doi.org/10.1016/j.combustflame.2009.10.006), Table 9 (model 3) | wood → tar; wood → intermediate solid; intermediate solid → 0.65 char + 0.35 gas | 110; 0; 210 kJ/kg | per kg of reacting solid; tar step endothermic, char step exothermic |
| same, Table 10 (proposed model) | wood → tar, → gas, → intermediate solid; intermediate solid → char | 80 each; 300 kJ/kg | per kg of reacting solid; the three wood steps endothermic, the char step exothermic |
| Anca-Couce, RAC scheme (2017), from Anca-Couce & Scharler 2017, *Fuel* 206:572, [doi:10.1016/j.fuel.2017.06.011](https://doi.org/10.1016/j.fuel.2017.06.011) | activated cellulose → products (R2); activated hemicellulose → products (R6) | 0.56(1 − x) − 1.47x; 0.25(1 − x) − 1.42x kJ/g | per g of reactant, from net calorific values (LHV); `x` is the secondary-charring fraction, whose term is negative, so positive is endothermic |
| IAPWS-IF97, Wagner et al. 2000, *J. Eng. Gas Turbines Power* 122:150, [doi:10.1115/1.483186](https://doi.org/10.1115/1.483186) | water, liquid → vapour | 2.44 at 25 °C; 2.26 at 100 °C MJ/kg | per kg of water, endothermic |
| Dietenberger, Glass & Boardman 2024, *Adsorption* 30:1251, [doi:10.1007/s10450-024-00495-2](https://doi.org/10.1007/s10450-024-00495-2), section 5.4 | bound water in beech, beyond the latent heat | about 14 kJ/mol at low moisture; under 1 kJ/mol near saturation | per mol of water, endothermic on desorption |

The RAC scheme is published as a PDF on the TU Graz site, "RAC detailed scheme for biomass pyrolysis, version 2017"; its note says each heat is the difference between the net calorific values of reactants and products.

**Not checked, so not given.** The following could not be read in a primary text, and their numbers are left out until someone checks them. Rath et al. 2003, *Fuel* 82:81, [doi:10.1016/S0016-2361(02)00138-2](https://doi.org/10.1016/S0016-2361(02)00138-2), measured the primary pyrolysis heat of beech and spruce by DSC and found it linear in the final char yield (their abstract); the coefficients of that line are not verified. Also not verified: the heats in Di Blasi 2008, *Prog. Energy Combust. Sci.* 34:47, [doi:10.1016/j.pecs.2006.12.001](https://doi.org/10.1016/j.pecs.2006.12.001); Grønli & Melaaen 2000, *Energy Fuels* 14:791, [doi:10.1021/ef990176q](https://doi.org/10.1021/ef990176q); and the Ranzi/CRECK papers before RAC. [#411](https://github.com/trymarz/porousGasificationFoam/issues/411) tracks this.

## Pitfalls

Most wrong values come from one of these.

- **HHV instead of LHV.** A heat from higher heating values counts the condensation of the water formed, 2.44 MJ per kg of water. For C + H₂O → CO + H₂ with liquid water that is a third of the heat ([heat of reaction → the states of the products](heat-of-reaction.md#the-states-of-the-products)).
- **The wrong sign.** Papers write the heat as positive for endothermic, as ΔH, or as heat released. Check the text.
- **The wrong basis.** Per kg of wood, of a component, of char formed, per mol, per g: convert to per kg of the step's solid reactant.
- **Kinetics and heat from two sources.** A heat fitted with another scheme or char yield can have the wrong size and sign.
- **Gas-reactant warming counted twice.** Give the heat with the gas reactants already at `T_s` ([heat of reaction → gas reactants](heat-of-reaction.md#what-the-number-means)).
- **A 298 K value for pyrolysis.** Its Kirchhoff shift to the reaction temperature can exceed the heat itself ([heat of reaction → temperature dependence](heat-of-reaction.md#temperature-dependence)).

<details>
<summary>The solids' <code>Hf</code> in this mode</summary>

With `solidReactionEnergyFromEnthalpy false` the solids' `Hf` do not enter the energy (`solidTemperatureIncrement`, `ODESolidHeterogeneousChemistryModel.C:1217-1236`; the same split at `:533-550`), and since [#419](https://github.com/trymarz/porousGasificationFoam/pull/419) they may be left out. A `Hf` you do give should agree with `heatOfReaction` ([tips → consistent `Hf` and `heatOfReaction`](case-tips.md#consistent-hf-and-heatofreaction)); it matters once the case is switched to `true`. The `park2010*` entries of `thermoData/solidThermoData` do not agree: their `Hf` imply that wood → gas absorbs about 1 MJ/kg, ten times the 110 kJ/kg of Park's model 3. They cost nothing in the `macroTGA` cases, which run in mode `false`; do not switch those cases to `true`.

</details>

Where the heat goes once it is booked: [theory → reaction heat](theory-exchange-energy.md#reaction-heat).

[← Back to the table of contents](README.md)
