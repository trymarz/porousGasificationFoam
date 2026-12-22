# February to September 2026

This page tells in plain words what changed in PGF from February to September 2026. Read it to follow the work without reading code; every number links to the change or issue behind it.

In short, the solid learned to move, PGF was joined to a program that follows separate pieces of wood, and the first automatic comparisons were set up. There were 31 changes.

![Four topics and the number of merged changes per month, on one time line](img/changelog/2026-02-to-09/timeline.svg)

## The solid can move

*February to September*

Until then the solid stayed where it was and could only be used up. Since February it can also move, for example when a bed of wood sinks (commit [`fea1bb0`](https://github.com/trymarz/porousGasificationFoam/commit/fea1bb0828c9facf8f2cc5c4ddef378edeaedff4)).

<div class="panels">

![Before: it stays in place](img/changelog/2026-02-to-09/moving-solid-1.svg)
![Now: it can also move](img/changelog/2026-02-to-09/moving-solid-2.svg)

*Before, the solid stayed in place and could only become thinner; now it can also move through the reactor. A sketch*

</div>

Moving it correctly took several steps:

- **Solid crosses between computer cores.** A large case is shared among several cores. Runs used to crash when the solid reached the border between two of them ([#19](https://github.com/trymarz/porousGasificationFoam/pull/19)).
- **No material from nothing.** In a simple test, moving the solid added about 15 % to it. Now the amount stays the same ([#24](https://github.com/trymarz/porousGasificationFoam/pull/24)).
- **Solid that flows in is kept.** Nearly empty places were cleared even while new solid was arriving ([#31](https://github.com/trymarz/porousGasificationFoam/pull/31)).
- **Open space has a limit.** The share of open space in one place reached about 6, although 1 already means completely empty. The program kept the solid and the open space as two separate records, and they drifted apart. Now one is worked out from the other, and a run stops if the solid reaches an impossible state ([#40](https://github.com/trymarz/porousGasificationFoam/pull/40)).

<div class="panels">

![Material from nothing](img/changelog/2026-02-to-09/solid-books-1.svg)
![More than empty](img/changelog/2026-02-to-09/solid-books-2.svg)

*Two mistakes found with small cases: moving the solid added about 15 % of material, and the share of open space reached about 6 where only 0 to 1 is possible*

</div>

## Separate pieces of wood

*March to September*

In March, PGF was joined to YADE, a program that follows every piece of wood as it falls and settles (commit [`a52c963`](https://github.com/trymarz/porousGasificationFoam/commit/a52c963ee70802f8c9e14b5d365b6ae34dfbba05)). YADE says how the pieces move, and PGF moves the solid in the same way.

In April an update switched this link off without any message: the runs finished, but PGF saw pieces that never moved. It was found and repaired on 1 June, with a test that would catch it again ([#17](https://github.com/trymarz/porousGasificationFoam/pull/17)).

Two more steps followed. The speed of the pieces is now also filled in between them, where YADE gives no value ([#28](https://github.com/trymarz/porousGasificationFoam/pull/28)). And the pieces can shrink while they turn into gas, not only change with temperature ([#43](https://github.com/trymarz/porousGasificationFoam/pull/43)).

<div class="panels">

![Until 1 June](img/changelog/2026-02-to-09/pieces-1.svg)
![Since 1 June](img/changelog/2026-02-to-09/pieces-2.svg)
![Since 8 September](img/changelog/2026-02-to-09/pieces-3.svg)

*First PGF did not see the pieces move, then it followed them, and since September the pieces can shrink as they react. A sketch*

</div>

## The first tests

*May to August*

In May came the first cases whose results are stored and compared after every change ([#10](https://github.com/trymarz/porousGasificationFoam/pull/10), [#16](https://github.com/trymarz/porousGasificationFoam/pull/16)). By August there were 21 ([#32](https://github.com/trymarz/porousGasificationFoam/pull/32)).

The comparison itself was also put right. If the stored result was missing, a case was skipped and the whole set still counted as passed. Now this counts as a failure ([#32](https://github.com/trymarz/porousGasificationFoam/pull/32)). Several cases can also run at the same time ([#34](https://github.com/trymarz/porousGasificationFoam/pull/34)).

<div class="panels">

![Number of test cases](img/changelog/2026-02-to-09/first-tests-1.svg)
![A missing stored result](img/changelog/2026-02-to-09/first-tests-2.svg)

*The number of test cases grew from 3 to 21, and a missing stored result is no longer accepted*

</div>

## Easier to build

*April to September*

PGF can be built without YADE, which most cases do not need ([#9](https://github.com/trymarz/porousGasificationFoam/pull/9)). It is now built where it was downloaded instead of in a second copy, where old files could stay behind ([#41](https://github.com/trymarz/porousGasificationFoam/pull/41)). The manual became a guide that is easier to keep up to date ([#10](https://github.com/trymarz/porousGasificationFoam/pull/10)).

## All changes

<details>
<summary>All 31 changes, with their issues and commits</summary>

**The moving solid**

- [#3](https://github.com/trymarz/porousGasificationFoam/pull/3) zuk pull request of initial sketch for dragging porous media. Commit [`41400b9`](https://github.com/trymarz/porousGasificationFoam/commit/41400b977671f4bbbd4fb377225698d4bc929f12).
- [#4](https://github.com/trymarz/porousGasificationFoam/pull/4) Revert "zuk pull request of initial sketch for dragging porous media. ([#3](https://github.com/trymarz/porousGasificationFoam/pull/3))". Related: [#3](https://github.com/trymarz/porousGasificationFoam/pull/3). Commit [`9ae2b92`](https://github.com/trymarz/porousGasificationFoam/commit/9ae2b92b0ba8ba0e93bdf0a2903ff74189f66fea).
- Merge "zuk"  branch into main. Commit [`fea1bb0`](https://github.com/trymarz/porousGasificationFoam/commit/fea1bb0828c9facf8f2cc5c4ddef378edeaedff4).
- [#19](https://github.com/trymarz/porousGasificationFoam/pull/19) Fix/moving between subdomains boundaries. Commit [`0fdd688`](https://github.com/trymarz/porousGasificationFoam/commit/0fdd688ae4d96902a700235faa8c81a3d5031073).
- [#25](https://github.com/trymarz/porousGasificationFoam/pull/25) refactor(pyrolysis): reformulate solid energy equation and remove unused constructor part 1. Commit [`01564c0`](https://github.com/trymarz/porousGasificationFoam/commit/01564c09927f8aa0986011ac8ec4002ae63c7c18).
- [#24](https://github.com/trymarz/porousGasificationFoam/pull/24) feat(pyrolysis): mass-conserving solid species transport via Ym [kg/m3]. Related: [#25](https://github.com/trymarz/porousGasificationFoam/pull/25). Commit [`0beceb1`](https://github.com/trymarz/porousGasificationFoam/commit/0beceb10102dd63e48391f4b69d0690179811fb5).
- [#27](https://github.com/trymarz/porousGasificationFoam/pull/27) refactor(pyrolysis): restructure volPyrolysis constructors and energy equation. Commit [`a8a155d`](https://github.com/trymarz/porousGasificationFoam/commit/a8a155d6a3562b19d8f0af33b8a34d117af7b91e).
- [#31](https://github.com/trymarz/porousGasificationFoam/pull/31) fix(pyrolysis): protect solid inflow during porosity flips. Commit [`4073e55`](https://github.com/trymarz/porousGasificationFoam/commit/4073e55f717d6d564038c2c5a705c34c31765272).
- [#26](https://github.com/trymarz/porousGasificationFoam/pull/26) fix(chemistry): guard solid energy updates against vanishing heat capacity. Commit [`b73ffda`](https://github.com/trymarz/porousGasificationFoam/commit/b73ffda7e5c4302d63d83662e82f2637d510e9e3).
- [#36](https://github.com/trymarz/porousGasificationFoam/pull/36) fix(volPyrolysis): correct BC for solidH and whereIs initialization in constructor volPyrolysis.C. Commit [`1969061`](https://github.com/trymarz/porousGasificationFoam/commit/1969061da4b908ea78c55a0042755b27743b2fbd).
- [#37](https://github.com/trymarz/porousGasificationFoam/pull/37) hotfix(volPyrolysis): correct whereIs-whereIsNot initializer in const…. Commit [`2d683ba`](https://github.com/trymarz/porousGasificationFoam/commit/2d683ba580c9e936d783cc0a48e5a73155ff6b07).
- [#38](https://github.com/trymarz/porousGasificationFoam/pull/38) fix(volPyrolysis): reorder BC initialization for solidH and porosity solution before Ts recalculation. Commit [`b2f170a`](https://github.com/trymarz/porousGasificationFoam/commit/b2f170a652653fc2eaf8ff45a505315a6ca9e3ca).
- Feat(volPyrolysis): update fvScalarMatrix porosityEqn to move solid part. Commit [`23aecda`](https://github.com/trymarz/porousGasificationFoam/commit/23aecdae41711f858cea6d1ba51a228dab5b0445).
- [#40](https://github.com/trymarz/porousGasificationFoam/pull/40) fix(volPyrolysis): derive porosity from the solid mass and hold it above a floor. Commit [`41a15eb`](https://github.com/trymarz/porousGasificationFoam/commit/41a15eb423e80c1881c8179a1672b827d8844acb).

**Pieces of wood**

- Merge PGF-DEM into main. Commit [`a52c963`](https://github.com/trymarz/porousGasificationFoam/commit/a52c963ee70802f8c9e14b5d365b6ae34dfbba05).
- [#8](https://github.com/trymarz/porousGasificationFoam/pull/8) Add yadeDEM module on/off runtime switch. Refactor and fix tutorials. Commit [`54c980a`](https://github.com/trymarz/porousGasificationFoam/commit/54c980a9d1ddd8c5c34473dda6d19d5742a7e383).
- Fix: update paths in options with missing /. Commit [`74b1415`](https://github.com/trymarz/porousGasificationFoam/commit/74b1415533dd09490e3f59be86e364b35c389b89).
- [#17](https://github.com/trymarz/porousGasificationFoam/pull/17) fix(yade): restore DEM coupling silently broken since WITH_YADE was added to the solver. Commit [`99a64d4`](https://github.com/trymarz/porousGasificationFoam/commit/99a64d45d73edef9add9d4a713edcd8471f85a69).
- [#28](https://github.com/trymarz/porousGasificationFoam/pull/28) DEM update & Us interpolation models. Commit [`bd87749`](https://github.com/trymarz/porousGasificationFoam/commit/bd877494d0193f5b6d3fc084920b322a4e858453).
- [#35](https://github.com/trymarz/porousGasificationFoam/pull/35) feat(DEM): replay PR ([#33](https://github.com/trymarz/porousGasificationFoam/pull/33)) - add runtime-selected lambdaDot models and criticalPorosity gating. Related: [#33](https://github.com/trymarz/porousGasificationFoam/pull/33). Commit [`6322db3`](https://github.com/trymarz/porousGasificationFoam/commit/6322db3ac9afa2abccdac225df5edd6e562f1564).
- [#43](https://github.com/trymarz/porousGasificationFoam/pull/43) feat(DEM): add chemistry-coupled lambdaDot model and real integrated lambda in YADE. Related: [#84](https://github.com/trymarz/porousGasificationFoam/issues/84), [#85](https://github.com/trymarz/porousGasificationFoam/issues/85). Commit [`a67d147`](https://github.com/trymarz/porousGasificationFoam/commit/a67d147fa4822f19ccb453363eca879c57dd155c).

**Tests and examples**

- [#10](https://github.com/trymarz/porousGasificationFoam/pull/10) Add regression test framework + rewrite docs (README + AGENTS.md). Commit [`e896e1b`](https://github.com/trymarz/porousGasificationFoam/commit/e896e1b5662ba3c82f137da0025b446659f4ff49).
- [#16](https://github.com/trymarz/porousGasificationFoam/pull/16) test: add charOnlyMoveSerial regression test suite. Commit [`6e232b8`](https://github.com/trymarz/porousGasificationFoam/commit/6e232b8fbb7fcff4e0a486b9d9fc90bed7c22bd9).
- [#18](https://github.com/trymarz/porousGasificationFoam/pull/18) refactor(tutorials): convert all cases to RunFunctions + foamcli monitor configs. Commit [`77720a2`](https://github.com/trymarz/porousGasificationFoam/commit/77720a26e416eb5bab2e796643ad8ccdeb0df03d).
- [#20](https://github.com/trymarz/porousGasificationFoam/pull/20) tutorials: foamcli monitor configs + charOnlyMove consolidation + regression baseline recapture. Related: [#19](https://github.com/trymarz/porousGasificationFoam/pull/19). Commit [`1cd506a`](https://github.com/trymarz/porousGasificationFoam/commit/1cd506afe95fddeb1abd49835f032565d6c6d93d).
- [#32](https://github.com/trymarz/porousGasificationFoam/pull/32) test(regression): close false-green paths and grow the suite to 21 cases. Commit [`23451bd`](https://github.com/trymarz/porousGasificationFoam/commit/23451bd0e1bbf74d729eb3e0ea1b3821e2b8484c).
- [#34](https://github.com/trymarz/porousGasificationFoam/pull/34) test(regression): add --jobs, machine-readable listing and structured run state. Commit [`4d4e4ec`](https://github.com/trymarz/porousGasificationFoam/commit/4d4e4ec8f6b46864294d3f9b5b324c396da7775f).

**Building and guides**

- [#9](https://github.com/trymarz/porousGasificationFoam/pull/9) Make yade compilation optional. Update tutorials and utilities scripts. Commit [`1dffa0e`](https://github.com/trymarz/porousGasificationFoam/commit/1dffa0e5820bf154b0ef2a79e51fd760cb1c856a).
- [#11](https://github.com/trymarz/porousGasificationFoam/pull/11) chore: README rework, clang-format, dev workflow, docs strategy. Related: [#10](https://github.com/trymarz/porousGasificationFoam/pull/10). Commit [`51bd33b`](https://github.com/trymarz/porousGasificationFoam/commit/51bd33b69fbe82c32b48bb7bbcd4ccd1e0d97a83).
- [#12](https://github.com/trymarz/porousGasificationFoam/pull/12) chore(AGENTS): drop dev-status section, refresh README pointers. Related: [#11](https://github.com/trymarz/porousGasificationFoam/pull/11). Commit [`543774a`](https://github.com/trymarz/porousGasificationFoam/commit/543774a50f203b9977c20c125650a67a15fe0972).
- [#41](https://github.com/trymarz/porousGasificationFoam/pull/41) chore(build): build in place with native OpenFOAM wmake, drop the source mirror. Commit [`f452dda`](https://github.com/trymarz/porousGasificationFoam/commit/f452dda6981881a83c75f19120851bc159ff5a9c).

</details>

[← Back to the table of contents](README.md)
