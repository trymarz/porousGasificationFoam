# Choosing `heatOfReaction`

With `solidReactionEnergyFromEnthalpy false`, each solid reaction's heat is one constant, `heatOfReaction`, times its rate. This page says what that constant must be, where to get it, and how far off one constant can be. Why the heat is booked at the solid temperature, and where it goes: [theory → reaction heat](theory.md#reaction-heat). How it relates to the solids' `Hf`: [reaction energy](theory-reaction-energy.md) and [case guide → consistent `Hf` and `heatOfReaction`](case-guide.md#consistent-hf-and-heatofreaction).

In short:

- **What it is.** The heat of the reaction with every participant at `T_s`, in J per kg of rate, **positive when endothermic**, given at the reaction's peak-rate temperature `T_peak`.
- **Char and gas reactions.** Compute them from JANAF enthalpies near 1000 K, with water as vapour. One constant is good to about 1 %.
- **Pyrolysis.** Take the heat from the same source as the kinetics, with its char yield. The choice of source matters far more than any temperature correction.
- **Drying.** About 2.26 MJ per kg of water at 100 °C, plus a sorption heat below fibre saturation.

The detail is in folded boxes.

## What the constant is

| Property | Value | Where in the code |
|---|---|---|
| Position | 4th entry of `(A Ta Tcrit heatOfReaction n1 …)` | [solid and chemistry files](case-solid.md) |
| Sign | positive = endothermic: the ODE takes `rate × heat` out of the solid | `ODESolidHeterogeneousChemistryModel.C:460-463` |
| Unit | J per kg of rate: per kg of solid reactant; with no solid reactant, per kg of gas reactants | `solidReactionStoichiometry.H:34-42` |
| Temperature | every participant at `T_s`; not corrected with temperature | [theory → reaction heat](theory.md#reaction-heat) |
| Gas basis | the gas H₂O is JANAF vapour, so heats are on a lower-heating-value (LHV) basis | `H2O` in `$FOAM_ETC/thermoData/thermoData` |

??? note "Gas reactants: their heating is not part of the constant"
    PGF brings each gas reactant from `T_g` to `T_s` with a separate term, `Q_reac,s` (`gasSolidHeatExchange.C:333-345`). A heat that also counts that warming counts it twice. Give the heat with the gas reactants already at `T_s`.

??? note "The solids' `Hf` do not enter the energy in this mode"
    With `false`, the in-step solid temperature moves with the integrated reaction heat, not with the solids' `Hf` (`solidTemperatureIncrement`, `ODESolidHeterogeneousChemistryModel.C:1169-1183`; the same split at `:515-530`). `Hf` matters again only when the case is switched to `true`, so keep it consistent anyway ([case guide](case-guide.md#consistent-hf-and-heatofreaction)). The in-step `T_s` gap of [#409](https://github.com/trymarz/porousGasificationFoam/issues/409) belongs to mode `true` only.

## Char and gas reactions

Compute the heat from tabulated enthalpies at a temperature near the reaction's, with water as vapour, and convert to per kg of the solid reactant.

| Reaction | ΔH 298 K [kJ/mol] | ΔH 1000 K [kJ/mol] | Change 298 → 1000 K | Change 900 → 1100 K | At 1000 K [MJ/kg C] |
|---|---|---|---|---|---|
| C + ½O₂ → CO | −110.5 | −112.0 | −1.3 % | 1.1 % | −9.32 |
| C + O₂ → CO₂ | −393.5 | −394.6 | −0.3 % | 0.1 % | −32.85 |
| C + CO₂ → 2CO | +172.4 | +170.6 | −1.1 % | 1.1 % | +14.21 |
| C + H₂O(g) → CO + H₂ | +131.3 | +135.9 | +3.4 % | 0.1 % | +11.31 |

??? note "How the table was computed"
    From the NASA-polynomial fits in OpenFOAM's `etc/thermoData/thermoData` (v2406): `C<GR>`, `O2`, `CO`, `CO2`, `H2`, `H2O`. PGF's gas thermo uses the same data. Each ΔH is Σν h(T) of the products minus that of the reactants, all at the same T; per kg with 12.011 g/mol of C.

??? note "Char is not graphite"
    The table is per kg of carbon. A char with carbon fraction `Y_C` reacts `Y_C` kg of carbon per kg of char, so multiply by `Y_C`, or derive the heat from the char's `Hf` ([case guide](case-guide.md#consistent-hf-and-heatofreaction)). If the char carries ash, the ash must pass through unchanged ([reaction energy](theory-reaction-energy.md), example 2). For a char of 85 % carbon the correction is 15 %, larger than any temperature effect here.

## Pyrolysis steps

Take the heat from the paper that gives the kinetics, together with its char yield, and keep its sign and basis straight.

- **Same source as the kinetics.** A pyrolysis heat is tied to the scheme it was fitted with: which steps there are, and how much char each makes. Moved to another scheme, it can have the wrong size and even the wrong sign.
- **Not from heating values.** Wood (16–20 MJ/kg) minus its char and volatiles is a small difference of large numbers, each known to ±5–10 %; even the sign comes out uncertain. Heating values give `Hf`, not pyrolysis heats.
- **Measured heats depend on char yield.** DSC measurements give the primary pyrolysis heat as a linear function of the final char yield (Rath et al. 2003, [doi:10.1016/S0016-2361(02)00138-2](https://doi.org/10.1016/S0016-2361(02)00138-2); the coefficients are not verified here). A single DSC number is therefore valid only at the char yield it came with.

| Source | Scheme | Heat per step | Basis, sign | Status |
|---|---|---|---|---|
| Park, Atreya & Baum 2010, *Combust. Flame* 157:481–494, [doi:10.1016/j.combustflame.2009.10.006](https://doi.org/10.1016/j.combustflame.2009.10.006) | proposed model: wood → tar, gas, intermediate solid; intermediate solid → char | 80 kJ/kg endothermic for each wood step; 300 kJ/kg exothermic for intermediate solid → char | per kg of reacting solid; fitted to particle-centre temperatures, not DSC | read in full text for #411's scouting; not re-checked here; tar-step heats not verified |
| Anca-Couce & Scharler 2017, *Fuel* 206:572–579, [doi:10.1016/j.fuel.2017.06.011](https://doi.org/10.1016/j.fuel.2017.06.011) (RAC scheme, after Ranzi/CRECK) | lumped cellulose, hemicellulose, lignin, with a secondary-charring fraction `x` | e.g. activated cellulose → products 0.56(1 − x) − 1.47x kJ/g | per g of reactant, endothermic positive, from net calorific values (LHV) | read from the scheme's published PDF for #411's scouting; not re-checked here |

!!! warning "Not verified, so not given"
    The DSC coefficients of Rath et al. 2003, and the heats used by Di Blasi 2008 (*Prog. Energy Combust. Sci.* 34:47) and Grønli & Melaaen 2000 (*Energy Fuels* 14:791), could not be read in a primary text. They are left out until someone checks them; [#411](https://github.com/trymarz/porousGasificationFoam/issues/411) tracks this.

??? note "The `macroTGA` tutorials"
    The `macroTGA` cases use wood → targas +110 kJ/kg, wood → char1 0, char1 → 0.65 char + 0.35 gas −210 kJ/kg (`constant/chemistryProperties`). The scheme is Park's model 3 (`thermoData/solidThermoData`), not his proposed model, so the proposed model's +80/+80/−300 kJ/kg is not the right comparison. The values have been in the cases since the first commit; the `solidThermoData` comment says these cases reproduce the PGF paper's validation ([doi:10.1016/j.cpc.2022.108407](https://doi.org/10.1016/j.cpc.2022.108407)); whether model 3 in Park 2010 gives the same heats has not been checked. Do not quote them as Park's until it is.

## Drying

The latent heat of water is 2.26 MJ/kg at 100 °C and 2.44 MJ/kg at 25 °C (steam tables), per kg of water, endothermic. Below fibre saturation, bound water also needs its heat of sorption, which grows towards dry wood; its size is not verified here. Moisture evaporation as a model: [#115](https://github.com/trymarz/porousGasificationFoam/issues/115).

## Limitations

Each item names an error of the constant and its size. They add up; for pyrolysis the source scatter dominates.

??? note "Kirchhoff shift and the choice of `T_peak`"
    The true heat changes with temperature as `dΔH/dT = Σ ν c_p(products) − c_p(reactant)`. For char and gas reactions this is 1–3 % from 298 K to 1000 K and about 1 % over ±100 K (table above). For the `macroTGA` wood → targas step it is 1.10 − 1.80 = −0.70 kJ/kg/K, using the cases' `c_p`; across its 10–90 % conversion window of 60–80 K that is ±25 kJ/kg, ±23 % of 110 kJ/kg. The error is linear in `T`, so over a whole reaction it largely cancels if the constant is taken at the mean conversion temperature. Between 298 K and 700 K the shift is about −0.3 MJ/kg, more than the heat itself: never give a 298 K value.

??? note "Heating rate"
    `T_peak` moves with the heating rate. Integrating the `macroTGA` scheme at a constant rate gives:

    | Heating rate | wood → targas | wood → char1 | char1 → char + gas |
    |---|---|---|---|
    | 0.1 K/s | 602 K (562–621) | 597 K (551–617) | 660 K (622–680) |
    | 1 K/s | 653 K (607–675) | 648 K (594–671) | 713 K (672–737) |
    | 10 K/s | 712 K (658–738) | 706 K (643–733) | 776 K (729–804) |

    Peak rate, with the 10–90 % conversion window in brackets. `T_peak` moves about 55 K per decade; a constant taken at a heating rate ten times off is wrong by about 0.70 × 55 ≈ 38 kJ/kg, 35 % of the wood → targas heat. Use the heating rate of your case, not that of the experiment.

??? note "DSC heats must match the scheme and its char yield"
    A DSC heat is measured for one wood, one heating rate and one char yield. In a scheme that makes a different amount of char, the same number breaks the energy balance; the error can exceed the heat itself, sign included. This, not temperature, is the largest error for pyrolysis: the scatter between sources is 2–10 times any Kirchhoff error above.

??? note "HHV vs LHV"
    PGF's gas water is vapour. A heat derived from higher heating values counts the condensation of the water formed: 2.44 MJ per kg of water. For C + H₂O → CO + H₂ written with liquid water, that is 44 kJ/mol, 33 % of the heat. The [case guide's `Hf` recipe](case-guide.md#consistent-hf-and-heatofreaction) uses HHV with liquid water on purpose; that is consistent, because it counts the water both ways.

??? note "The per-kg basis"
    Papers give heats per kg of initial wood, of a component, of char formed or of volatiles formed. PGF wants per kg of the reaction's solid reactant, as consumed. A heat per kg of char formed must be multiplied by the step's char yield; one per kg of initial wood must be divided by the fraction of wood that goes through the step. Old inputs written for the pre-#201 rule carry an extra factor: [case guide → reaction inputs from before #201](case-guide.md#reaction-inputs-from-before-201).

??? note "Sign conventions"
    Papers write the heat of pyrolysis as positive for endothermic, as ΔH (also positive for endothermic) or as heat released (positive for exothermic). Check against a statement in the text ("endothermic", "exothermic"), not against the sign alone. In PGF, endothermic is positive; `case-solid.md` says the same as "< 0 exothermic".

??? note "Consistency between `Hf` and `heatOfReaction`"
    In this mode the solids' `Hf` do not enter the energy, so a mismatch costs nothing now. It does when the case is switched to `true`, or when someone checks energy by Hess's law over a chain of reactions. The `park2010*` entries are an example: wood `Hf` −1.04 MJ/kg and char `Hf` −0.021 MJ/kg imply that wood → gas absorbs about 1 MJ/kg, roughly ten times the `macroTGA` heats. They are kept as validated; do not reuse them in mode `true`. The recipe for consistent values: [case guide → consistent `Hf` and `heatOfReaction`](case-guide.md#consistent-hf-and-heatofreaction).

??? note "The constant-`c_p` solid"
    The solid `c_p` is constant per component, while real wood's grows with temperature (the `wood` entry in `thermoData/solidThermoData` uses Grønli's 1500 + T J/kg/K, taken at 450 K). This does not change the heat, but it changes `T_s`, and so where the reaction runs and which `T_peak` the heat belongs to. It also makes a Kirchhoff shift computed from the case's `c_p` only as good as those constants.
