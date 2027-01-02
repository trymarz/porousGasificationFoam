# January 2027

This page tells in plain words what changed in PGF in January 2027, so far up to 2 January. Read it to follow the work without reading code; every number links to the change or issue behind it.

In short, less heat goes missing, the gas can now feel how tightly the bed is packed, and several crashes are gone or explain themselves. All 14 changes were merged on 1 January.

The tests behind these changes were short. Gas and temperature values from the gasifier runs are provisional until three faults in how the char reacts are fixed ([see below](#what-is-still-open)).

## Less heat goes missing

Heat drives everything in a gasifier. So the heat that goes in, comes out and stays inside must add up. Two places were found where it was handled wrongly.

### The walls no longer swallow heat

In the [simple test box](changelog-2026-12.md#a-simple-test-box-revealed-hidden-errors), the walls are meant to keep the heat in. But they took up heat radiation from the glowing bed, and that heat was lost. In two tests of 30 seconds, this drained 14 and 26 % of the heat that the oxygen makes by burning char to CO.

Now the walls send all radiation back ([#587](https://github.com/trymarz/porousGasificationFoam/pull/587), [#585](https://github.com/trymarz/porousGasificationFoam/issues/585)). The hottest char became 11 and 21 K hotter, and the gas changed by about 1 percentage point at most. A test of 30 seconds is too short to show where a long run settles.

The example with spheres has the same walls and got the same fix. A new check adds up the heat after each run of either example.

### The gas takes its heat along correctly

In each time step, the heat was moved with a gas flow that was slightly out of date. In December, the same mistake was fixed for the [gases themselves](changelog-2026-12.md#the-main-loss-of-material-is-fixed). Now the heat, too, is moved once more with the final flow of the step ([#592](https://github.com/trymarz/porousGasificationFoam/pull/592), [#586](https://github.com/trymarz/porousGasificationFoam/issues/586)).

It matters when the flow jumps from step to step. In one second of a larger gasifier run, 6.4 % of the heat was missing before; now it is 1.5 %. The old program leaves about the same rest with steps half as long, so it probably comes from how the balance is read.

<div class="panels">

![Heat radiation taken up by the walls of the test box: 153 W before, none now](img/changelog/2027-01/heat-1.svg)
![Heat missing in a small gas tube: 0.56 % before, 0.002 % now](img/changelog/2027-01/heat-2.svg)

*Both measured in short tests: the walls of the test box no longer take up radiation, and in a tube with a pulsing gas flow almost no heat goes missing*

</div>

## The gas can feel the bed it flows through

Gas has to squeeze between the pieces of wood and char. Until now, one fixed number per place said how hard that is. It stayed the same when the gas got faster or when the bed burned away.

Two new choices make this more realistic. Both are off unless you turn them on, and cases that don't use them give the same results as before.

- **Resistance that follows the bed.** It depends on the speed of the gas, the size of the pieces and the space between them, by a textbook formula named after Ergun ([#590](https://github.com/trymarz/porousGasificationFoam/pull/590)). Where the bed has burned away, the resistance goes away too.
- **Gas that speeds up between the pieces.** Gas must move faster through narrow gaps, so it has more push. The program can now count that ([#599](https://github.com/trymarz/porousGasificationFoam/pull/599)).

The second choice matters for a fast jet, such as oxygen blown into the bed. We let a jet of cold nitrogen enter at 30 m/s and looked how deep it gets before it slows to 3 m/s. In a packed bed nothing changes; in a loose bed the jet reaches about a third further.

<div class="panels">

![In a packed bed with 40 % open space, the jet reaches 7.6 mm with both rules](img/changelog/2027-01/jet-1.svg)
![In a loose bed with 70 % open space, the jet reaches 18.4 mm with the old rule and 24.7 mm with the new one](img/changelog/2027-01/jet-2.svg)

*Calculated with PGF for pieces of 8 mm, with the new resistance in all four runs; both pictures have the same scale*

</div>

**What this does not show.** The tests check that the formulas are solved correctly, not that they fit a real bed of wood. No measurement of a jet was compared, and no long gasifier run with these choices has been checked ([#589](https://github.com/trymarz/porousGasificationFoam/issues/589)).

## Fewer crashes, and clearer ones

When something goes wrong, the program should stop at once and say why. Three changes help:

- **A failed gas calculation stops the run.** Before, the program printed a warning and went on with a spoiled gas. One large run crashed later, in another place, with a message that hid the cause ([#588](https://github.com/trymarz/porousGasificationFoam/pull/588), [#582](https://github.com/trymarz/porousGasificationFoam/issues/582)).
- **Almost no gas is no longer a problem.** With tiny traces of a gas, the char reactions could end in zero divided by zero, and a test with small grid cells crashed. The same formula is now calculated in a safer order ([#576](https://github.com/trymarz/porousGasificationFoam/pull/576), [#575](https://github.com/trymarz/porousGasificationFoam/issues/575)).
- **A full bed no longer stops the run by mistake.** The rule that keeps each small box of the grid from overfilling could miss a box in rare cases, about once in 100,000 steps of one large run ([#581](https://github.com/trymarz/porousGasificationFoam/pull/581), [#580](https://github.com/trymarz/porousGasificationFoam/issues/580)).

## Spheres for a round bed

The spheres stand in for the moving bed; they are not real pieces of wood. Until now, new spheres could only be added to a flat bed, one sphere thick. Now a round bed, or a slice of one, can be refilled too ([#579](https://github.com/trymarz/porousGasificationFoam/pull/579), [#578](https://github.com/trymarz/porousGasificationFoam/issues/578)). It was used for 10 simulated seconds with about 17,500 spheres.

Runs with spheres also got slower after they were stopped and resumed. One cause is found: one or two processor threads did nearly all the work. It is shared evenly again. In one test, that part of each step took 22 to 30 milliseconds instead of 32 to 39 ([#584](https://github.com/trymarz/porousGasificationFoam/pull/584), [#583](https://github.com/trymarz/porousGasificationFoam/issues/583)). Other parts are still slower after a resume, and the reason is not known ([#566](https://github.com/trymarz/porousGasificationFoam/issues/566)).

## The guides are easier to read

The guides were gone through group by group ([#571](https://github.com/trymarz/porousGasificationFoam/issues/571)):

- **The model** ([#572](https://github.com/trymarz/porousGasificationFoam/pull/572)): each equation now starts with what it means.
- **The heat of reactions** ([#595](https://github.com/trymarz/porousGasificationFoam/pull/595)): the main argument is no longer hidden in folded boxes.
- **How the program works** ([#598](https://github.com/trymarz/porousGasificationFoam/pull/598)): each stage of a time step says what it is for.
- **How-to guides** ([#600](https://github.com/trymarz/porousGasificationFoam/pull/600)): the [case tips](case-tips.md) start with a table of symptoms.
- **Input files** ([#601](https://github.com/trymarz/porousGasificationFoam/pull/601)): the long tables are split by topic.

A few statements that did not match the program were corrected on the way.

## What is still open

As of 2 January. The first three affect the gas, temperature and tar values of all gasifier runs so far, which is why those are provisional:

- Char reacts with CO₂ and steam far faster than measured wood char does ([#607](https://github.com/trymarz/porousGasificationFoam/issues/607)).
- Two reactions of char with oxygen each get the whole supply of oxygen, when they should share it ([#606](https://github.com/trymarz/porousGasificationFoam/issues/606)).
- The guide does not say clearly how to give the surface of the char, and the test box probably has the wrong value ([#604](https://github.com/trymarz/porousGasificationFoam/issues/604)).

Other open points:

- Rounding errors in solids that are used up can hold back part of the moving bed for a step ([#602](https://github.com/trymarz/porousGasificationFoam/issues/602)).
- The search for the gas temperature can fail at 1000 K, because the data for CO₂ make a small jump there ([#591](https://github.com/trymarz/porousGasificationFoam/issues/591)).
- The example with spheres reports success even when one of its checks could not run ([#593](https://github.com/trymarz/porousGasificationFoam/issues/593)).
- A run without spheres cannot always go on from its own saved files ([#603](https://github.com/trymarz/porousGasificationFoam/issues/603)).

Most open points of [December](changelog-2026-12.md#what-is-still-open) remain, and so does its [order of next steps](changelog-2026-12.md#what-comes-next).

## All changes

<details>
<summary>All 14 changes, with their issues and commits</summary>

**Guides and website**

- [#572](https://github.com/trymarz/porousGasificationFoam/pull/572) docs(theory): make the model pages easier to read. Related: [#571](https://github.com/trymarz/porousGasificationFoam/issues/571). Commit [`930ade8`](https://github.com/trymarz/porousGasificationFoam/commit/930ade85405b994566c3e1f440483c6af4bfc040).
- [#595](https://github.com/trymarz/porousGasificationFoam/pull/595) docs(theory): make the reaction energy pages easier to read. Related: [#571](https://github.com/trymarz/porousGasificationFoam/issues/571). Commit [`dcd6414`](https://github.com/trymarz/porousGasificationFoam/commit/dcd641427c1e59e87319eda77aa06378394b53dd).
- [#598](https://github.com/trymarz/porousGasificationFoam/pull/598) docs(theory): make the code map, solid step and DEM exchange easier to read. Related: [#571](https://github.com/trymarz/porousGasificationFoam/issues/571). Commit [`10f5e2f`](https://github.com/trymarz/porousGasificationFoam/commit/10f5e2fc75acc1d9eee55e028b9c87a73356f454).
- [#600](https://github.com/trymarz/porousGasificationFoam/pull/600) docs: make the how-to guides and case tips easier to read. Related: [#571](https://github.com/trymarz/porousGasificationFoam/issues/571). Commit [`add5ca1`](https://github.com/trymarz/porousGasificationFoam/commit/add5ca1baa7703bbaa4f6b233e33bfe8be3ba521).
- [#601](https://github.com/trymarz/porousGasificationFoam/pull/601) docs(reference): make the case file pages easier to look things up in. Related: [#571](https://github.com/trymarz/porousGasificationFoam/issues/571). Commit [`cbe8b38`](https://github.com/trymarz/porousGasificationFoam/commit/cbe8b38940f8d6254be16776b03244b6b0ed65ea).

**Fire and gas**

- [#576](https://github.com/trymarz/porousGasificationFoam/pull/576) fix(pyrolysis): divide before squaring in the solid rate derivative. Solves [#575](https://github.com/trymarz/porousGasificationFoam/issues/575). Commit [`eee7c03`](https://github.com/trymarz/porousGasificationFoam/commit/eee7c03fa6792822c2de1cec4ab191b39eb50bb4).
- [#587](https://github.com/trymarz/porousGasificationFoam/pull/587) fix(tutorials): keep the rectangleGasifier wall out of radiation. Solves [#585](https://github.com/trymarz/porousGasificationFoam/issues/585). Related: [#463](https://github.com/trymarz/porousGasificationFoam/issues/463), [#593](https://github.com/trymarz/porousGasificationFoam/issues/593). Commit [`a97f26f`](https://github.com/trymarz/porousGasificationFoam/commit/a97f26f380c792a5f8b81e15e711d114c12e8223).
- [#588](https://github.com/trymarz/porousGasificationFoam/pull/588) fix(YEqn): stop when a gas species solve fails. Related: [#463](https://github.com/trymarz/porousGasificationFoam/issues/463), [#582](https://github.com/trymarz/porousGasificationFoam/issues/582). Commit [`9fa226c`](https://github.com/trymarz/porousGasificationFoam/commit/9fa226c6280dfacb3bd132e8bc4f84354293fe8d).
- [#590](https://github.com/trymarz/porousGasificationFoam/pull/590) feat: choose the flow resistance per case, add an Ergun model. Related: [#330](https://github.com/trymarz/porousGasificationFoam/issues/330), [#589](https://github.com/trymarz/porousGasificationFoam/issues/589). Commit [`52c7bb5`](https://github.com/trymarz/porousGasificationFoam/commit/52c7bb5be14456475c2590de1f69f79a9bdb4cba).
- [#592](https://github.com/trymarz/porousGasificationFoam/pull/592) fix(EEqn): move the gas energy again with the final flow of the step. Solves [#586](https://github.com/trymarz/porousGasificationFoam/issues/586). Related: [#560](https://github.com/trymarz/porousGasificationFoam/pull/560), [#576](https://github.com/trymarz/porousGasificationFoam/pull/576), [#591](https://github.com/trymarz/porousGasificationFoam/issues/591). Commit [`b1796d5`](https://github.com/trymarz/porousGasificationFoam/commit/b1796d5dbe3421ea8e97cd2f0dc0d8a33616f879).
- [#599](https://github.com/trymarz/porousGasificationFoam/pull/599) feat: choose the gas inertia per case, add one for the gas between the pieces. Related: [#589](https://github.com/trymarz/porousGasificationFoam/issues/589), [#592](https://github.com/trymarz/porousGasificationFoam/pull/592). Commit [`8de0d48`](https://github.com/trymarz/porousGasificationFoam/commit/8de0d4841a0bc52adf56abf187267659d5cbd23c).

**The moving bed**

- [#579](https://github.com/trymarz/porousGasificationFoam/pull/579) feat(DEM): refill a 3D bed of spheres with bedFeed. Solves [#578](https://github.com/trymarz/porousGasificationFoam/issues/578). Commit [`1ca1356`](https://github.com/trymarz/porousGasificationFoam/commit/1ca1356304b8fb22731a32c78a047c6195c0d270).
- [#581](https://github.com/trymarz/porousGasificationFoam/pull/581) fix(solid): keep both limiter bounds of a cell in the fallback. Solves [#580](https://github.com/trymarz/porousGasificationFoam/issues/580). Commit [`ce66bf7`](https://github.com/trymarz/porousGasificationFoam/commit/ce66bf76589f7e9160c62b26c7b321cb9e320cdb).
- [#584](https://github.com/trymarz/porousGasificationFoam/pull/584) fix(DEM): share contacts evenly between threads after a resume. Solves [#583](https://github.com/trymarz/porousGasificationFoam/issues/583). Commit [`0fa4603`](https://github.com/trymarz/porousGasificationFoam/commit/0fa4603b91c9ef0a425ccd5eafe336f6e0a989ba).

</details>

[← Back to the table of contents](README.md)
