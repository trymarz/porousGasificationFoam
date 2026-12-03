<div align="center">

<img src="doc/img/banner.svg" width="560" alt="An updraft gasifier coloured by temperature: the screw feeder, the packed bed and the gas velocity in each mesh cell"><br>
<img src="doc/img/banner-equations.svg" width="760" alt="The gas and solid transport equations PGF solves">

# porousGasificationFoam

**Advanced multiphase solver for generalized thermochemical conversion in porous media**

[![License: GPL v3](https://img.shields.io/badge/license-GPL%20v3-blue)](https://www.gnu.org/licenses/gpl-3.0)
[![OpenFOAM](https://img.shields.io/badge/OpenFOAM-v2606-green)](https://www.openfoam.com)
[![Paper](https://img.shields.io/badge/CPC-10.1016%2Fj.cpc.2022.108407-orange)](https://doi.org/10.1016/j.cpc.2022.108407)

Arbitrary chemistry · Dynamic porosity · Interphase heat and mass exchange<br>
Local thermal non-equilibrium · Compressible species transport · Generalized source terms

</div>

*porousGasificationFoam* (PGF) is an OpenFOAM solver for **thermochemical conversion in porous media**. Each cell holds gas and solid, in shares set by the porosity field. The gas flows through every cell with a cell-averaged (superficial) velocity; the solid slows it wherever the porosity is below 1.

The two phases exchange mass and energy through solid reactions, convection and radiation; momentum goes one way only, as the solid slows the gas. Both the homogeneous gas reactions and the heterogeneous solid reactions are defined per case. The solid can be stationary, move with a prescribed velocity, or be moved by the optional coupling to the DEM solver YADE, and it can be consumed until none is left in a cell. Materials, kinetics and porosity are case inputs, so the solver is geometry- and chemistry-agnostic. [Theory](doc/theory.md) describes the model in full.

Example application areas:

- Biomass pyrolysis, gasification, and combustion (the solver's origin)
- Wood fires and waste incineration
- Coffee bean roasting
- Peat smouldering
- Metal-foam manufacturing

…and other processes that share a reactive or transforming porous solid exchanging mass and heat with a gas. The name *porousGasificationFoam* reflects the solver's origins in biomass-to-syngas gasification (feedstock + air/O₂/steam/CO₂ → H₂/CO), not a limit on what it can model.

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

Run such copies, not the cases in `tutorials/`; [Your own case](doc/case-guide.md) explains why, and how to rerun one.

## Where to go next

The documentation comes in four kinds. The [table of contents](doc/README.md) lists every page.

<div class="grid cards" markdown>

- **Getting started**

    ---

    From an empty machine to your own case: [installing](doc/install.md), [tutorials](doc/tutorials.md), [your own case](doc/case-guide.md).

- **How-to guides**

    ---

    One task each: [DEM coupling](doc/install-dem.md), [ParaView](doc/paraview.md), [a server](doc/containers.md), [uninstalling](doc/uninstall.md).

- **Reference**

    ---

    Every input file, key and command: [case reference](doc/case-reference.md), [pgf reference](doc/pgf-reference.md).

- **Explanation**

    ---

    The physics and how the code carries it out: [theory](doc/theory.md), [reaction energy](doc/theory-reaction-energy.md), [DEM coupling](doc/theory-DEM.md), [code map](doc/code-map.md).

</div>

To change the code, start with [Contributing](CONTRIBUTING.md).

## About the project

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
