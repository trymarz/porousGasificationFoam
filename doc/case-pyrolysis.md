# The solid model file

This page covers `constant/pyrolysisProperties`, the file that turns the solid model on and sets how the solid exchanges heat, moves and is checked during the run. It is part of the [case reference](case-reference.md); the solid's materials and reactions are on [solid and chemistry files](case-solid.md).

## `constant/pyrolysisProperties`

Only `active` and `heterogeneousPyrolysisModel` are always required. The keys in `pyrolysisCoeffs` have defaults, except where the tables below say "required". The example shows every key except the two optional subdictionaries, [`solidFeed`](#solidfeed-hold-the-bed-at-a-level) and [`columnSolidVelocity`](#columnsolidvelocity-a-bed-that-follows-the-solid-left):

```cpp
active                      true;
heterogeneousPyrolysisModel volPyrolysis;

pyrolysisCoeffs
{
    // heat
    subintegrateHeatTransfer    true;
    frozenTemperature           false;

    // solid movement
    advectSolidFields           true;
    nSolidFluxLimiterCorrectors 3;

    // cells that lose their solid
    emptyFlippedCells           false;
    poroProtectSolidInflowFluxTolerance 1e-12;

    solidRegimes
    {
        dispersedAboveSolidFraction 1e-8;
        connectedAboveSolidFraction 1e-4;
        maxSkeletalVolumeFraction   0.9999;  // always on
        limitApparentVolume         on;      // or off; required once the solid moves
        maxApparentVolumeFraction   0.6;     // required when on
        exchangeBlendSolidFraction  0;       // band above connected
        dispersedSolidTemperature   solid;   // or gas
    }

    // checks
    solidStateCheckTolerance    1e-8;
    solidBoundaryPolicy         error;   // or warn, ignore
    failOnInvalidSolidState     true;
    maxSolidTemperature         1e5;
}
```

### Turn the model on

| Key | What it does | Default |
|---|---|---|
| `active` | Turn the solid model on | required |
| `heterogeneousPyrolysisModel` | Model name; only `volPyrolysis` | required |

### Heat

The gas and the solid exchange heat at the rate the [heat transfer model](case-transport.md#constantheattransferproperties) gives. With `subintegrateHeatTransfer` the exchange is the exact relaxation of the two temperatures over the time step, which stays stable when the exchange is fast ([theory](theory-exchange-energy.md)).

| Key | What it does | Default |
|---|---|---|
| `subintegrateHeatTransfer` | Exact heat relaxation over Δt | `false` |
| `frozenTemperature` | Solve no energy equation | `false` |

### Solid movement

| Key | What it does | Default |
|---|---|---|
| `advectSolidFields` | Move the solid; `false`: chemistry only | `true` |
| `nSolidFluxLimiterCorrectors` | Limiter sweeps; 0 turns it off ([solid step](solid-step.md#5-limit-the-solid-flux)) | 3 |
| `emptyFlippedCells` | Empty a flipped cell, destroying its solid | `false` |
| `poroProtectSolidInflowFluxTolerance` | Solid inflow [kg/m³/s] above which a cell is not emptied | 1e-12 |

What a flipped cell is: [solid step, stage 10](solid-step.md#10-empty-the-flipped-cells).

### Solid regimes and packing: `solidRegimes`

Each cell's solid fraction puts it in one of four *solid regimes*: empty, trace, dispersed or connected. Each regime switches parts of the model on or off ([theory → solid regimes](theory-solid.md#solid-regimes)). The same subdictionary caps how densely solid may pack.

| Key | What it does | Default |
|---|---|---|
| `dispersedAboveSolidFraction` | Trace below, dispersed above | 1e-8 |
| `connectedAboveSolidFraction` | Dispersed below, connected above | 1e-4; required for DEM |
| `maxSkeletalVolumeFraction` | Cap on skeletal solid volume `Σ Ym/rho`, always on | 0.9999 |
| `limitApparentVolume` | `on`: also cap particle volume `Σ Ym/rhoApparent` ([theory](theory-solid.md#solid-motion)); `off`: skeletal cap only | required if the solid moves |
| `maxApparentVolumeFraction` | Cap on particle volume, below `maxSkeletalVolumeFraction` | required if `limitApparentVolume on`; unused (and logged) if `off` |
| `exchangeBlendSolidFraction` | Band above `connectedAboveSolidFraction` over which the gas-solid heat exchange and solid radiation ramp in; 0 is a step | 0 |
| `dispersedSolidTemperature` | Temperature of dispersed solid | `solid` |

The run stops at start-up when:

- the thresholds do not nest: `dispersedAboveSolidFraction` < `connectedAboveSolidFraction` < `maxSkeletalVolumeFraction` < 1;
- a DEM case does not set `connectedAboveSolidFraction`.

**See the regimes.** The log prints them with their values at start-up. Every write time holds two fields, both as at the start of the step; colour by `solidRegime` in ParaView to see the regimes:

- `solidRegime`: 0 empty, 1 trace, 2 dispersed, 3 connected;
- `solidPresent`: 1 where α > 0.

### Checks

The solver checks the solid state as it goes.

| Key | What it does | Default |
|---|---|---|
| `solidStateCheckTolerance` | Slack of the checks [solid fraction] | 1e-8 |
| `solidBoundaryPolicy` | What a wrong crossing does | `error` |
| `failOnInvalidSolidState` | Abort on an impossible solid mass, temperature or porosity | `true` |
| `maxSolidTemperature` | Highest credible `Ts` [K] | 1e5 |

- **`solidStateCheckTolerance`** is the slack, in solid fraction, that these checks and the limiter report allow. It changes no result, only whether a run warns or aborts.
- **`solidBoundaryPolicy`** covers solid crossing a patch it should not ([solid boundary conditions](case-fields.md#solid-boundary-conditions)): `error` stops the run, `warn` reports it once per patch, and `ignore` says nothing.
- **`failOnInvalidSolidState`** does not turn off every stop: [solid step → how to read a stage](solid-step.md#how-to-read-a-stage) lists the exceptions.

### `solidFeed`: hold the bed at a level

A fed bed, such as a gasifier, needs fresh solid at the top of the bed as fast as the bed moves down.

![A feed layer at the top of the bed is topped up with fresh solid at the end of each solid step; the bed carries solid down and out of the layer](img/solid-feed.svg)

The optional `solidFeed` subdictionary of `pyrolysisCoeffs` gives it on the mesh, whatever moves the solid (a set `Us` or the DEM). A `cellZone` marks the feed layer, and its top is the bed level.

At the end of each solid step, every cell of the layer whose solid fraction is below the feed's gets fresh solid of the feed's composition and temperature until it reaches it ([#465](https://github.com/trymarz/porousGasificationFoam/issues/465)). With `limitApparentVolume on`, the top-up stops earlier if the particle volume reaches `maxApparentVolumeFraction` first ([#537](https://github.com/trymarz/porousGasificationFoam/issues/537)).

Solid is never removed there, so the feed rate is what the bed carries out of the layer, plus what fills the room that drying and reactions make there. Solid leaves the domain as before, through an outlet patch the solid crosses ([solid boundary conditions](case-fields.md#solid-boundary-conditions)).

```cpp
solidFeed
{
    cellZone    feed;       // from topoSet; one cell layer is enough
    Y           { Ywood 0.9; Ymoisture 0.1; }   // every solid specie, sum 1
    porosity    0.6;        // of a freshly filled cell
    T           400;        // [K]
}
```

The run stops at start-up if:

- the zone is missing;
- a specie is not named, or `Y` does not sum to 1;
- the fresh feed is packed above `maxSkeletalVolumeFraction` or, with `limitApparentVolume on`, above `maxApparentVolumeFraction`.

Each step that feeds prints a `solid feed:` line with the mass and enthalpy it added, and the `solid mass budget` line counts the mass fed.

The fed enthalpy is `Cp(T)·T` per kilogram, as through a declaring patch.

<details>
<summary>A feed that dries in the layer</summary>

Water has no pores and wood does, so wood that fills the solid volume the water left takes up more particle volume than the water did. Such a layer settles at the particle cap, with a porosity a little above the feed's.

</details>

Example and balance check: [`canonical/conservation/meshFeed`](../tutorials/cases/canonical/conservation/meshFeed/); a feed layer that dries: [`prescribedUsCases/packingFeedDries`](../tutorials/cases/prescribedUsCases/packingFeedDries/). Read by [`volPyrolysis/solidFeed/solidFeed.C`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/solidFeed/solidFeed.C).

### `columnSolidVelocity`: a bed that follows the solid left

Without DEM, `Us` is the field read from `0/Us`, fixed in time. A fixed `Us` cannot let the bed slump into cells whose char has burnt, so a gasifier bed empties below its air ports.

The optional `columnSolidVelocity` subdictionary of `pyrolysisCoeffs` sets `Us` each step instead ([#494](https://github.com/trymarz/porousGasificationFoam/issues/494)). The bed then descends only as fast as solid below is used up or withdrawn, so emptied cells refill from above.

```
columnSolidVelocity
{
    relaxationTime        20;        // s
    withdrawalVelocity    2e-5;      // m/s, at the bottom of each column
    direction             (0 0 -1);  // optional; default g
    packingTargetFractionOfCap  0.99;  // optional; default 0.99
}
```

| Key | What it is | Default |
|---|---|---|
| `relaxationTime` | Time in which a cell slumps back to the packing [s], above 0 | required |
| `withdrawalVelocity` | Solid velocity out of the bottom of each column [m/s] | required |
| `direction` | Direction the bed descends | gravity, `g` |
| `packingTargetFractionOfCap` | Packing of the bed, as a share of the cap; above 0 and below 1 | 0.99 |

**How the velocity follows.** Each column of cells is swept from its bottom face up. The volume entering a cell from above is the sum of:

- what leaves it below;
- what its chemistry removed;
- what brings it back to the packing within `relaxationTime`.

The top face takes whatever feed the bed needs, with the composition of the top patch's `Yi`. The solid flux limiter still applies its donor and receiver limits to the flux.

**How densely the bed is packed.** The bed is packed to `packingTargetFractionOfCap` × the cap in `solidRegimes` ([packing cap](theory-solid.md#solid-motion)):

| `limitApparentVolume` | The cap | The bed is counted in |
|---|---|---|
| `on` | `maxApparentVolumeFraction` | particle volume, `alphaApparent`, so char that keeps much of its particle size is not taken for empty space |
| `off` | `maxSkeletalVolumeFraction` | skeletal volume, 1 − `porosityF` |

A bed packed exactly to the cap would leave the solid flux limiter no room, and the limiter would then disturb a settled column. That is why the share must be below 1. A target equal to the fresh feed's fraction leaves the fresh layer as it comes in.

**What it assumes.** The solid moves only along the columns, with no lateral motion and no wall friction, and a cell slumps within `relaxationTime`. The cells must line up in columns along `direction` (a blockMesh grid) and the case must run on one rank; the run stops at start-up otherwise.

Example: [`rectangleGasifier`](../tutorials/cases/rectangleGasifier/constant/pyrolysisProperties); balance check: [`canonical/conservation/columnSolidVelocity`](../tutorials/cases/canonical/conservation/columnSolidVelocity/). The equation and keys are in the banner of [`volPyrolysis/columnSolidVelocity/columnSolidVelocity.H`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/columnSolidVelocity/columnSolidVelocity.H).

## Old keys and sources

<details>
<summary>Old keys</summary>

`equilibrium` still works as `frozenTemperature` but prints a warning.

`criticalPorosity`, `minPorosity`, `solidStateTolerance` and `gasTemperatureBelowCriticalPorosity` stop the run and name their replacement in `solidRegimes`: `connectedAboveSolidFraction` is 1 − `criticalPorosity`, and `maxSkeletalVolumeFraction` is 1 − `minPorosity`.

The older `solidRegimes` names `maxSolidFraction` and `packingFraction` stop the run too and name `maxSkeletalVolumeFraction` and `limitApparentVolume on; maxApparentVolumeFraction` ([#531](https://github.com/trymarz/porousGasificationFoam/issues/531)). `reactionDeltaMin` is read, but no code uses it.

`bedCollapse`, `replenish` and `collapseMovesSolidMass` set to `true` stop the run: the bed collapse was removed in [#407](https://github.com/trymarz/porousGasificationFoam/issues/407), and its code is at the git tag `archive/bed-collapse`; set to `false` they are ignored.

</details>

Example: [`canonical/pyrolysis`](../tutorials/cases/canonical/pyrolysis/constant/pyrolysisProperties). Read by [`pyrolysisModels/pyrolysisModel/`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/); `solidRegimes` by [`volPyrolysis/solidState/solidState.C`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/solidState/solidState.C), and with DEM by [`DEM/connectedBelowPorosity.H`](../porousGasificationMedia/DEM/connectedBelowPorosity.H).

[← Back to the case reference](case-reference.md) · [table of contents](README.md)
