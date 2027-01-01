# DEM case files

This page covers the two files a DEM case adds: one turns the coupling to YADE on, the other sets what PGF sends back about each body. It is part of the [case reference](case-reference.md); how to set up a DEM case is in the [case guide](case-guide.md#setting-up-a-dem-case).

Each section has the same parts:

- What the file is for, an example, and its keys with their defaults.
- In the Default column, "Required" means the run stops without the key; a model name means only that model needs it.
- A last line naming a tutorial that uses the file and the source that reads it. Source paths are under `porousGasificationMedia/` unless they start with `porousGasificationFoam/`.

## `constant/yadeProperties`

This file turns the DEM coupling on ([DEM coupling](theory-DEM.md#the-idea)). It is optional: without it, or with `active false`, the case runs without DEM. `active true` needs a `WITH_YADE` build (`pgf build --yade`), and `pgf run` then picks that build without asking. A build without YADE runs the case without DEM and gives no error.

```cpp
active          true;
coupler         pgf;
```

`active` defaults to `false`. `coupler` defaults to `pgf`, the only coupler; any other value stops the run.

<details>
<summary>Why there is a <code>coupler</code> key with only one value</summary>

The key once chose between two couplers. The minimal `pgf` coupler came beside Foam-Yade's `foamYade` ([#273](https://github.com/trymarz/porousGasificationFoam/pull/273)), and the port to OpenFOAM v2606 kept only `pgf` ([#329](https://github.com/trymarz/porousGasificationFoam/pull/329)). `coupler pgf;` is still read, so `yadeProperties` files from the v2406 era keep working. Any other value stops the run, and the message says that the `foamYade` coupler lives on the `maint/of2406` branch.

</details>

Example: [`MicroTGA-DEM_lambdaDotApparentVolume`](../tutorials/cases/MicroTGA-DEM_lambdaDotApparentVolume/constant/yadeProperties), and the other DEM cases in [tutorials](tutorials.md). Read by [`porousGasificationFoam/createDEMFields.H`](../porousGasificationFoam/createDEMFields.H) and [`volPyrolysis/demCoupling/demCoupling.C`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/demCoupling/demCoupling.C).

## `constant/lambdaDict`

This file sets what PGF sends back to YADE about each body's size, and how the DEM data are smoothed onto the mesh. It is read only when the DEM coupling is active. [DEM coupling](theory-DEM.md) explains what each mode sends and why, and [DEM exchange](dem-exchange.md) describes the exchange. `system/controlDict` alone sets a coupled run's time; [DEM exchange → Keeping time](dem-exchange.md#keeping-time) gives the step ratio each `lambdaMode` needs.

`lambdaMode` picks one of three models, and its keys are read only under that mode:

- `constant` sends a fixed `lambdaDot` everywhere.
- `exactDifferential` sends `lambdaDot` from how fast `Ts` and each solid specie's mass change. With both coefficients at their `0.0` default it sends `lambdaDot = 0`, so there is no separate "off" mode. The comment above the class in `DEM/lambdaDotModels/exactDifferentialLambdaDot/exactDifferentialLambdaDot.H` gives the equations, and [tips → starting values](case-tips.md#starting-values-for-exactdifferential) helps you choose a value.
- `apparentVolume` sends the factor $r$ that YADE multiplies $\lambda$ by once per exchange (1 = no change). It needs `rhoApparent` for every solid specie, and counts the volume of every solid specie, none left out.

`exchangeEvery` sets how many solver steps pass between two exchanges, in every mode ([when to raise it](dem-exchange.md#exchanging-less-often)).

Where the solid counts as connected is set in `pyrolysisProperties` by `solidRegimes/connectedAboveSolidFraction`, which a DEM case needs.

```cpp
lambdaMode      exactDifferential;   // or constant, apparentVolume
exchangeEvery   1;                   // solver steps per exchange

// constant
lambdaValue     0.0;

// exactDifferential
dlambdaOverDTs  1e-6;
dlambdaOverDYmi 2.5e-6;
// or per specie, species left out read 0.0:
// dlambdaOverDYmi { char 2.5e-6; wood 1e-6; }

// apparentVolume
minSolidVolume  1e-6;
minVolumeRatio  1e-6;
```

| Key | What it is | Default |
|---|---|---|
| `lambdaMode` | Model name | `constant` |
| `exchangeEvery` | Solver steps per exchange with YADE (≥ 1). Above 1 it needs `adjustTimeStep no` and a `writeInterval` that is a multiple of `exchangeEvery · deltaT` | 1 |
| `lambdaValue` | Fixed `lambdaDot` [m/s] | 0 |
| `dlambdaOverDTs` | dλ/dTs [m/K], either sign | 0 |
| `dlambdaOverDYmi` | dλ/dYm_i [m⁴/kg], either sign; one value for every solid specie, or a dictionary keyed by `solidComponents` name | 0 |
| `minSolidVolume` | Below this old solid volume, `r = 1` | 1e-6 |
| `minVolumeRatio` | Floor on `1 + dV/V_old`; must be > 0 | 1e-6 |

### Removing bodies

PGF can ask the DEM to remove bodies in cells whose solid is no longer connected ([#493](https://github.com/trymarz/porousGasificationFoam/issues/493); [why](theory-DEM.md#removing-bodies-whose-solid-has-failed)).

```cpp
removeDisconnected          false;
removeAfterExchanges        3;      // required when removeDisconnected is on
```

| Key | What it does | Default |
|---|---|---|
| `removeDisconnected` | Send *remove* for bodies whose cell has been not connected for `removeAfterExchanges` exchanges; writes `disconnectedExchanges` and `demAction` | `false` |
| `removeAfterExchanges` | Hold, in exchanges (≥ 1); required with `removeDisconnected` | — |

### Smoothing the DEM data onto the mesh

YADE gives a velocity and a size only in cells that hold bodies. Two interpolation solves fill the solid cells between them, so `Us` and `lambda` are continuous over the solid. Two strategies hold the known values:

- `laplaceSetValues` pins the cells with bodies and the cells outside the solid to their values;
- `laplaceAnchored` ties them there with the anchor coefficients instead.

Each solve takes its linear-solver controls from the `Us` or `lambda` entry under `solvers` in `system/fvSolution`. Without that entry it uses `smoothSolver`/`symGaussSeidel`, `tolerance 1e-6`, `relTol 0.01`; the DEM tutorials have a `Us` entry but no `lambda` entry.

<details>
<summary>The smoothing keys</summary>

```cpp
// Us smoothing (UsDEM -> Us)
interpolateUs               true;
interpolationMode           laplaceSetValues;   // or laplaceAnchored
nLaplaceSetValuesCorrectors 0;                  // laplaceSetValues
demVelocityAnchorCoeff      1e6;                // laplaceAnchored
backgroundUsAnchorCoeff     1e-12;
nUsInterpolationCorrectors  1;

// lambda smoothing (lambdaDEM -> lambda), the same two strategies
interpolateLambda           true;
lambdaInterpolationMode     laplaceSetValues;
lambdaBackgroundValue       1.0;
nLaplaceSetValuesLambdaCorrectors 0;
demLambdaAnchorCoeff        1e6;
backgroundLambdaAnchorCoeff 1e-12;
nLambdaInterpolationCorrectors 1;
```

| Key | What it does | Default |
|---|---|---|
| `interpolateUs` | Smooth `UsDEM` into `Us` | `true` |
| `interpolationMode` | `laplaceSetValues` or `laplaceAnchored` | `laplaceSetValues` |
| `solidPorosityCutoff` | With `interpolateUs false`: `Us = 0` where `porosityF` is at or above it | 1 |
| `nLaplaceSetValuesCorrectors` | Extra solves, `laplaceSetValues` | 0 |
| `demVelocityAnchorCoeff` | Anchor in cells with bodies, `laplaceAnchored` | 1e6 |
| `backgroundUsAnchorCoeff` | Anchor outside the solid, `laplaceAnchored` | 1e-12 |
| `nUsInterpolationCorrectors` | Solves, `laplaceAnchored` | 1 |
| `interpolateLambda` | Smooth `lambdaDEM` into `lambda` | `true` |
| `lambdaInterpolationMode` | As `interpolationMode`, for `lambda` | `laplaceSetValues` |
| `lambdaBackgroundValue` | `lambda` held outside the solid [m] | 1.0 |
| `nLaplaceSetValuesLambdaCorrectors` | As above, for `lambda` | 0 |
| `demLambdaAnchorCoeff` | As above, for `lambda` | 1e6 |
| `backgroundLambdaAnchorCoeff` | As above, for `lambda` | 1e-12 |
| `nLambdaInterpolationCorrectors` | As above, for `lambda` | 1 |

</details>

Example: [`MicroTGA-DEM_lambdaDotApparentVolume`](../tutorials/cases/MicroTGA-DEM_lambdaDotApparentVolume/constant/lambdaDict); the other `MicroTGA-DEM_*` cases use `exactDifferential`. Read by [`DEM/lambdaDotModel.C`](../porousGasificationMedia/DEM/lambdaDotModel.C) (the mode and the smoothing switches), [`DEM/lambdaDotModels/`](../porousGasificationMedia/DEM/lambdaDotModels/) (the mode keys), [`DEM/interpolationModels/`](../porousGasificationMedia/DEM/interpolationModels/) (the smoothing keys), [`porousGasificationFoam/createYadeCoupling.H`](../porousGasificationFoam/createYadeCoupling.H) and [`volPyrolysis/demCoupling/`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/demCoupling/).

## Feeding the bed from a parked pool

A moving bed loses spheres at the bottom and needs new ones at the top. [`DEM_common/bedFeed.py`](../tutorials/cases/DEM_common/bedFeed.py) does both on the DEM side ([theory-DEM → The mesh and its scaffold](theory-DEM.md#the-mesh-and-its-scaffold), rule 5):

**Spheres leave** in one of two ways:

- *The mesh flags them*, because their cell stopped being connected. Such a sphere is parked out of the mesh, in a spot of its own: not dynamic, colliding with nothing, out of the coupling.
- *They got too small*, with `parkBelow` set: their radius is below that share of the fresh one. So nearly used-up spheres do not pile up and slow YADE down ([#557](https://github.com/trymarz/porousGasificationFoam/issues/557)). The mesh keeps their solid. It is off by default. Have it on from the start: switched on late, it parks the whole pile at once and cold solid drops into the hot zone.

**Spheres come back** every period. Columns whose top lies below the fill level take parked spares at full size ($\lambda$ = 1), lowest column first. An empty pool while a column is still low stops the run.

- Give `BedFeed` the `blockedDOFs` of the bed's spheres, or a one-layer bed buckles out of its plane.
- A bed one sphere thick is refilled by columns (`xRange`). A 3D bed gives `spots` instead, the places seen from above where a sphere can drop; `disc_spots()` lays them out for a round shaft or a sector of one.

It writes `bedFeed.log`, which [`pgf contract`](pgf-reference.md#pgf-help-contract) reads to count refills as feed.

Its docstring gives the call to put in a Yade script. Example: [`rectangleGasifierDEM`](../tutorials/cases/rectangleGasifierDEM/README.md).

[← Back to the case reference](case-reference.md) · [table of contents](README.md)
