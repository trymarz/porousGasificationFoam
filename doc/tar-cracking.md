# Add tar that cracks from heat

This page adds thermal tar cracking to a gasifier case: fresh wood tar that breaks down into gas in hot, oxygen-free zones. Read it if your case leaves much `tar` in the gas and uses the [fitted gas set](gas-reaction-check.md#the-fitted-set). It is an option; no tutorial uses it by default.

In short:

- The `tar` of the fitted set is benzene. Benzene hardly cracks from heat below about 1500 K, so don't give it a published tar-cracking rate.
- Add a new gas, `freshTar`, that the wood releases and that cracks into CO, CO₂, CH₄, H₂ and some benzene.
- Change the wood's yields with it, so that C, H and O still balance.
- No solver code changes: the reaction is an ordinary `irreversibleArrheniusReaction`.

## Why benzene cannot stand in

Wood first releases tar rich in oxygen. When that tar gets hot, it breaks into gas, mostly CO, and leaves a smaller amount of stable aromatic tar. Measured cracking rates describe this fresh tar.

Benzene, C₆H₆, is one of the stable leftovers. It has no oxygen, so it cannot give the measured CO either. This is how much of each is gone after a given time at one temperature:

| Temperature | Benzene, 1 s | Fresh tar, 10 ms | Fresh tar, 100 ms | Fresh tar, 1 s |
|---|---|---|---|---|
| 900 K | 0 % | 0.4 % | 4 % | 31 % |
| 1100 K | 0 % | 4 % | 30 % | 97 % |
| 1300 K | 0.1 % | 16 % | 82 % | 100 % |
| 1500 K | 52 % | 42 % | 99 % | 100 % |

Benzene is from Cantera with `nDodecane_Reitz`, in CO, H₂, CO₂ and steam without O₂. Fresh tar is the rate below. Cracking needs time in hot gas: a flame zone crossed in 10 ms removes only part of the tar.

## The reaction

By mass, fresh tar gives 56.3 % CO, 11.1 % CO₂, 8.8 % CH₄, 1.7 % H₂ and 22 % benzene. The ready pieces are in [`canonical/tarCracking`](../tutorials/cases/canonical/tarCracking): `freshTar.reaction` for `constant/reactions` and `freshTar.thermo` for `constant/thermo.compressibleGas`.

| Quantity | Value | Where it comes from |
|---|---|---|
| Gas shares | as above | Boroson's, as listed by [Gerber et al. 2010](https://doi.org/10.1016/j.fuel.2010.03.034), Table 7, with C₂ gases counted as CH₄ |
| Part that does not crack | 22 % | the same paper, Table 6; taking it as benzene is **our assumption** |
| Rate | 9.55e4 1/s, 93.3 kJ/mol | [Boroson et al. 1989](https://doi.org/10.1002/aic.690350113), hardwood tar, 773 to 1073 K, 0.9 to 2.2 s |
| Heat released | 42 kJ/kg | value common in wood models, e.g. [Trninić et al. 2020](https://www.mas.bg.ac.rs/_media/istrazivanje/fme/vol48/4/2__m_trninic.pdf), Table 4 |

The composition of fresh tar follows from its products: 54.1 % C, 5.7 % H and 40.3 % O. Its enthalpy is that of the products plus 42 kJ/kg, so the heat of cracking is the same at every temperature. Its molar mass, 162 kg/kmol, is a choice; the rate per second does not depend on it.

!!! warning "The two rate constants are not checked in the original paper"
    We could not open the full text, and found no open source that quotes this pair. [Gerber et al. 2010](https://doi.org/10.1016/j.fuel.2010.03.034) base their rate on Boroson's work too, but give 2.3e4 1/s and 80 kJ/mol. At 1100 K the two agree within 3 %; from 900 to 1500 K Gerber's is between 1.4 and 0.7 times the rate here. Check `A` and `E` before you publish results that rest on them.

**How uncertain the rate is.** Softwood tar was measured to convert by 88 % in 0.12 s at 990 °C ([Morf et al. 2002](https://data.zhenzhi.com/details/1/867975512)). The rate above gives 80 %. The other common one, 4.28e6 1/s with 107.5 kJ/mol (Liden et al. 1988), gives 100 % and is about ten times faster at 1100 K. Run both to see whether your result depends on it.

## Add it to a case

1. Append `freshTar.thermo` to `constant/thermo.compressibleGas`, and the reaction to the `reactions` block of `constant/reactions`.
2. Add `freshTar` to the `species` list in `constant/reactions`, and to any function object that lists the gases.
3. Replace `tar` in the wood's pyrolysis reaction by `freshTar`, and rebalance C, H and O. Keep the char, CO, H₂ and CH₄ yields; the three elements then fix the fresh tar, CO₂ and H₂O.
4. With `solidReactionEnergyFromEnthalpy`, set the wood's `Hf` again, because its products changed ([choose a heatOfReaction](choose-heat-of-reaction.md)).

For the wood of `rectangleGasifier` step 3 gives:

```cpp
wood = 0.2 char + 0.105 CO + 0.08589 CO2 + 0.01 H2 + 0.18654 H2O + 0.04 CH4 + 0.37257 freshTar
```

These yields are as assumed as the ones they replace. A change of yields moves the gas composition by itself, so also run the new yields without the reaction, to see what the cracking does.

## What it leaves out

- **Soot and heavier tar.** Morf et al. found soot to be a major product. The gas set has neither, so that carbon ends in CO, CH₄ and benzene.
- **Cracking on hot char**, which can be faster than cracking in the gas.
- **Direct burning of fresh tar.** Where O₂ is present, it must crack first, and then its gases burn. So a run with fresh tar but without the cracking reaction locks up most of the wood's fuel, and its fire may go out: don't use it as the reference for the effect of cracking.

**Benzene and tar limits.** The [European tar guideline](https://publications.tno.nl/publication/34628252/L1v4K9/c02090.pdf) does not count benzene as tar. Report `tar` (benzene) and `freshTar` separately, and don't compare benzene with published tar limits.

## The check

`canonical/tarCracking` is one sealed, adiabatic cell of fresh tar, steam and N₂ from 1100 K. In 0.5 s, 91 % of the fresh tar cracks. PGF stays within 0.012 K and 5e-5 in mass fraction of a separate integration, and C, H and O change by less than 1e-9 of their amount. This shows that PGF solves the reaction correctly, not that the rate is right for your wood.

[← Back to the table of contents](README.md)
