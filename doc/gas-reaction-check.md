# Gas reactions against detailed chemistry

This page shows how close PGF's gas reactions come to real gas, and where they do not. It also gives a set of rates fitted to detailed chemistry, which the tutorials use ([issue 467](https://github.com/trymarz/porousGasificationFoam/issues/467)). Below, the *old set* is the one they had before.

In short:

- PGF solves the reactions it is given correctly: in sealed test cells it ends within 0.1 K of an independent solution of the same reactions.
- The old set was not a good picture of the gas. It burned CO and H₂ tens to thousands of times too slowly, and it left tar behind, so pyrolysis gas ended about 350 to 400 K too hot.
- The fitted set burns at about the right speed and brings pyrolysis gas to within about 80 K.
- The fitted set needs `method fullJacobian;` ([reversible gas reactions](reversible-gas-reactions.md#use-the-full-jacobian)). With OpenFOAM's own model it crashes in hot cells.

## Why the gas reactions matter

The gas reactions burn the volatiles, so they set how hot the gas gets. The steps that absorb heat, such as steam breaking up tar, hold that temperature down. If tar survives the flame, its share of the O₂ burns CO and H₂ instead, which releases more heat. The gas is then too hot and has the wrong composition.

## Three answers to the same question

The test is a sealed box of gas that loses no heat. It starts hot, reacts for one second, and its temperature and composition are recorded. Each box is computed three ways:

| Answer | What it is | What a difference means |
|---|---|---|
| PGF | `porousGasificationFoam` on one cell with inert solid | |
| Reference | the same reactions solved by another program, on Cantera's thermodynamics with the case's JANAF data | PGF solves the reactions wrongly |
| Detailed chemistry | Cantera with a full mechanism: GRI-Mech 3.0, or `nDodecane_Reitz` where there is tar (as benzene) | the short list of reactions is too simple, or its rates are wrong |

There are eleven mixtures, each from 1000, 1200, 1500 and 2000 K at 1 bar. Nine test one reaction each. The last two, producer gas and pyrolysis gas with O₂, test the whole set.

The figure shows, for the start at 1200 K, whether each mixture burns at the right moment and ends at the right temperature. The closer a curve is to the black one, the better.

![Gas temperature over time in the simulation, from 1200 K, for eleven mixtures. Black is detailed chemistry, blue the old set, orange the fitted set](img/gas-chemistry/cells-fitted-1200K.png)

How to read it:

- **Left to right is time in the simulation**, from a millionth of a second (1 µs) to one second. The scale is logarithmic, because a flame can take well under a millisecond while slower reactions go on for the whole second.
- **A steep rise is the gas burning.** The further right it is, the later the gas burns; one mark further is ten times later.
- **The right end is the final temperature.** The temperature scale differs from panel to panel.
- **Without O₂ nothing burns**, so three panels stay flat or fall: the reactions with steam are slow at 1200 K, or absorb heat.

Lines are the reference and circles are PGF, which starts at 1 ms, its time step. The circles lie on the lines of their own colour, so PGF solves both sets correctly. The first circle or two after a fast flame can sit above the line, because PGF takes 1 ms steps and the flame is shorter than that.

## The fitted set

Units are kmol, m³, s and K. Reactions are written as OpenFOAM reads them: `O2^1` means first order in O₂, and without `^` the order is the coefficient.

| Reaction | Type | A | Ta |
|---|---|---|---|
| `2 H2 + O2 = 2 H2O` | reversible | 1.29e12 | 11131 |
| `2 CO + O2 = 2 CO2` | reversible | 3.43e12 | 16968 |
| `CO + H2O = CO2 + H2` | reversible | 4.78e11 | 32506 |
| `CH4 + 0.5 O2^1 = CO + 2 H2` | irreversible | 1.04e14 | 32054 |
| `tar + 3 O2^1 = 6 CO + 3 H2` | irreversible | 6.37e13 | 31945 |
| `CH4 + H2O = CO + 3 H2` | irreversible | 2.29e16 | 47176 |
| `tar + 6 H2O^1 = 6 CO + 9 H2` | irreversible | 3.57e20 | 60579 |

The ready file is [`canonical/flameEquilibrium/base/constant/reactions`](../tutorials/cases/canonical/flameEquilibrium/base/constant/reactions). `charOnlyMoveCases/*` and `solidAdvection` have the same one.

**These rates are a fit, not published values.** `A` and `Ta` of each step were chosen so that its own mixtures reach half of their temperature change at the time detailed chemistry does. The steps with steam were fitted up to 2500 K and the others up to 2000 K, so hotter cells use an extrapolation. Producer gas and pyrolysis gas were left out of the fit, so they are a fair test of it.

The last reaction is not in the old set. Without it, tar at its fitted speed loses the race for O₂ against CO and H₂, about 2 % of it survives, and pyrolysis gas from 1000 and 1200 K ends about 270 to 310 K too hot. In detailed chemistry the left-over tar reacts on with steam, which cools the gas.

## How good it is

Final temperature minus that of detailed chemistry, from 1000 / 1200 / 1500 / 2000 K:

| Mixture | Old set | Fitted set |
|---|---|---|
| Pyrolysis gas with tar + O₂ | +347 / +407 / +389 / +352 K | −81 / −6 / +6 / +66 K |
| Producer gas + O₂ | +17 / +3 / +17 / +119 K | +1 / +3 / +17 / +119 K |

Time to half of the temperature change, divided by that of detailed chemistry (1 is perfect):

| Mixture | Old set | Fitted set |
|---|---|---|
| CO + O₂ | 16 to 490 | 0.25 to 5.3 |
| H₂ + O₂ | 540 to 8600 | 0.26 to 3.6 |
| Pyrolysis gas with tar + O₂ | 21 to 300 | 0.19 to 1.3 |
| Producer gas + O₂ | 68 to 810 | 0.10 to 2.2 |

These times are those of the reference, so they judge the reactions themselves. PGF cannot show a flame shorter than its time step: at the 1 ms used here, such a flame appears in the first step.

## In a 2D gasifier case

The fitted set ran for 10 s in the 2D downdraft rectangle of [issue 463](https://github.com/trymarz/porousGasificationFoam/issues/463), which now uses it. C, H and O balanced within 0.25 %, and the hottest gas was 1750 K, against 1457 K with the set the case had before. Faster burning makes the oxygen zone hotter, not cooler. The first 10 s are start-up, so they say nothing yet about the gas a steady gasifier makes.

A later run went on to 12,003 s ([results](https://github.com/trymarz/porousGasificationFoam/issues/463)). Its temperatures and gas had settled after about 1000 s, with the hottest gas at 1721 K at the end, and C, H and O balanced within 0.41 %. Its bed was still changing slowly, and the tighter balance check of [issue 467](https://github.com/trymarz/porousGasificationFoam/issues/467) is still open.

This run needed two things:

- **A solver that rejects impossible trial steps**, which `fullJacobian` does ([when a trial step leaves the valid range](reversible-gas-reactions.md#when-a-trial-step-leaves-the-valid-range)).
- **A short flow time step while the gas ignites.** At 1 ms single cells reach over 4000 K for a few steps around 0.5 s; at 0.5 ms the gas stays below 1900 K. After the ignition 1 ms is enough, 2 ms already loses several per cent of the H balance, and 5 ms crashes. `Allrun.long` of the case takes 0.5 ms for the first 3 s and 1 ms after.

## What it still gets wrong

- **Very hot flames.** H₂ flames end 100 to 550 K too hot with any set of this kind, because the radicals O, H and OH are missing ([reversible gas reactions](reversible-gas-reactions.md#what-the-reverse-global-steps-leave-out)).
- **Cool starts.** From 1000 K, producer gas burns about ten times and pyrolysis gas about five times too early. A single Arrhenius rate has no delay while radicals build up.
- **Tar is benzene here.** Real wood tar is a mixture, and the mechanism used for it was made for a diesel surrogate fuel, not for tar and steam. This is the least certain part. Benzene hardly cracks from heat; [fresh wood tar](tar-cracking.md) does, as an option.
- **Mixing is not tested.** The cells have no flow, so they say nothing about how fast O₂ reaches the fuel.

## Run it yourself

The sets, the mixtures and the commands are in [`applications/test/gasChemistry`](../applications/test/gasChemistry/README.md). Add a set to `gasSets.py`, run the cells, and compare.

[← Back to the table of contents](README.md)
