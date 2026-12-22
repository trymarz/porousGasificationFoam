# Your own case

A PGF case is a normal OpenFOAM case plus extra files for the solid and its chemistry. This page walks you through your first case, then a DEM case and a case kept outside the tree, and points to [tips](case-tips.md) on what is easy to get wrong. Every key is explained in the [case reference](case-reference.md); the cases to start from are in [tutorials](tutorials.md).

## Your first case

The easiest start is `tutorials/cases/canonical/pyrolysis`: one solid (`wood`), one reaction (`wood = targas`) and an 8×5×5 box of cells. It simulates 0.5 s and finishes in seconds. Copy it, run it once as it is, then change it step by step.

```bash
pgf copy canonical/pyrolysis myCase     # prints the copy's path
pgf run <the copy>
pgf view <the copy>                      # look at the results in ParaView
```

The copy lands in `$PGF_CASE_ROOT/<branch>/myCase`, by default `~/OpenFOAM/<user>-v2606/run/<branch>/myCase`. `pgf copy` also copies the files the case shares with its [family](tutorials.md#case-families). Its `Allrun` restores `0/` from `0.orig/`, runs `blockMesh`, then the solver, which writes `log.porousGasificationFoam`.

*Run copies, not the cases in `tutorials/`.* A copy records the checkout it came from, and `pgf run` uses the build of that checkout's current sources, whichever checkout `pgf` on your `PATH` points to. If you edited those sources since the last build, `pgf run` stops and says so; `pgf run --build <the copy>` builds first. To rerun a case, clean it first with `pgf run <the copy> Allclean`. `pgf status` lists your copies and settings.

Then make the case your own. A PGF case has the usual OpenFOAM folders; the files marked *PGF* are the ones a plain OpenFOAM case does not have:

```text
myCase/
├── 0.orig/                          initial fields
│   ├── T, U, p                      gas temperature, velocity, pressure
│   ├── Ts, porosityF, Df            PGF: solid temperature, porosity, Darcy resistance
│   ├── Ywood                        PGF: one Y<name> per solid component
│   └── targas, N2, Ydefault         gas species
├── constant/
│   ├── solidThermophysicalProperties   PGF: the solid components
│   ├── chemistryProperties             gas species and solid reactions
│   ├── pyrolysisProperties             PGF: solid model and its regimes
│   ├── heatTransferProperties          PGF: gas-solid heat exchange
│   ├── radiationProperties
│   └── thermo.compressibleGas          gas thermodynamics
└── system/                          mesh, time, schemes, solvers
```

These are the files you will edit, in the order you will usually need them:

| What | File | Details |
|---|---|---|
| Mesh | `system/blockMeshDict` | |
| Initial fields | `0.orig/` | [required fields](case-fields.md#required-initial-fields); a partial bed: [porosity](case-tips.md#biomass-distribution-initial-porosityf) |
| Solid components | `constant/solidThermophysicalProperties` | [skeletal density](case-tips.md#solid-thermophysical-properties-skeletal-density-not-bulk) |
| Gas species, solid reactions | `constant/chemistryProperties` | [reference](case-solid.md#constantchemistryproperties) |
| Gas thermodynamics | `constant/thermo.compressibleGas` | [no JANAF data?](case-tips.md#gas-species-without-janaf-data) |

In `0.orig/`, each solid component needs a `Y<name>` field (`Ywood`), and each gas species a field of its own name (`targas`). Without `solidReactions`, no mass passes between the phases. You can delete `reference/` and `system/regressionFunctions`: they are only for the regression tests.

If the run is slow, see [time-step coupling](case-tips.md#time-step-coupling-between-gas-and-solid-chemistry). How pgf picks the build and records the run: [the pgf tool → Runs](pgf.md#runs). Every option: [`pgf help copy`](pgf-reference.md#pgf-help-copy), [`pgf help run`](pgf-reference.md#pgf-help-run).

<details>
<summary>Copying a case that was already run, and running without pgf</summary>

If the source case was run in place, the copy carries its output along, and `pgf copy` warns about it. Clean the copy first with `pgf run <the copy> Allclean`, because `runApplication` skips every step whose `log.*` file exists.

Every tutorial `Allrun` and `Allclean` changes into its own directory first. So `/path/to/case/Allrun` also works from any directory, in a shell that already has the environment (`pgf shell`, or a manually sourced OpenFOAM).

</details>

## Setting up a DEM case

A DEM case couples the solid to YADE bodies: YADE moves them, and PGF sends back how each body's size changes ([the idea](theory-DEM.md#the-idea)). It needs a solver built with `pgf build --yade` and a YADE built from yade-pgf ([install](install-dem.md)); `pgf doctor --yade` checks both.

Start from `MicroTGA-DEM_lambdaDotApparentVolume`. Its [README](../tutorials/cases/MicroTGA-DEM_lambdaDotApparentVolume/README.md) explains every file, what to change and what to keep, and `MicroTGA-DEM_charCO2` shows how one variant differs from it. Then check four settings:

| Setting | Where | What it does |
|---|---|---|
| `active true` | `constant/yadeProperties` ([reference](case-dem.md#constantyadeproperties)) | turns the coupling on |
| `lambdaMode` | `constant/lambdaDict` ([keys](case-dem.md#constantlambdadict)) | how each body's λ changes ([models](theory-DEM.md)) |
| `solidRegimes/connectedAboveSolidFraction` | `constant/pyrolysisProperties` | where the solid counts as connected, and so where `lambdaDot` is on ([solid regimes](theory-solid.md#solid-regimes)) |
| `deltaT` | `system/controlDict` | the run's time step; the DEM script keeps pace ([keeping time](dem-exchange.md#keeping-time)) |

`apparentVolume` needs `rhoApparent` for every solid specie. For `exactDifferential`, see [starting values](case-tips.md#starting-values-for-exactdifferential). Each `lambdaMode` needs its own ratio between YADE's `O.dt` and `deltaT`.

Run the copy with `pgf run`. For a case with an active `constant/yadeProperties` it picks the `--yade` build by itself, and the template's `Allrun` decomposes the case and calls `pgf dem run` ([`pgf help dem`](pgf-reference.md#pgf-help-dem), [start and stop](dem-exchange.md#start-and-stop)).

The solver always runs with `-parallel`, so the case must be decomposed into as many `processor*` directories as OpenFOAM ranks, even a one-piece `processor0` for one rank; the fixtures use 2. Run straight from a shell that lacks a `--yade` solver or `yade`, a DEM `Allrun` stops with exit 2 and `run this via: pgf run <case>`.

## Cases kept outside the tree

A case can live anywhere, for example in a repository of its own when its data cannot be published. `pgf copy <dir>` copies it like a tutorial, under the folder's name, and `pgf run` runs the copy with the build of the checkout that copied it. In a `pgf pack` image, `apptainer run IMAGE` runs the case in the current directory ([containers](containers.md)).

Such a case reaches PGF only through `$PGF_ROOT`, which `pgf` sets to the checkout, or to `/opt/pgf/src` in an image. These paths stay stable for it; `applications/test/tooling/test_outOfTreeCase.sh` fails if one goes:

| Path under `$PGF_ROOT` | Used for |
|---|---|
| `pgf` | `pgf dem run` in a DEM `Allrun` |
| `thermoData/` | `#include "$PGF_ROOT/thermoData/solidThermoData"` ([skeletal density](case-tips.md#solid-thermophysical-properties-skeletal-density-not-bulk)) |
| `tutorials/cases/DEM_common/foamTime.py` | the YADE script's times ([keeping time](dem-exchange.md#keeping-time)) |
| `tutorials/cases/DEM_common/demGuard.sh` | stopping a DEM `Allrun` outside a `--yade` environment |
| `utilities/py_utils/` | a `uv` environment with classy_blocks for mesh scripts |

Write them as `"${PGF_ROOT:?run this via pgf run}/…"`. The `../../..` fallback the tutorials use only works inside the tree. Keep the PGF commit or tag the case was checked with next to the case, and run against that.

## Tips for preparing new simulations

What most often goes wrong on a first case, from skeletal density to hot spots, has its own page: [tips for new cases](case-tips.md).

[← Back to the table of contents](README.md)
