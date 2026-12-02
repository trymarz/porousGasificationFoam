<div align="center">

<img src="doc/img/banner.svg" width="800" alt="An updraft gasifier coloured by temperature, beside the gas and solid transport equations PGF solves">

# porousGasificationFoam

**Advanced multiphase solver for generalized thermochemical conversion in porous media**

[![License: GPL v3](https://img.shields.io/badge/license-GPL%20v3-blue)](https://www.gnu.org/licenses/gpl-3.0)
[![OpenFOAM](https://img.shields.io/badge/OpenFOAM-v2606-green)](https://www.openfoam.com)
[![Paper](https://img.shields.io/badge/CPC-10.1016%2Fj.cpc.2022.108407-orange)](https://doi.org/10.1016/j.cpc.2022.108407)

Arbitrary chemistry · Dynamic porosity · Interphase heat and mass exchange<br>
Local thermal non-equilibrium · Compressible species transport · Generalized source terms

</div>

*porousGasificationFoam* (PGF) is an OpenFOAM solver for **thermochemical conversion in porous media**. Each cell holds gas and solid, in shares set by the porosity field. The gas flows through every cell with a cell-averaged (superficial) velocity; the solid slows it wherever the porosity is below 1.

The two phases exchange mass and energy. Solid reactions turn solid and gas reactants into solid and gas products, and release or absorb heat; the phases also exchange heat by convection, and radiation reaches both. Momentum goes one way only: the solid slows the gas through the Darcy–Forchheimer resistance. Both the homogeneous gas reactions and the heterogeneous solid reactions, which may have solid and gas species on either side, are defined per case; with no heterogeneous reactions defined, no mass passes between the phases. The solid can be stationary or move with the solid velocity field, and it can be consumed until none is left in a cell.

PGF solves its transport equations with the Finite Volume Method (OpenFOAM). The one field it does not solve for is the *solid velocity*: it is prescribed in `0/Us`, or, with the optional coupling to the Discrete Element Method (DEM) solver YADE, taken from the DEM bodies YADE moves. In return PGF tells each DEM body how its length scale (e.g. for a sphere, its radius) changes as the solid reacts, so the bodies change shape or rearrange. [DEM coupling](doc/theory-DEM.md) explains the coupling and the reasons behind it.

Solid material properties, the initial porosity distribution, reaction kinetics and many other parameters are user inputs, so the solver is geometry- and chemistry-agnostic.

Example application areas:

- Biomass pyrolysis, gasification, and combustion (the solver's origin)
- Wood fires and waste incineration
- Coffee bean roasting
- Peat smouldering
- Metal-foam manufacturing

…and other processes that share a reactive or transforming porous solid exchanging mass and heat with a gas. The name *porousGasificationFoam* reflects the solver's origins in biomass-to-syngas gasification (feedstock + air/O₂/steam/CO₂ → H₂/CO), not a limit on what it can model.

The banner above shows the equations PGF solves for the gas and the solid in short form; the equations as solved are in [Theory](doc/theory.md#equations).

PGF targets **OpenFOAM v2606** and is licensed under **GPL v3**.

## Quick start

You need OpenFOAM v2606, installed and sourceable. To install it and PGF on a clean Debian or Ubuntu machine, with the optional DEM coupling, follow [doc/install.md](doc/install.md); the steps below are its short form.

PGF comes with `pgf`, a command-line tool that finds OpenFOAM, builds the solver, runs and views cases and runs the tests, each in a clean OpenFOAM environment. `pgf help` lists its commands; [doc/pgf.md](doc/pgf.md) covers it in full.

**1. Get PGF and set up pgf.**

```bash
git clone https://github.com/trymarz/porousGasificationFoam.git
cd porousGasificationFoam
./pgf setup --yes
```

`pgf setup` looks for your OpenFOAM installation (and yade, needed only for the optional DEM coupling), saves where they are in `~/.config/pgf/env.conf`, and links `~/.local/bin/pgf` to this checkout's `pgf`, with Tab completion. `--yes` takes what it finds without asking. From now on `pgf` works in any directory.

**2. Build the solver.**

```bash
pgf build
```

`pgf build` builds the libraries and the solver into a build of their own: about 1.5 min the first time, and reused as long as the sources don't change. `./Allwmake` is the same (a wrapper around `pgf build`).

**3. Copy a tutorial** out of the repository:

```bash
pgf copy charOnlyMoveCases/serial
```

**4. Run it and look at the results** in ParaView. `pgf copy` prints where the copy went; for a checkout on `main` it is:

```bash
cd ~/OpenFOAM/$USER-v2606/run/main/charOnlyMoveCases/serial
pgf run .
pgf view .
```

`pgf run` copies `0.orig` to `0`, runs `blockMesh`, `setFields` and the solver, and records the run; `pgf view` opens the results in ParaView.

Run such copies, not the cases in `tutorials/`. A copy records the checkout it came from, and `pgf run` uses the build of that checkout's current sources, whichever checkout `pgf` on your `PATH` points to. If you edited those sources since the last build, `pgf run` stops and says so; `pgf run --build .` builds first. To rerun a case, clean it first with `pgf run . Allclean`. `pgf status` lists your copies and settings.

## Next steps

**To run more cases**, try the [tutorials](doc/tutorials.md) (`pgf copy --list` lists them) and look at the results in [ParaView](doc/paraview.md). When you are ready to build your own case, the [case guide](doc/case-guide.md#your-first-case) walks you through it.

**To see a full reactive-flow demo**, copy the fixed-bed gasifier with `pgf copy gasifier`. It runs for hours on 4 MPI ranks.

**To couple PGF to DEM (YADE)**, read the idea in [DEM coupling](doc/theory-DEM.md) first. Then follow [install step 3](doc/install.md#3-dem-coupling-optional): it builds YADE from trymarz/yade-pgf at the pinned commit, then runs `pgf build --yade`, `pgf doctor --yade` and `pgf copy MicroTGA-DEM_lambdaDotOff`. The [case guide](doc/case-guide.md#setting-up-a-dem-case) shows how to set up your own DEM case, and [DEM exchange](doc/dem-exchange.md) how the two codes talk.

**To understand the physics**, read the [theory](doc/theory.md), then the [code map](doc/code-map.md), which shows where each piece lives in the source.

**To change the code**, read [Contributing](CONTRIBUTING.md), [the build system](doc/build.md) and [regression testing](doc/regression-testing.md).

## Table of contents

The rest of the documentation is in the [table of contents](doc/README.md).

## About the project

### Repository layout

```
porousGasificationFoam/    main solver source (time loop, equations)
porousGasificationMedia/   libraries (pyrolysis, chemistry, radiation, DEM)
tutorials/cases/           tutorial cases
utilities/                 helper scripts (pgf internals, Python tools, compile_commands)
utilities/pgf/             pgf's parts: build driver, test tiers, settings, registry
applications/test/         regression framework, tooling tests, test tiers (tiers.conf)
applications/utilities/    pgfView, the ParaView viewer behind pgf view
thermoData/                solid thermophysical data for cases
submodules/                yade-pgf and PgfDemBridge, for DEM builds
container/                 toolchain container recipe
pgf                        the pgf command: settings, builds, runs, tests (pgf help)
Allwmake                   build everything except DEM, via pgf build
Allwclean                  clean the in-tree build cache of every target; builds stay (pgf gc removes them)
doc/                       documentation and Doxygen source
```

### Older versions

These earlier lines of PGF are no longer developed:

- OpenFOAM 8: [btuznik/porousGasificationFoam](https://github.com/btuznik/porousGasificationFoam), no longer maintained.
- foam-extend 4.1: [pjzuk/porousGasificationFoam](https://github.com/pjzuk/porousGasificationFoam), no longer maintained.
- OpenFOAM v2406: frozen at tag `v2406-final` and branch `maint/of2406`, with the legacy `foamYade` coupler and trymarz/Foam-Yade branch `legacy-2406`.

### Citation

If you use this solver, please cite:

> Żuk, P. J., Tużnik, B., Rymarz, T., Kwiatkowski, K., Dudyński, M., Galeazzo, F. C., & Krieger Filho, G. C. (2022). OpenFOAM solver for thermal and chemical conversion in porous media. *Computer Physics Communications*, 278, 108407.

### Contributors

Paweł Jan Żuk, Bartosz Tużnik, Tadeusz Rymarz, Ali Ebrahimi Pure, Kamil Kwiatkowski, Marek Dudyński, Flavio C. C. Galeazzo, Guenther C. Krieger Filho, Filip Mróz (foam-extend-4.1 to v2406 port)

*AI coding agents: see [AGENTS.md](AGENTS.md).*
