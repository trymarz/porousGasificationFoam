# 2021 to 2025

This page tells in plain words how PGF began, from 2021 to 2025. Read it to follow the work without reading code; every number links to the commit behind it.

In short, the first version appeared in March 2021, it was corrected and extended until a paper about it was submitted again in February 2022, and in 2025 it moved to a newer OpenFOAM. At that time work was saved directly, without pull requests, in 29 commits.

![Four topics and the number of commits per half year, on one time line](img/changelog/2021-to-2025/timeline.svg)

## The first version

*March 2021*

The first version arrived complete, with a manual and examples of wood samples heated in a laboratory (commit [`c2e1604`](https://github.com/trymarz/porousGasificationFoam/commit/c2e16043eaa809c3e0402fb2a43e9fc56bb3f783)).

Its idea is still the same today. A bed of wood is divided into small cells, and each cell holds some solid and some gas. In every step the program works out how much of the solid turns into gas, and how much heat passes between the two.

<div class="panels">

![A bed](img/changelog/2021-to-2025/model-1.svg)
![Many cells](img/changelog/2021-to-2025/model-2.svg)
![One cell](img/changelog/2021-to-2025/model-3.svg)

*The idea of PGF: a bed is divided into cells, and every cell holds solid and gas that exchange material and heat. A sketch*

</div>

## Reactions corrected

*December 2021 to February 2022*

Hot char burns only as fast as oxygen can reach it. Most of the work of this winter went into this limit (commits [`c9b44db`](https://github.com/trymarz/porousGasificationFoam/commit/c9b44db61eef0c6d8865bc42e067effe96f91d27), [`e31119b`](https://github.com/trymarz/porousGasificationFoam/commit/e31119b3cd4093ab0fe10b7c8deabb4aac92b943), [`362cdf7`](https://github.com/trymarz/porousGasificationFoam/commit/362cdf74e74854a631b4702c75b4632838e01294)), and into the calculation that lets fast reactions run in larger steps (commits [`569409c`](https://github.com/trymarz/porousGasificationFoam/commit/569409c8c615092184cbb53f7d30ba0aba8c1fd7), [`48ce5b6`](https://github.com/trymarz/porousGasificationFoam/commit/48ce5b64e8a289b08007d10d83a03db2c049c410)).

<div class="panels">

![Cooler: the reaction decides](img/changelog/2021-to-2025/oxygen-1.svg)
![Hot: the supply decides](img/changelog/2021-to-2025/oxygen-2.svg)

*Cool char burns at the speed of the reaction itself; hot char has to wait for oxygen. A sketch*

</div>

The flow was improved too: gravity (commit [`51fa6a8`](https://github.com/trymarz/porousGasificationFoam/commit/51fa6a8328b964f649bed1b5934352fcb28254c8)), and the resistance of the bed to fast gas (commit [`bb5a174`](https://github.com/trymarz/porousGasificationFoam/commit/bb5a17486abc03b2054fc5644a675a36ea619a99)).

## The published version

*November 2021 to February 2022*

These changes were made while a [scientific paper about PGF](https://doi.org/10.1016/j.cpc.2022.108407) was under review. It was published in 2022. The version sent with it had three more examples: a gasifier, a flat plate and the pressure drop across a bed of wood (commit [`af11a3e`](https://github.com/trymarz/porousGasificationFoam/commit/af11a3e36708244539e86104526ddf7c527b6ca5)).

## A newer OpenFOAM

*March to June 2025*

PGF is built on a toolbox for flow calculations. It began with one branch of that toolbox, foam-extend 4.1, and moved to another, OpenFOAM v2406 (commit [`0e05447`](https://github.com/trymarz/porousGasificationFoam/commit/0e054478cf3039158fd710efa07a6b66275c8a05)). In June, a mix-up between the gases that leave the solid was corrected (commit [`c4ab012`](https://github.com/trymarz/porousGasificationFoam/commit/c4ab0129af2890ccdd21ae97d4400f15377aaa30)).

## All commits

The people behind this work are listed under [Contributors](../README.md#contributors).

<details>
<summary>All 29 commits</summary>

**The first version**

- Initial commit. Commit [`e19f796`](https://github.com/trymarz/porousGasificationFoam/commit/e19f796c6de8ebd32b6fb6d3437914d382145b3a).
- Initial push. Commit [`c2e1604`](https://github.com/trymarz/porousGasificationFoam/commit/c2e16043eaa809c3e0402fb2a43e9fc56bb3f783).

**Reactions**

- Jacobian corrections. Commit [`569409c`](https://github.com/trymarz/porousGasificationFoam/commit/569409c8c615092184cbb53f7d30ba0aba8c1fd7).
- Jacobian fix. Commit [`48ce5b6`](https://github.com/trymarz/porousGasificationFoam/commit/48ce5b64e8a289b08007d10d83a03db2c049c410).
- Jacobian fix. Commit [`d8eb729`](https://github.com/trymarz/porousGasificationFoam/commit/d8eb729275569ed7569732a095e914f9b26cf3fc).
- Another DLR fix. Commit [`c9b44db`](https://github.com/trymarz/porousGasificationFoam/commit/c9b44db61eef0c6d8865bc42e067effe96f91d27).
- Another DLR fix. Commit [`b12012e`](https://github.com/trymarz/porousGasificationFoam/commit/b12012e2c595eed6f43a6875c99b03631998f55c).
- Another fix. Commit [`c1b51a7`](https://github.com/trymarz/porousGasificationFoam/commit/c1b51a789262b0c167b11f502b515b5ce73e0374).
- Fix of diffusion limmited reactions. Commit [`e31119b`](https://github.com/trymarz/porousGasificationFoam/commit/e31119b3cd4093ab0fe10b7c8deabb4aac92b943).
- Changes in diffusion limmited reactions. Commit [`362cdf7`](https://github.com/trymarz/porousGasificationFoam/commit/362cdf74e74854a631b4702c75b4632838e01294).
- Changes in pipeST.C. Commit [`e23c4bb`](https://github.com/trymarz/porousGasificationFoam/commit/e23c4bb592850f2b1974619b4375f586c83d07b5).
- 0 to VSMALL. Commit [`15c899c`](https://github.com/trymarz/porousGasificationFoam/commit/15c899c1b3fb619dd68c7b0ffb2ab7dc233038a2).
- Indexing correction i to j Srho(i) at volPyrolysis.H. Commit [`c4ab012`](https://github.com/trymarz/porousGasificationFoam/commit/c4ab0129af2890ccdd21ae97d4400f15377aaa30).

**Flow and heat**

- Gravity treatment. Commit [`51fa6a8`](https://github.com/trymarz/porousGasificationFoam/commit/51fa6a8328b964f649bed1b5934352fcb28254c8).
- Corr in volPyrolysis.C. Commit [`9307670`](https://github.com/trymarz/porousGasificationFoam/commit/93076702b24f3d9016de98acaa02c733ca46be00).
- pU adjust. Commit [`16eb2f3`](https://github.com/trymarz/porousGasificationFoam/commit/16eb2f3bb9fc876766506df89da6462d12281138).
- Porous resistance forchheimer coefficient. Commit [`bb5a174`](https://github.com/trymarz/porousGasificationFoam/commit/bb5a17486abc03b2054fc5644a675a36ea619a99).
- Symmetries corrected. Commit [`9f7f68c`](https://github.com/trymarz/porousGasificationFoam/commit/9f7f68c7761915ecfc8fb494cd826c488b3b1710).

**Paper and manual**

- README. Commit [`6d0b2b5`](https://github.com/trymarz/porousGasificationFoam/commit/6d0b2b58c42f69f0ec32a223067edebd5677e61e).
- Updates in review p1. Commit [`cc97bcd`](https://github.com/trymarz/porousGasificationFoam/commit/cc97bcde472fb5e5ad5280685295e77d710080bc).
- Updates in review p1. Commit [`3487ffc`](https://github.com/trymarz/porousGasificationFoam/commit/3487ffc0880c25cf1b8d4659c6a1055025b5adfc).
- Readme corr. Commit [`ff41ec8`](https://github.com/trymarz/porousGasificationFoam/commit/ff41ec83f95a862355998cc05036c6286dac9996).
- README. Commit [`43439de`](https://github.com/trymarz/porousGasificationFoam/commit/43439ded9d3a604ca15ea37845cef1f22df48540).
- Manual. Commit [`ef6daf6`](https://github.com/trymarz/porousGasificationFoam/commit/ef6daf63f3bfae18230ac43490a2390905538e06).
- Review submission. Commit [`af11a3e`](https://github.com/trymarz/porousGasificationFoam/commit/af11a3e36708244539e86104526ddf7c527b6ca5).
- Submission review. Commit [`2a29c0d`](https://github.com/trymarz/porousGasificationFoam/commit/2a29c0d6b392d3f5ee9a82064a3eb717f0b93791).
- Delete old README. Commit [`35003ab`](https://github.com/trymarz/porousGasificationFoam/commit/35003abb3512708254cc06f164aa13a9bef3dbaf).

**Newer OpenFOAM**

- Update to 2406. Commit [`0e05447`](https://github.com/trymarz/porousGasificationFoam/commit/0e054478cf3039158fd710efa07a6b66275c8a05).
- Merge two copies of the main branch. Commit [`a9da3e5`](https://github.com/trymarz/porousGasificationFoam/commit/a9da3e5ea848cdd614f17dab50f8702b46754dea).

</details>

[← Back to the table of contents](README.md)
