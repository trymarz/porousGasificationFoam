# October 2026

This page tells in plain words what changed in PGF in October 2026. Read it to follow the work without reading code; every number links to the change or issue behind it.

In short, gas and heat that used to disappear are now accounted for, runs end without crashing, and the long file that calculates the solid was split into parts. Most of the 41 changes came in the last six days.

![Five topics of the month and the number of merged changes per day, on one time line](img/changelog/2026-10/timeline.svg)

## A shorter front page

*14 October*

The first page a visitor sees was cut from 875 to 97 lines ([#112](https://github.com/trymarz/porousGasificationFoam/pull/112)). The details moved to pages of their own, with a first example to follow step by step.

## Runs that end properly

*17 to 28 October*

On one computer, about half of the test cases finished their work and then crashed on the way out. PGF and OpenFOAM each had a part with the same name, and both tried to clean it up. The one in PGF got a new name ([#118](https://github.com/trymarz/porousGasificationFoam/pull/118)).

<div class="panels">

![Before](img/changelog/2026-10/clean-end-1.svg)
![Now](img/changelog/2026-10/clean-end-2.svg)

*On the computer where this was checked, 12 of 23 test cases crashed after their last step; with the new name all 23 end properly*

</div>

Each version of PGF can now be built in a folder of its own, so one build no longer overwrites another ([#123](https://github.com/trymarz/porousGasificationFoam/pull/123)). The tests also gave the same results on a second, different system ([#129](https://github.com/trymarz/porousGasificationFoam/pull/129)).

## Nothing gets lost

*26 to 31 October*

In a closed box, gas that comes out of the solid has nowhere to go, so all of it must still be there at the end. It was not. One mistake counted only a part of the new gas ([#125](https://github.com/trymarz/porousGasificationFoam/pull/125)), and another lost gas when it warmed up or its space changed ([#131](https://github.com/trymarz/porousGasificationFoam/pull/131)).

<div class="panels">

![The test](img/changelog/2026-10/closed-box-1.svg)
![Gas that is still there](img/changelog/2026-10/closed-box-2.svg)

*In a closed box the solid turns into gas. At first about half of that gas was missing; after two corrections about 99 % is kept*

</div>

Heat was put in order as well:

- **Heat passed between solid and gas** is now worked out once, so one side gets exactly what the other gives ([#121](https://github.com/trymarz/porousGasificationFoam/pull/121)).
- **Places where the solid is almost gone** no longer jump to impossible temperatures, which could stop a run ([#106](https://github.com/trymarz/porousGasificationFoam/pull/106)).
- **Rising pressure** warmed the gas too much, because the solid's share of the space was counted as gas ([#160](https://github.com/trymarz/porousGasificationFoam/pull/160)).

Eight example cases that stopped at the first step work again ([#135](https://github.com/trymarz/porousGasificationFoam/pull/135)).

## The solid model, in parts

*27 to 30 October*

One very long file calculated everything about the solid. First, the rules for how much solid counts as empty, a trace, loose or connected were gathered in one place ([#133](https://github.com/trymarz/porousGasificationFoam/pull/133)). Then, in one day, six parts moved out into files of their own, such as the falling bed ([#142](https://github.com/trymarz/porousGasificationFoam/pull/142)) and the heat of the solid ([#148](https://github.com/trymarz/porousGasificationFoam/pull/148)).

This changed how the program reads, not what it calculates. After the last step, none of nearly 35,000 result files differed ([#151](https://github.com/trymarz/porousGasificationFoam/pull/151)).

<div class="panels">

![Before](img/changelog/2026-10/solid-parts-1.svg)
![Now](img/changelog/2026-10/solid-parts-2.svg)

*The main file went from 2,424 to 934 lines on 30 October, and six parts now have files of their own; bar length is the number of lines*

</div>

## Tests you can repeat

*27 to 31 October*

One command now runs a group of tests and remembers when each group last passed ([#126](https://github.com/trymarz/porousGasificationFoam/pull/126)). Tests work on a copy, so the originals stay clean ([#124](https://github.com/trymarz/porousGasificationFoam/pull/124)).

The tests with separate pieces of wood gave different results each time. The cause was simple: every run started from a new random bed. Now they always start from the same one ([#154](https://github.com/trymarz/porousGasificationFoam/pull/154), [#155](https://github.com/trymarz/porousGasificationFoam/pull/155)).

<div class="panels">

![Before: a new bed each time](img/changelog/2026-10/same-bed-1.svg)
![Now: the same bed](img/changelog/2026-10/same-bed-2.svg)

*Before, two runs of one test started from different beds, and one result was 34 % apart; now both start from the same bed and give exactly the same result. The beds are drawn as a sketch*

</div>

One comparison skipped results that have a direction, such as speed, and still said everything was fine. It now compares them too ([#153](https://github.com/trymarz/porousGasificationFoam/pull/153)).

## All changes

<details>
<summary>All 41 changes, with their issues and commits</summary>

**Heat and gas**

- [#91](https://github.com/trymarz/porousGasificationFoam/pull/91) fix(chemistry): restore the kinetic rate at the head of each Jacobian sweep. Commit [`c3db7f5`](https://github.com/trymarz/porousGasificationFoam/commit/c3db7f511e9cb45ad21f45dbb016c535274df6dc).
- [#106](https://github.com/trymarz/porousGasificationFoam/pull/106) fix(pyrolysis): stop near-empty solid distorting Ts. Commit [`c595677`](https://github.com/trymarz/porousGasificationFoam/commit/c59567738769d9d98761050a438a2828ced8bb24).
- [#121](https://github.com/trymarz/porousGasificationFoam/pull/121) fix(pyrolysis): make the solid/gas energy exchange conserve. Related: [#106](https://github.com/trymarz/porousGasificationFoam/pull/106). Commit [`85dbf97`](https://github.com/trymarz/porousGasificationFoam/commit/85dbf9786c5883b9962cab5d24edd945fa2cc30b).
- [#125](https://github.com/trymarz/porousGasificationFoam/pull/125) fix(pyrolysis): stop dropping gas-side mass and energy. Related: [#105](https://github.com/trymarz/porousGasificationFoam/issues/105), [#108](https://github.com/trymarz/porousGasificationFoam/pull/108), [#114](https://github.com/trymarz/porousGasificationFoam/issues/114), [#122](https://github.com/trymarz/porousGasificationFoam/pull/122). Commit [`29b2d83`](https://github.com/trymarz/porousGasificationFoam/commit/29b2d83846e231b0600d9272c45bcfaab1ce76bd).
- [#131](https://github.com/trymarz/porousGasificationFoam/pull/131) fix(solver): stop the pressure equation dropping gas mass. Solves [#128](https://github.com/trymarz/porousGasificationFoam/issues/128). Commit [`5146f93`](https://github.com/trymarz/porousGasificationFoam/commit/5146f93bb952b4ceb9c8c808d3708d83835182b7).
- [#135](https://github.com/trymarz/porousGasificationFoam/pull/135) fix(tutorials): add the missing Ts solver to eight tutorial cases. Related: [#25](https://github.com/trymarz/porousGasificationFoam/pull/25), [#27](https://github.com/trymarz/porousGasificationFoam/pull/27), [#31](https://github.com/trymarz/porousGasificationFoam/pull/31), [#32](https://github.com/trymarz/porousGasificationFoam/pull/32), [#131](https://github.com/trymarz/porousGasificationFoam/pull/131), [#133](https://github.com/trymarz/porousGasificationFoam/pull/133). Commit [`5ade0e2`](https://github.com/trymarz/porousGasificationFoam/commit/5ade0e2475b41b81c200e4d89e5a96a07be9bad4).
- [#136](https://github.com/trymarz/porousGasificationFoam/pull/136) fix(pyrolysis): recover Ts against the pre-reaction heat capacity. Solves [#134](https://github.com/trymarz/porousGasificationFoam/issues/134). Related: [#43](https://github.com/trymarz/porousGasificationFoam/pull/43), [#106](https://github.com/trymarz/porousGasificationFoam/pull/106), [#117](https://github.com/trymarz/porousGasificationFoam/issues/117), [#121](https://github.com/trymarz/porousGasificationFoam/pull/121), [#125](https://github.com/trymarz/porousGasificationFoam/pull/125), [#131](https://github.com/trymarz/porousGasificationFoam/pull/131). Commit [`c341b80`](https://github.com/trymarz/porousGasificationFoam/commit/c341b80b0321face4077071e5d99400a7f5c6806).
- [#160](https://github.com/trymarz/porousGasificationFoam/pull/160) fix(solver): weight the gas pressure work by porosityF. Related: [#105](https://github.com/trymarz/porousGasificationFoam/issues/105), [#131](https://github.com/trymarz/porousGasificationFoam/pull/131), [#132](https://github.com/trymarz/porousGasificationFoam/issues/132). Commit [`6d1d74a`](https://github.com/trymarz/porousGasificationFoam/commit/6d1d74a8d29ca20e39e9597a4005899fece8a2e0).

**The solid model**

- [#122](https://github.com/trymarz/porousGasificationFoam/pull/122) refactor(pyrolysis): name each solid mask after its threshold. Related: [#121](https://github.com/trymarz/porousGasificationFoam/pull/121). Commit [`b11dd3c`](https://github.com/trymarz/porousGasificationFoam/commit/b11dd3c41ae9c2269de8a55a43610803e2a822a6).
- [#133](https://github.com/trymarz/porousGasificationFoam/pull/133) refactor(pyrolysis)!: give the solid regimes one owner, SolidState. Related: [#43](https://github.com/trymarz/porousGasificationFoam/pull/43), [#106](https://github.com/trymarz/porousGasificationFoam/pull/106), [#121](https://github.com/trymarz/porousGasificationFoam/pull/121), [#125](https://github.com/trymarz/porousGasificationFoam/pull/125), [#127](https://github.com/trymarz/porousGasificationFoam/issues/127), [#131](https://github.com/trymarz/porousGasificationFoam/pull/131), [#134](https://github.com/trymarz/porousGasificationFoam/issues/134). Commit [`3226916`](https://github.com/trymarz/porousGasificationFoam/commit/322691685f128cee19f2697477de36db4239ee2a).
- [#138](https://github.com/trymarz/porousGasificationFoam/pull/138) refactor(pyrolysis): split the solid energy step into named helpers. Related: [#136](https://github.com/trymarz/porousGasificationFoam/pull/136), [#137](https://github.com/trymarz/porousGasificationFoam/issues/137). Commit [`b4a4404`](https://github.com/trymarz/porousGasificationFoam/commit/b4a440422caf97b29d05b6253924835c395a646d).
- [#140](https://github.com/trymarz/porousGasificationFoam/pull/140) refactor(pyrolysis): split recoverPorosity into named steps. Related: [#137](https://github.com/trymarz/porousGasificationFoam/issues/137), [#138](https://github.com/trymarz/porousGasificationFoam/pull/138), [#139](https://github.com/trymarz/porousGasificationFoam/issues/139). Commit [`d3b30c2`](https://github.com/trymarz/porousGasificationFoam/commit/d3b30c2f50c115de2fc9f972ce93f1cd6af69fa6).
- [#141](https://github.com/trymarz/porousGasificationFoam/pull/141) refactor(pyrolysis): split solveSpeciesMass into named steps. Related: [#137](https://github.com/trymarz/porousGasificationFoam/issues/137), [#139](https://github.com/trymarz/porousGasificationFoam/issues/139), [#140](https://github.com/trymarz/porousGasificationFoam/pull/140). Commit [`023d733`](https://github.com/trymarz/porousGasificationFoam/commit/023d7331d75d92aa3b484a80a20383d119acac47).
- [#142](https://github.com/trymarz/porousGasificationFoam/pull/142) refactor(pyrolysis): extract the bed collapse into BedCollapse. Related: [#137](https://github.com/trymarz/porousGasificationFoam/issues/137), [#139](https://github.com/trymarz/porousGasificationFoam/issues/139), [#140](https://github.com/trymarz/porousGasificationFoam/pull/140), [#141](https://github.com/trymarz/porousGasificationFoam/pull/141). Commit [`5788bea`](https://github.com/trymarz/porousGasificationFoam/commit/5788bea7b3ea03c875308d1633f3476e91f13b59).
- [#143](https://github.com/trymarz/porousGasificationFoam/pull/143) refactor(pyrolysis): move the DEM lambdaDot coupling into LambdaDotCoupling. Related: [#137](https://github.com/trymarz/porousGasificationFoam/issues/137), [#139](https://github.com/trymarz/porousGasificationFoam/issues/139), [#140](https://github.com/trymarz/porousGasificationFoam/pull/140), [#142](https://github.com/trymarz/porousGasificationFoam/pull/142). Commit [`a4dd912`](https://github.com/trymarz/porousGasificationFoam/commit/a4dd9129a9dc09056acc18354cee1eea1485d8f6).
- [#144](https://github.com/trymarz/porousGasificationFoam/pull/144) refactor(pyrolysis): move the gas-solid heat exchange into GasSolidHeatExchange. Related: [#137](https://github.com/trymarz/porousGasificationFoam/issues/137), [#139](https://github.com/trymarz/porousGasificationFoam/issues/139), [#142](https://github.com/trymarz/porousGasificationFoam/pull/142), [#143](https://github.com/trymarz/porousGasificationFoam/pull/143). Commit [`9419b53`](https://github.com/trymarz/porousGasificationFoam/commit/9419b5348c3e6d6655a48af504c0f687b7fcc407).
- [#145](https://github.com/trymarz/porousGasificationFoam/pull/145) refactor(pyrolysis): move the solid reports into SolidStateChecker. Related: [#137](https://github.com/trymarz/porousGasificationFoam/issues/137), [#139](https://github.com/trymarz/porousGasificationFoam/issues/139), [#143](https://github.com/trymarz/porousGasificationFoam/pull/143), [#144](https://github.com/trymarz/porousGasificationFoam/pull/144). Commit [`46b4c0a`](https://github.com/trymarz/porousGasificationFoam/commit/46b4c0aee08bedf7a9d2bb0c0e6f454ebd19a868).
- [#146](https://github.com/trymarz/porousGasificationFoam/pull/146) refactor(pyrolysis): name the constructor's setup steps. Related: [#137](https://github.com/trymarz/porousGasificationFoam/issues/137), [#139](https://github.com/trymarz/porousGasificationFoam/issues/139), [#145](https://github.com/trymarz/porousGasificationFoam/pull/145). Commit [`79a8335`](https://github.com/trymarz/porousGasificationFoam/commit/79a8335a5b9c603275931401744c0cff8e00e34c).
- [#147](https://github.com/trymarz/porousGasificationFoam/pull/147) refactor(pyrolysis): name the evolveRegion steps. Related: [#137](https://github.com/trymarz/porousGasificationFoam/issues/137), [#146](https://github.com/trymarz/porousGasificationFoam/pull/146). Commit [`4b21370`](https://github.com/trymarz/porousGasificationFoam/commit/4b213704003bc8c3f1803197cce8ad3fef74fa87).
- [#148](https://github.com/trymarz/porousGasificationFoam/pull/148) refactor(pyrolysis): move the solid energy into SolidEnergy. Related: [#137](https://github.com/trymarz/porousGasificationFoam/issues/137), [#147](https://github.com/trymarz/porousGasificationFoam/pull/147). Commit [`e56a430`](https://github.com/trymarz/porousGasificationFoam/commit/e56a430568aec6e01b20994a653820e620db93a5).
- [#149](https://github.com/trymarz/porousGasificationFoam/pull/149) refactor(pyrolysis): move the porosity recovery into PorosityRecovery. Related: [#137](https://github.com/trymarz/porousGasificationFoam/issues/137), [#148](https://github.com/trymarz/porousGasificationFoam/pull/148). Commit [`78a5b2e`](https://github.com/trymarz/porousGasificationFoam/commit/78a5b2e1e0876bc41bb85fe08be29a2d776b3911).
- [#150](https://github.com/trymarz/porousGasificationFoam/pull/150) refactor(pyrolysis): move the solid species transport into SolidSpeciesTransport. Related: [#137](https://github.com/trymarz/porousGasificationFoam/issues/137), [#149](https://github.com/trymarz/porousGasificationFoam/pull/149). Commit [`e2d3790`](https://github.com/trymarz/porousGasificationFoam/commit/e2d379012a3dd64c3fb15dbec029908990012c56).
- [#151](https://github.com/trymarz/porousGasificationFoam/pull/151) refactor(pyrolysis): rename SolidStateChecker to SolidDiagnostics and LambdaDotCoupling to DemCoupling. Related: [#137](https://github.com/trymarz/porousGasificationFoam/issues/137), [#139](https://github.com/trymarz/porousGasificationFoam/issues/139), [#150](https://github.com/trymarz/porousGasificationFoam/pull/150). Commit [`ec96f6e`](https://github.com/trymarz/porousGasificationFoam/commit/ec96f6eb3b2c1bd5c9c4ed41bafbd074b2a9c2c9).

**Tests**

- [#124](https://github.com/trymarz/porousGasificationFoam/pull/124) feat(regression): run cases from copies and add captureBaseline.sh. Solves [#120](https://github.com/trymarz/porousGasificationFoam/issues/120). Commit [`924ec58`](https://github.com/trymarz/porousGasificationFoam/commit/924ec58d75f3f9f938bfe489a35d624f69e32612).
- [#126](https://github.com/trymarz/porousGasificationFoam/pull/126) feat(regression): add tiers.conf and pgf-test with last-run records. Related: [#107](https://github.com/trymarz/porousGasificationFoam/pull/107), [#120](https://github.com/trymarz/porousGasificationFoam/issues/120). Commit [`4092956`](https://github.com/trymarz/porousGasificationFoam/commit/4092956589932acb205f0d3f40c2e4ca1a150faa).
- [#152](https://github.com/trymarz/porousGasificationFoam/pull/152) test(regression): drop MicroTGA-DEM_Us_UsInterp from the Yade suite. Solves [#117](https://github.com/trymarz/porousGasificationFoam/issues/117). Related: [#154](https://github.com/trymarz/porousGasificationFoam/pull/154), [#155](https://github.com/trymarz/porousGasificationFoam/pull/155). Commit [`4da6613`](https://github.com/trymarz/porousGasificationFoam/commit/4da661393326bdd45d453e5ebe91faa329489e1e).
- [#153](https://github.com/trymarz/porousGasificationFoam/pull/153) fix(regression): compare compound output rows instead of skipping them. Related: [#69](https://github.com/trymarz/porousGasificationFoam/issues/69), [#83](https://github.com/trymarz/porousGasificationFoam/pull/83), [#131](https://github.com/trymarz/porousGasificationFoam/pull/131). Commit [`6854d7f`](https://github.com/trymarz/porousGasificationFoam/commit/6854d7fe12cbbdfb4cfabd4b82174ec687ffa16c).
- [#154](https://github.com/trymarz/porousGasificationFoam/pull/154) test(dem): make the lambdaDot fixtures test real heating, and seed their packing. Solves [#139](https://github.com/trymarz/porousGasificationFoam/issues/139). Related: [#85](https://github.com/trymarz/porousGasificationFoam/issues/85), [#105](https://github.com/trymarz/porousGasificationFoam/issues/105), [#152](https://github.com/trymarz/porousGasificationFoam/pull/152). Commit [`26ec9be`](https://github.com/trymarz/porousGasificationFoam/commit/26ec9be21c7335b4a55d5626693b9128c747cad4).
- [#155](https://github.com/trymarz/porousGasificationFoam/pull/155) test(dem): restore AltInterp's lambdaAverage/lambdaMin baselines. Solves [#85](https://github.com/trymarz/porousGasificationFoam/issues/85). Related: [#139](https://github.com/trymarz/porousGasificationFoam/issues/139), [#152](https://github.com/trymarz/porousGasificationFoam/pull/152), [#154](https://github.com/trymarz/porousGasificationFoam/pull/154). Commit [`c4492bb`](https://github.com/trymarz/porousGasificationFoam/commit/c4492bbfb7d361ec642d0693bcf9a47f0f8ec03c).
- [#156](https://github.com/trymarz/porousGasificationFoam/pull/156) test(regression): cover run-state serialization. Related: [#83](https://github.com/trymarz/porousGasificationFoam/pull/83). Commit [`f07d6cf`](https://github.com/trymarz/porousGasificationFoam/commit/f07d6cf6d5c3c2610925d89a235ab86a3c1050e8).
- [#157](https://github.com/trymarz/porousGasificationFoam/pull/157) test(tutorials): add foamcli monitor configs and fix CleanAllCases.sh. Related: [#83](https://github.com/trymarz/porousGasificationFoam/pull/83). Commit [`7a94339`](https://github.com/trymarz/porousGasificationFoam/commit/7a943390c35f475522b93eb9cd6b42b5bd6931da).
- [#159](https://github.com/trymarz/porousGasificationFoam/pull/159) test(regression): split canonical/flow into 1-D darcy and forchheimer cases. Solves [#83](https://github.com/trymarz/porousGasificationFoam/pull/83). Related: [#157](https://github.com/trymarz/porousGasificationFoam/pull/157). Commit [`a5f3f1c`](https://github.com/trymarz/porousGasificationFoam/commit/a5f3f1c69efd3206cb74ba3b078d35e20687576c).
- [#161](https://github.com/trymarz/porousGasificationFoam/pull/161) fix(regression): run the dem tier on loopback MPI, one TMPDIR per DEM run. Related: [#152](https://github.com/trymarz/porousGasificationFoam/pull/152), [#154](https://github.com/trymarz/porousGasificationFoam/pull/154), [#155](https://github.com/trymarz/porousGasificationFoam/pull/155). Commit [`59e3dc9`](https://github.com/trymarz/porousGasificationFoam/commit/59e3dc9fdc8cf6a40f16659142375eec305f3499).

**Building and running**

- [#110](https://github.com/trymarz/porousGasificationFoam/pull/110) build: add Foam-Yade as a submodule and default YADE_TRUNK to it. Commit [`1c601c5`](https://github.com/trymarz/porousGasificationFoam/commit/1c601c51fa48f93aee76bf8987c4d1b17f864f2b).
- [#118](https://github.com/trymarz/porousGasificationFoam/pull/118) fix(solid): rename heatTransferModel to porousHeatTransferModel ([#76](https://github.com/trymarz/porousGasificationFoam/issues/76)). Solves [#76](https://github.com/trymarz/porousGasificationFoam/issues/76). Commit [`b1794f8`](https://github.com/trymarz/porousGasificationFoam/commit/b1794f8cf1c6baa119896e2a22dba0383e2ce5e9).
- Build: point Foam-Yade submodule at trymarz fork. Commit [`6f5bc25`](https://github.com/trymarz/porousGasificationFoam/commit/6f5bc25d3d448cf8088bd01c532a3bcc5c8cba6e).
- [#123](https://github.com/trymarz/porousGasificationFoam/pull/123) feat(build): add per-source-key build prefixes and pgf-env. Related: [#120](https://github.com/trymarz/porousGasificationFoam/issues/120). Commit [`b7cf52c`](https://github.com/trymarz/porousGasificationFoam/commit/b7cf52cda4872840a308fe6717be9c254e46f07c).
- [#129](https://github.com/trymarz/porousGasificationFoam/pull/129) feat(container): pin an OpenFOAM v2406 toolchain image and compare baselines on it. Related: [#106](https://github.com/trymarz/porousGasificationFoam/pull/106), [#120](https://github.com/trymarz/porousGasificationFoam/issues/120), [#121](https://github.com/trymarz/porousGasificationFoam/pull/121), [#122](https://github.com/trymarz/porousGasificationFoam/pull/122), [#125](https://github.com/trymarz/porousGasificationFoam/pull/125), [#130](https://github.com/trymarz/porousGasificationFoam/issues/130). Commit [`169e352`](https://github.com/trymarz/porousGasificationFoam/commit/169e3521385eba07fce6dceb3a1e1fbeca75559e).
- [#158](https://github.com/trymarz/porousGasificationFoam/pull/158) fix(build): keep a complete prefix's marker when a prerequisite check fails. Commit [`2439469`](https://github.com/trymarz/porousGasificationFoam/commit/2439469c1bdf475305ee268be8f265bb0637069f).

**Guides and tidying**

- [#112](https://github.com/trymarz/porousGasificationFoam/pull/112) docs: shrink README to a front page and restructure doc/ for new users. Solves [#111](https://github.com/trymarz/porousGasificationFoam/issues/111). Related: [#114](https://github.com/trymarz/porousGasificationFoam/issues/114). Commit [`07a9e9c`](https://github.com/trymarz/porousGasificationFoam/commit/07a9e9c077791db4ad7035803e6cd1001af31b58).
- [#119](https://github.com/trymarz/porousGasificationFoam/pull/119) chore: remove dead isGaussianInterp config from DEM tutorial scripts. Related: [#79](https://github.com/trymarz/porousGasificationFoam/issues/79), [#82](https://github.com/trymarz/porousGasificationFoam/pull/82). Commit [`3ac681e`](https://github.com/trymarz/porousGasificationFoam/commit/3ac681e76435d2e5db1c9fb004b0765a0d3194d0).

</details>

[← Back to the table of contents](README.md)
