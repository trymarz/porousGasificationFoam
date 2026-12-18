# Solid and chemistry files

This page covers the three files that define the solid: what it is made of, how it reacts, and how the solid model treats it during the run. It is part of the [case reference](case-reference.md).

Each section says what the file is for, shows an example, and lists the keys with their defaults. "Required" in the Default column means the run stops without the key; a model name there means only that model needs it. The last line of each section names a tutorial that uses the file and the source that reads it. Source paths are under `porousGasificationMedia/` unless they start with `porousGasificationFoam/`.

## `constant/solidThermophysicalProperties`

This file lists the solid components and the properties of each pure material. Every case needs it. Each name in `solidComponents` gets a `<name>Coeffs` dictionary here and a `Y<name>` field in `0/`.

`thermoType` picks how Cp and the conductivity K depend on temperature. `constHeterogeneous` keeps both constant; it is the simplest, and enough for most cases. `expoHeterogeneous` makes both a power of temperature, `Cp = C0·(T/Tref)^n0` and `K = K0·(T/Tref)^n0`, each with its own `n0` and `Tref`. `linearHeterogeneous` keeps Cp constant and makes `K = K0 + A·T`.

`rho` and `rhoApparent` are different densities ([theory → notation](theory.md#notation)), and mixing them up is a common error ([why it matters](case-guide.md#solid-thermophysical-properties-skeletal-density-not-bulk)). `rhoApparent` is used only by DEM cases with `lambdaMode apparentVolume`, which need it for every component.

```cpp
thermoType solidMixtureThermo<constHeterogeneous>;   // or expoHeterogeneous, linearHeterogeneous

solidComponents (ash wood);

woodCoeffs              // one per component
{
    // constHeterogeneous
    transport       { K  0.341; }
    thermodynamics  { Cp 1800; Hf -1.04e6; }   // Hf: enthalpy mode only

    // expoHeterogeneous, instead
    // transport       { K0 0.341; n0 0.5; Tref 300; }
    // thermodynamics  { C0 1800;  n0 1;   Tref 300; Hf -1.04e6; }

    // linearHeterogeneous, instead of K
    // transport       { K0 0.2; A 5e-4; }

    density         { rho 1050; rhoApparent 630; }

    kappa       0;
    sigmaS      0;
    emissivity  0;
}

ashCoeffs { ... }
```

In the table, `const`, `expo` and `linear` stand for the three models.

| Key | What it is | Default |
|---|---|---|
| `thermoType` | Property model | required |
| `solidComponents` | Component names | required |
| `K` | Conductivity [W/m/K] | `const` |
| `Cp` | Heat capacity [J/kg/K] | `const`, `linear` |
| `Hf` | Heat of formation [J/kg]; needed only with `solidReactionEnergyFromEnthalpy true`, which stops with an error naming any solid without it | optional |
| `K0` | Conductivity at `Tref`, or at 0 K [W/m/K] | `expo`, `linear` |
| `C0` | Heat capacity at `Tref` [J/kg/K] | `expo` |
| `n0` | Exponent | `expo` |
| `Tref` | Reference temperature [K] | `expo` |
| `A` | Conductivity slope [W/m/K²] | `linear` |
| `rho` | Skeletal density [kg/m³] | required |
| `rhoApparent` | Density of one particle with its pores [kg/m³] | 0; `apparentVolume` |
| `kappa` | Radiation absorption | 0 |
| `sigmaS` | Radiation scattering | 0 |
| `emissivity` | Emissivity | 0 |

Example: [`canonical/pyrolysis`](../tutorials/cases/canonical/pyrolysis/constant/solidThermophysicalProperties). Read by [`thermophysicalModels/HGSSolidThermo/`](../porousGasificationMedia/thermophysicalModels/HGSSolidThermo/) (the component list) and [`thermophysicalModels/solid/`](../porousGasificationMedia/thermophysicalModels/solid/) (each component's keys).

## `constant/chemistryProperties`

This file sets the solid chemistry: the gas species the solid exchanges, the solid reactions, and how they are solved. Every case needs it. With `chemistry off` the solid does not react.

Rates are per kg of solid substrate, and every coefficient is a mass per kg of solid substrate. [Theory → solid reaction rates](theory.md#solid-reaction-rates) explains what that means for a coefficient on a lone solid, for gas substrates and under `diffusionLimitedReactions`, which also needs [`specieTransferProperties`](case-transport.md#constantspecietransferproperties).

The reaction heat comes either from the components' `Hf` or from each reaction's `heatOfReaction`, as `solidReactionEnergyFromEnthalpy` picks ([theory → reaction heat](theory.md#reaction-heat)). The tutorials mostly set `false`, and [choose a `heatOfReaction`](choose-heat-of-reaction.md) says which value to give. `solidChemistryTimeStepControl` lets the solid chemistry shorten the time step when `adjustTimeStep` is on; step 1 of the [code map](code-map.md#per-time-step-flow) says what the cap does.

Gas reactions are separate from all of this. They go through OpenFOAM's `CombustionModel`, set up by `chemistryType`, `odeCoeffs`, the gas `reactions` and, where a case has one, `constant/combustionProperties`. Their keys are OpenFOAM's, as in its `reactingFoam` tutorials, plus one PGF choice: `method fullJacobian;` in `chemistryType`, for fast reversible reactions. To let equilibrium cap the flame temperature, make the oxidation and shift steps reversible: [write reversible gas reactions](reversible-gas-reactions.md).

```cpp
chemistry           on;

solidChemistryType
{
    solver              solidOde;
    method              ODESolidHeterogeneousChemistryModel;
    solidThermoType     const<constRad<constThermo<constRho>>>;
}

initialChemicalTimeStep         1e-5;

solidReactionEnergyFromEnthalpy false;
stoichiometricReactions         false;
diffusionLimitedReactions       false;
showRelativeReactionRates       false;
solidChemistryTimeStepControl   false;

solidOdeCoeffs
{
    solver      seulex;
    maxSteps    10000;
}

species (CO N2 O2);

solidReactions
(
    irreversibleSolidArrheniusHeterogeneousReaction
    wood + 1.25 O2 = 0.5 ash + 1.75 CO
    (5.61e9 1.96e4 300 -6.22e6 1.0 1.0)
);
```

The three entries of `solidChemistryType` are required and have only one valid value each, the one shown.

| Key | What it does | Default |
|---|---|---|
| `chemistry` | Turn the solid chemistry on | required |
| `initialChemicalTimeStep` | First chemistry sub-step [s] | required |
| `solidReactionEnergyFromEnthalpy` | `true`: heat from `Hf`; `false`: from `heatOfReaction` | `false` |
| `stoichiometricReactions` | Mass-conserving stoichiometry | `false` |
| `diffusionLimitedReactions` | Limit rates by mass transfer | `false` |
| `showRelativeReactionRates` | Print the relative reaction rates | `false` |
| `solidChemistryTimeStepControl` | Let the solid chemistry cap Δt | `false` |
| `solidOdeCoeffs/solver` | OpenFOAM ODE integrator | required |
| `solidOdeCoeffs/maxSteps` | Most integration steps | 10000 |
| `species` | Gas species the solid exchanges | required |
| `solidReactions` | The reactions | required |

Each reaction takes three lines: its type, its equation, and its parameters in brackets, `(A Ta Tcrit heatOfReaction n1 n2 …)`. The type is `irreversibleSolidArrheniusHeterogeneousReaction`, `irreversibleSolidTemperatureArrheniusHeterogeneousReaction`, `irreversibleSolidModArrHeterogeneousReaction` or `irreversibleSolidConstHeterogeneousReaction`. Each name in the equation must be in `solidComponents` or `species`.

| Parameter | What it is | Unit |
|---|---|---|
| `A` | Pre-exponential factor | varies |
| `Ta` | Activation temperature `Ea/R` | K |
| `Tcrit` | Lowest temperature at which it runs | K |
| `heatOfReaction` | Heat per kg of solid substrate, < 0 exothermic | J/kg |
| `n1, n2, …` | Order for each left-hand species, in order | - |

`species` and `solidReactions` may also sit in a file that `chemistryProperties` pulls in with `#include`; some tutorials keep them in `constant/reactions` this way.

<details>
<summary>Old keys</summary>

`chemistrySolver` is an older name for `solver`. `maxChemicalTimeStep` is read, but no code uses it. `gasChemistryTimeStepControl` is ignored with a warning. `Treact` is no longer read; each reaction's `Tcrit` is the cut-off.

</details>

Example: [`canonical/pyrolysis`](../tutorials/cases/canonical/pyrolysis/constant/chemistryProperties), which takes `species` from an included [`constant/reactions`](../tutorials/cases/canonical/pyrolysis/constant/reactions). Read by [`thermophysicalModels/porousSolidChemistryModel/`](../porousGasificationMedia/thermophysicalModels/porousSolidChemistryModel/); the reactions by [`thermophysicalModels/solid/reaction/`](../porousGasificationMedia/thermophysicalModels/solid/reaction/), the time-step key by [`readChemistryTimeControls.H`](../porousGasificationFoam/readChemistryTimeControls.H).

## `constant/pyrolysisProperties`

This file turns the solid model on and sets how the solid exchanges heat, moves, and is checked during the run. Only `active` and `heterogeneousPyrolysisModel` are required; every key in `pyrolysisCoeffs` has a default.

The gas and the solid exchange heat at the rate the [heat transfer model](case-transport.md#constantheattransferproperties) gives. With `subintegrateHeatTransfer` the exchange is the exact relaxation of the two temperatures over the time step, which stays stable when the exchange is fast. `frozenTemperature true` solves no energy equation at all ([theory](theory.md#energy)).

Each cell's solid fraction puts it in one of four *solid regimes*, and each regime switches parts of the model on or off ([theory → solid regimes](theory.md#solid-regimes)). The thresholds in `solidRegimes` must nest, `dispersedAboveSolidFraction` < `connectedAboveSolidFraction` < `maxSolidFraction` < 1, or the run stops at start-up. DEM cases must set `connectedAboveSolidFraction`; without it they stop at start-up. The log prints the regimes with their values at start-up. Every write time holds `solidRegime` (0 empty, 1 trace, 2 dispersed, 3 connected) and `solidPresent` (1 where α > 0), both as at the start of the step; colour by `solidRegime` in ParaView to see the regimes.

The solver checks the solid state as it goes. `solidStateCheckTolerance` is the slack, in solid fraction, that these checks and the limiter report allow. It changes no result, only whether a run warns or aborts. `solidBoundaryPolicy` covers solid crossing a patch it should not ([solid boundary conditions](case-fields.md#solid-boundary-conditions)): `error` stops the run, `warn` reports it once per patch, and `ignore` says nothing.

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
        maxSolidFraction            0.9999;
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
| `nSolidFluxLimiterCorrectors` | Limiter sweeps; 0 turns it off | 3 |
| `emptyFlippedCells` | Empty a flipped cell, destroying its solid | `false` |
| `poroProtectSolidInflowFluxTolerance` | Solid inflow [kg/m³/s] above which a cell is not emptied | 1e-12 |
| `dispersedAboveSolidFraction` | Trace below, dispersed above | 1e-8 |
| `connectedAboveSolidFraction` | Dispersed below, connected above | 1e-4; required for DEM |
| `maxSolidFraction` | Packing cap | 0.9999 |
| `dispersedSolidTemperature` | Temperature of dispersed solid | `solid` |
| `solidStateCheckTolerance` | Slack of the checks [solid fraction] | 1e-8 |
| `solidBoundaryPolicy` | What a wrong crossing does | `error` |
| `failOnInvalidSolidState` | Abort on an impossible solid state | `true` |
| `maxSolidTemperature` | Highest credible `Ts` [K] | 1e5 |

### `solidFeed`: hold the bed at a level

A fed bed, such as a gasifier, needs fresh solid at the top of the bed as fast as the bed moves down. The optional `solidFeed` subdictionary of `pyrolysisCoeffs` gives it on the mesh, whatever moves the solid (a set `Us` or the DEM). A `cellZone` marks the feed layer, and its top is the bed level. At the end of each solid step, every cell of the layer whose solid fraction is below the feed's gets fresh solid of the feed's composition and temperature until it reaches it ([#465](https://github.com/trymarz/porousGasificationFoam/issues/465)). Solid is never removed there, so the feed rate is what the bed carries out of the layer. Solid leaves the domain as before, through an outlet patch the solid crosses ([solid boundary conditions](case-fields.md#solid-boundary-conditions)).

```cpp
solidFeed
{
    cellZone    feed;       // from topoSet; one cell layer is enough
    Y           { Ywood 0.9; Ymoisture 0.1; }   // every solid specie, sum 1
    porosity    0.6;        // of a freshly filled cell
    T           400;        // [K]
}
```

The run stops at start-up if the zone is missing, a specie is not named, `Y` does not sum to 1 or the feed's solid fraction is above `maxSolidFraction`. Each step that feeds prints a `solid feed:` line with the mass and enthalpy it added, and the `solid mass budget` line counts the mass fed. The fed enthalpy is `Cp(T)·T` per kilogram, as through a declaring patch. Example and balance check: [`canonical/conservation/meshFeed`](../tutorials/cases/canonical/conservation/meshFeed/). Read by [`volPyrolysis/solidFeed/solidFeed.C`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/solidFeed/solidFeed.C).

### `columnSolidVelocity`: a bed that follows the solid left

Without DEM, `Us` is the field read from `0/Us`, fixed in time. A fixed `Us` cannot let the bed slump into cells whose char has burnt, so a gasifier bed empties below its air ports. The optional `columnSolidVelocity` subdictionary of `pyrolysisCoeffs` sets `Us` each step instead ([#494](https://github.com/trymarz/porousGasificationFoam/issues/494)): the bed descends only as fast as solid below is used up or withdrawn, so emptied cells refill from above.

```
columnSolidVelocity
{
    packedEnvelopeFraction 0.9;      // the bed's packing, in particle volume
    relaxationTime        20;        // s
    withdrawalVelocity    2e-5;      // m/s, at the bottom of each column
    direction             (0 0 -1);  // optional; default g
}
```

The bed is counted in particle volume, the solid mass of each specie over its `rhoApparent` (envelope density), so char that keeps much of its particle size is not taken for empty space; every solid specie needs a `rhoApparent`. Each column of cells is swept from its bottom face up: the particle volume entering a cell from above is what leaves it below, plus what its chemistry removed, plus what brings it back to the packing within `relaxationTime`. A packing equal to the fresh feed's particle fraction leaves the fresh layer as it comes in. The top face takes whatever feed the bed needs, with the composition of the top patch's `Yi`. The equation and keys are in the banner of [`volPyrolysis/columnSolidVelocity/columnSolidVelocity.H`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/columnSolidVelocity/columnSolidVelocity.H). The solid flux limiter still applies its donor and receiver limits to the flux it sets.

Assumptions: the solid moves only along the columns (no lateral motion, no wall friction), and a cell slumps within `relaxationTime`. The cells must line up in columns along `direction` (a blockMesh grid) and the case runs on one rank; the run stops at start-up otherwise. Example: [`rectangleGasifier`](../tutorials/cases/rectangleGasifier/constant/pyrolysisProperties); balance check: [`canonical/conservation/columnSolidVelocity`](../tutorials/cases/canonical/conservation/columnSolidVelocity/).

<details>
<summary>Old keys</summary>

`equilibrium` still works as `frozenTemperature` but prints a warning. `criticalPorosity`, `minPorosity`, `solidStateTolerance` and `gasTemperatureBelowCriticalPorosity` stop the run and name their replacement in `solidRegimes`; `connectedAboveSolidFraction` is 1 − `criticalPorosity`, and `maxSolidFraction` is 1 − `minPorosity`. `reactionDeltaMin` is read, but no code uses it. `bedCollapse`, `replenish` and `collapseMovesSolidMass` set to `true` stop the run: the bed collapse was removed in [#407](https://github.com/trymarz/porousGasificationFoam/issues/407), and its code is at the git tag `archive/bed-collapse`; set to `false` they are ignored.

</details>

Example: [`canonical/pyrolysis`](../tutorials/cases/canonical/pyrolysis/constant/pyrolysisProperties). Read by [`pyrolysisModels/pyrolysisModel/`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/); `solidRegimes` by [`volPyrolysis/solidState/solidState.C`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/solidState/solidState.C), and with DEM by [`DEM/connectedBelowPorosity.H`](../porousGasificationMedia/DEM/connectedBelowPorosity.H).

[← Back to the case reference](case-reference.md) · [table of contents](README.md)
