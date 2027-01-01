# The solid model file

This page covers `constant/pyrolysisProperties`, the file that turns the solid model on and sets how the solid exchanges heat, moves and is checked during the run. It is part of the [case reference](case-reference.md); the solid's materials and reactions are on [solid and chemistry files](case-solid.md).

## `constant/pyrolysisProperties`

Only `active` and `heterogeneousPyrolysisModel` are required; every key in `pyrolysisCoeffs` has a default.

The gas and the solid exchange heat at the rate the [heat transfer model](case-transport.md#constantheattransferproperties) gives. With `subintegrateHeatTransfer` the exchange is the exact relaxation of the two temperatures over the time step, which stays stable when the exchange is fast. `frozenTemperature true` solves no energy equation at all ([theory](theory-exchange-energy.md)).

Each cell's solid fraction puts it in one of four *solid regimes*, and each regime switches parts of the model on or off ([theory → solid regimes](theory-solid.md#solid-regimes)).

The thresholds in `solidRegimes` must nest, `dispersedAboveSolidFraction` < `connectedAboveSolidFraction` < `maxSkeletalVolumeFraction` < 1, or the run stops at start-up. DEM cases must set `connectedAboveSolidFraction`; without it they stop at start-up.

The log prints the regimes with their values at start-up. Every write time holds `solidRegime` (0 empty, 1 trace, 2 dispersed, 3 connected) and `solidPresent` (1 where α > 0), both as at the start of the step; colour by `solidRegime` in ParaView to see the regimes.

The solver checks the solid state as it goes. `solidStateCheckTolerance` is the slack, in solid fraction, that these checks and the limiter report allow. It changes no result, only whether a run warns or aborts.

`solidBoundaryPolicy` covers solid crossing a patch it should not ([solid boundary conditions](case-fields.md#solid-boundary-conditions)): `error` stops the run, `warn` reports it once per patch, and `ignore` says nothing.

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

| Key | What it does | Default |
|---|---|---|
| `active` | Turn the solid model on | required |
| `heterogeneousPyrolysisModel` | Model name; only `volPyrolysis` | required |
| `subintegrateHeatTransfer` | Exact heat relaxation over Δt | `false` |
| `frozenTemperature` | Solve no energy equation | `false` |
| `advectSolidFields` | Move the solid; `false`: chemistry only | `true` |
| `nSolidFluxLimiterCorrectors` | Limiter sweeps; 0 turns it off ([solid step](solid-step.md#5-limit-the-solid-flux)) | 3 |
| `emptyFlippedCells` | Empty a flipped cell, destroying its solid | `false` |
| `poroProtectSolidInflowFluxTolerance` | Solid inflow [kg/m³/s] above which a cell is not emptied | 1e-12 |
| `dispersedAboveSolidFraction` | Trace below, dispersed above | 1e-8 |
| `connectedAboveSolidFraction` | Dispersed below, connected above | 1e-4; required for DEM |
| `maxSkeletalVolumeFraction` | Cap on skeletal solid volume `Σ Ym/rho`, always on | 0.9999 |
| `limitApparentVolume` | `on`: also cap particle volume `Σ Ym/rhoApparent` ([theory](theory-solid.md#solid-motion)); `off`: skeletal cap only | required if the solid moves |
| `maxApparentVolumeFraction` | Cap on particle volume, below `maxSkeletalVolumeFraction` | required if `limitApparentVolume on`; unused (and logged) if `off` |
| `exchangeBlendSolidFraction` | Band above `connectedAboveSolidFraction` over which the gas-solid heat exchange and solid radiation ramp in; 0 is a step | 0 |
| `dispersedSolidTemperature` | Temperature of dispersed solid | `solid` |
| `solidStateCheckTolerance` | Slack of the checks [solid fraction] | 1e-8 |
| `solidBoundaryPolicy` | What a wrong crossing does | `error` |
| `failOnInvalidSolidState` | Abort on an impossible solid state | `true` |
| `maxSolidTemperature` | Highest credible `Ts` [K] | 1e5 |

### `solidFeed`: hold the bed at a level

A fed bed, such as a gasifier, needs fresh solid at the top of the bed as fast as the bed moves down.

![A feed layer at the top of the bed is topped up with fresh solid at the end of each solid step; the bed carries solid down and out of the layer](img/solid-feed.svg)

The optional `solidFeed` subdictionary of `pyrolysisCoeffs` gives it on the mesh, whatever moves the solid (a set `Us` or the DEM). A `cellZone` marks the feed layer, and its top is the bed level.

At the end of each solid step, every cell of the layer whose solid fraction is below the feed's gets fresh solid of the feed's composition and temperature until it reaches it ([#465](https://github.com/trymarz/porousGasificationFoam/issues/465)). With `limitApparentVolume on`, the top-up stops earlier if the particle volume reaches `maxApparentVolumeFraction` first ([#537](https://github.com/trymarz/porousGasificationFoam/issues/537)).

This matters when the feed dries in the layer. Water has no pores and wood does, so wood that fills the solid volume the water left takes up more particle volume than the water did. Such a layer settles at the particle cap, with a porosity a little above the feed's.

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

The run stops at start-up if the zone is missing, a specie is not named, `Y` does not sum to 1 or the fresh feed is packed above `maxSkeletalVolumeFraction` or, with `limitApparentVolume on`, above `maxApparentVolumeFraction`.

Each step that feeds prints a `solid feed:` line with the mass and enthalpy it added, and the `solid mass budget` line counts the mass fed.

The fed enthalpy is `Cp(T)·T` per kilogram, as through a declaring patch. Example and balance check: [`canonical/conservation/meshFeed`](../tutorials/cases/canonical/conservation/meshFeed/); a feed layer that dries: [`prescribedUsCases/packingFeedDries`](../tutorials/cases/prescribedUsCases/packingFeedDries/). Read by [`volPyrolysis/solidFeed/solidFeed.C`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/solidFeed/solidFeed.C).

### `columnSolidVelocity`: a bed that follows the solid left

Without DEM, `Us` is the field read from `0/Us`, fixed in time. A fixed `Us` cannot let the bed slump into cells whose char has burnt, so a gasifier bed empties below its air ports. The optional `columnSolidVelocity` subdictionary of `pyrolysisCoeffs` sets `Us` each step instead ([#494](https://github.com/trymarz/porousGasificationFoam/issues/494)): the bed descends only as fast as solid below is used up or withdrawn, so emptied cells refill from above.

```
columnSolidVelocity
{
    relaxationTime        20;        // s
    withdrawalVelocity    2e-5;      // m/s, at the bottom of each column
    direction             (0 0 -1);  // optional; default g
    packingTargetFractionOfCap  0.99;  // optional; default 0.99
}
```

The bed is packed to `packingTargetFractionOfCap` × the cap in `solidRegimes` ([packing cap](theory-solid.md#solid-motion)). With `limitApparentVolume on` that is `maxApparentVolumeFraction`, and the bed is counted in particle volume, `alphaApparent`: char that keeps much of its particle size is not taken for empty space. With `off` it is `maxSkeletalVolumeFraction`, and the bed is counted in skeletal volume, 1 − `porosityF`. Each column of cells is swept from its bottom face up: the volume entering a cell from above is what leaves it below, plus what its chemistry removed, plus what brings it back to the packing within `relaxationTime`. `packingTargetFractionOfCap` must lie above 0 and below 1: a bed packed exactly to the cap leaves the solid flux limiter no room, and the limiter then disturbs a settled column. A target equal to the fresh feed's fraction leaves the fresh layer as it comes in. The top face takes whatever feed the bed needs, with the composition of the top patch's `Yi`. The equation and keys are in the banner of [`volPyrolysis/columnSolidVelocity/columnSolidVelocity.H`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/columnSolidVelocity/columnSolidVelocity.H). The solid flux limiter still applies its donor and receiver limits to the flux it sets.

Assumptions: the solid moves only along the columns (no lateral motion, no wall friction), and a cell slumps within `relaxationTime`. The cells must line up in columns along `direction` (a blockMesh grid) and the case runs on one rank; the run stops at start-up otherwise. Example: [`rectangleGasifier`](../tutorials/cases/rectangleGasifier/constant/pyrolysisProperties); balance check: [`canonical/conservation/columnSolidVelocity`](../tutorials/cases/canonical/conservation/columnSolidVelocity/).

<details>
<summary>Old keys</summary>

`equilibrium` still works as `frozenTemperature` but prints a warning.

`criticalPorosity`, `minPorosity`, `solidStateTolerance` and `gasTemperatureBelowCriticalPorosity` stop the run and name their replacement in `solidRegimes`; `connectedAboveSolidFraction` is 1 − `criticalPorosity`, and `maxSkeletalVolumeFraction` is 1 − `minPorosity`. The older `solidRegimes` names `maxSolidFraction` and `packingFraction` stop the run too and name `maxSkeletalVolumeFraction` and `limitApparentVolume on; maxApparentVolumeFraction` ([#531](https://github.com/trymarz/porousGasificationFoam/issues/531)). `reactionDeltaMin` is read, but no code uses it.

`bedCollapse`, `replenish` and `collapseMovesSolidMass` set to `true` stop the run: the bed collapse was removed in [#407](https://github.com/trymarz/porousGasificationFoam/issues/407), and its code is at the git tag `archive/bed-collapse`; set to `false` they are ignored.

</details>

Example: [`canonical/pyrolysis`](../tutorials/cases/canonical/pyrolysis/constant/pyrolysisProperties). Read by [`pyrolysisModels/pyrolysisModel/`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/); `solidRegimes` by [`volPyrolysis/solidState/solidState.C`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/solidState/solidState.C), and with DEM by [`DEM/connectedBelowPorosity.H`](../porousGasificationMedia/DEM/connectedBelowPorosity.H).

[← Back to the case reference](case-reference.md) · [table of contents](README.md)

[← Back to the table of contents](README.md)
