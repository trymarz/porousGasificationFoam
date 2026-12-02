# Case reference

A PGF case is a normal OpenFOAM case with a few extra fields and files for the solid. This page goes through them in the order you set up a case, with the DEM files last. The [case guide](case-guide.md) shows how to put a case together, and [theory](theory.md) explains what the quantities mean physically.

| File | Needed | What it sets |
|---|---|---|
| [`solidThermophysicalProperties`](#constantsolidthermophysicalproperties) | always | the solid components and their material data |
| [`chemistryProperties`](#constantchemistryproperties) | always | the solid reactions and how they are solved |
| [`pyrolysisProperties`](#constantpyrolysisproperties) | always | the solid model: heat, movement, regimes, checks |
| [`heatTransferProperties`](#constantheattransferproperties) | always | heat exchange between gas and solid |
| [`specieTransferProperties`](#constantspecietransferproperties) | with `diffusionLimitedReactions` | how fast gas reaches the solid surface |
| [`porosityProperties`](#constantporosityproperties-optional) | optional | the Forchheimer flow resistance |
| [`radiationProperties`](#constantradiationproperties) | always | radiation in the gas and the solid |
| [`yadeProperties`](#constantyadeproperties) | DEM only | turns the DEM coupling on |
| [`lambdaDict`](#constantlambdadict) | DEM only | what PGF sends back to YADE |

Each section says what the file is for, shows an example, and lists the keys with their defaults. "Required" in the Default column means the run stops without the key; a model name there means only that model needs it. The last line of each section names a tutorial that uses the file and the source that reads it. Source paths are under `porousGasificationMedia/` unless they start with `porousGasificationFoam/`.

## Required initial fields

Besides the usual gas fields, the solid needs its own temperature `Ts`, its composition `Y<solidName>`, and the porosity `porosityF`, which sets each phase's share of a cell. A case needs these fields in `0/` (`0.orig/` in the tutorials):

| Field | What it holds |
|---|---|
| `p` | Pressure [Pa] |
| `U` | Velocity [m/s] |
| `T` | Gas temperature [K] |
| `Ts` | Solid temperature [K] |
| `porosityF` | Porosity (0 = solid, 1 = gas) |
| `porosityF0` | Initial porosity (archival copy) |
| `Df` | Darcy resistance tensor |
| `<gasName>` (e.g. `O2`, `N2`, `CO`) | Gas species mass fractions; a species without its own file takes `Ydefault` |
| `Y<solidName>` (e.g. `Ywood`, `Yash`) | Solid species mass fractions, one per `solidComponents` name |
| `Ydefault` | Default field for unmatched gas species (set to 0) |
| `Y0Default` | Template for `Y<solidName>0`; read only when a `Y<solidName>0` file is absent, and its values are recomputed at start-up (`ODESolidHeterogeneousChemistryModel.C`) |

All of them are `volScalarField`, except `U` (`volVectorField`) and `Df` (`volTensorField`). Solid species have no default field: every solid component needs its own `Y<solidName>` (`basicSolidMixture.C`).

The *Darcy resistance* `Df` sets how hard it is for the gas to flow through the solid: it is the inverse of the solid's permeability [1/m²]. For an isotropic bed, use a diagonal tensor such as `(1e9 0 0 0 1e9 0 0 0 1e9)`; the tutorials use `1e9` to `1.6e11`. `Df` acts only in cells that hold solid (`porosityF` below 1), so its value in gas-only cells does not matter. It does not scale with porosity, so a nearly empty cell gets the full resistance, and it does not change in time (`fieldPorosityModel/fieldPorosityModel.C`). Set it uniform, or with `setFields` for zones of different permeability ([case guide → initial porosity](case-guide.md#biomass-distribution-initial-porosityf)).

A few fields are optional, and each has a fallback:

| Field | What it holds | Without the file |
|---|---|---|
| `rhos` (`volScalarField`) | Solid density [kg/m³] | read if present (`HGSSolidThermo.C`) |
| `Us` (`volVectorField`) | Solid velocity [m/s] | zero. Without DEM it is fixed in time; with DEM it comes from YADE each step |
| `anisotropyK` (`volTensorField`) | Multiplier on the solid conductivity, `K_eff = K · (1−φ) · anisotropyK` | the unit tensor |

A case with radiation also needs `G`. For a DEM case, start from the template case ([case guide → a DEM case](case-guide.md#setting-up-a-dem-case)).

Read by [`porousGasificationFoam/createFields.H`](../porousGasificationFoam/createFields.H) and the models that own each field.

## Solid boundary conditions

The solid's boundary conditions decide where solid may enter or leave the domain. Solid crossing a patch carries mass (`Ym`, from the `Y<solidName>` boundary conditions) and enthalpy (`solidH`, from the `Ts` boundary condition). So a patch either **declares** the solid state or **inherits** it from the face cell:

| Solid `Yi` on the patch | `Ts` on the patch | Meaning |
|---|---|---|
| all fixedValue | fixedValue | declares: solid may enter with this composition and temperature (an inlet) |
| none fixed | fixedValue | inherits the composition; a heated wall |
| none fixed | not fixed | inherits everything; a wall or an outlet |
| some fixed, or all fixed without `Ts` | | rejected at start-up |

Solid may enter only through a declaring patch whose fixed `Yi` sum to more than zero. Anything else would make up solid that is not there: solid entering an inheriting patch would copy the face cell's mass and enthalpy in, and solid entering faces whose fixed `Yi` sum to zero would bring enthalpy without mass. Fixed `Yi` may still sum to zero while no solid enters, e.g. an inlet fed later. If they sum to neither zero nor 1, the run warns and normalises them. A wall the solid does not cross needs no fixed `Yi`: use `zeroGradient`.

Solid must neither enter nor leave through a patch of mesh type `wall` (in `blockMeshDict`): give it `Us` `slip` or `fixedValue (0 0 0)`. Declare inlets and outlets as `type patch`.

When solid does cross a patch it should not, `solidBoundaryPolicy` in [`pyrolysisProperties`](#constantpyrolysisproperties) decides what happens. The log lists the declaring, inheriting and wall patches at start-up.

<details>
<summary>When a crossing counts and is reported</summary>

A crossing counts once it exceeds `solidStateCheckTolerance` of the face cell's volume in a step. Solid moving in from a trace or empty face cell carries no mass, so through an inheriting patch it is not reported. Through a declaring patch whose fixed `Yi` sum to zero, or through a wall that declares, it is reported whatever the face cell holds.

</details>

Checked at start-up and during the run by [`pyrolysisModels/pyrolysisModel/volPyrolysis/solidDiagnostics/`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/solidDiagnostics/).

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
    thermodynamics  { Cp 1800; Hf -1.04e6; }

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
| `Hf` | Heat of formation [J/kg] | required |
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

Rates are per kg of solid substrate, and every coefficient is a mass per kg of solid substrate. [Theory → solid reaction rates](theory.md#solid-reaction-rates) explains what that means for a coefficient on a lone solid, for gas substrates and under `diffusionLimitedReactions`, which also needs [`specieTransferProperties`](#constantspecietransferproperties).

The reaction heat comes either from the components' `Hf` or from each reaction's `heatOfReaction`, as `solidReactionEnergyFromEnthalpy` picks ([theory → reaction heat](theory.md#energy)). The tutorials mostly set `false`, and [case guide → heat of reaction](case-guide.md#heat-of-reaction-at-reaction-temperature) says which `heatOfReaction` value to give. `solidChemistryTimeStepControl` lets the solid chemistry shorten the time step when `adjustTimeStep` is on; step 1 of the [code map](code-map.md#per-time-step-flow) says what the cap does.

Gas reactions are separate from all of this. They go through OpenFOAM's `CombustionModel`, set up by `chemistryType`, `odeCoeffs`, the gas `reactions` and, where a case has one, `constant/combustionProperties`. Their keys are OpenFOAM's, as in its `reactingFoam` tutorials.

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
| `solidReactionEnergyFromEnthalpy` | `true`: heat from `Hf`; `false`: from `heatOfReaction` | `true` |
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

`chemistrySolver` is an older name for `solver`. `gasChemistryTimeStepControl`, `maxChemicalTimeStep` and `Treact` are read, but no code uses them.

</details>

Example: [`canonical/pyrolysis`](../tutorials/cases/canonical/pyrolysis/constant/chemistryProperties), which takes `species` from an included [`constant/reactions`](../tutorials/cases/canonical/pyrolysis/constant/reactions). Read by [`thermophysicalModels/porousSolidChemistryModel/`](../porousGasificationMedia/thermophysicalModels/porousSolidChemistryModel/); the reactions by [`thermophysicalModels/solid/reaction/`](../porousGasificationMedia/thermophysicalModels/solid/reaction/), the time-step key by [`readChemistryTimeControls.H`](../porousGasificationFoam/readChemistryTimeControls.H).

## `constant/pyrolysisProperties`

This file turns the solid model on and sets how the solid exchanges heat, moves, and is checked during the run. Only `active` and `heterogeneousPyrolysisModel` are required; every key in `pyrolysisCoeffs` has a default.

The gas and the solid exchange heat at the rate the [heat transfer model](#constantheattransferproperties) gives. With `subintegrateHeatTransfer` the exchange is the exact relaxation of the two temperatures over the time step, which stays stable when the exchange is fast. `frozenTemperature true` solves no energy equation at all ([theory](theory.md#energy)).

Each cell's solid fraction puts it in one of four *solid regimes*, and each regime switches parts of the model on or off ([theory → solid regimes](theory.md#solid-regimes)). The thresholds in `solidRegimes` must nest, `dispersedAboveSolidFraction` < `connectedAboveSolidFraction` < `maxSolidFraction` < 1, or the run stops at start-up. DEM cases must set `connectedAboveSolidFraction`; without it they stop at start-up. The log prints the regimes with their values at start-up. Every write time holds `solidRegime` (0 empty, 1 trace, 2 dispersed, 3 connected) and `solidPresent` (1 where α > 0), both as at the start of the step; colour by `solidRegime` in ParaView to see the regimes.

The solver checks the solid state as it goes. `solidStateCheckTolerance` is the slack, in solid fraction, that these checks and the limiter report allow. It changes no result, only whether a run warns or aborts. `solidBoundaryPolicy` covers solid crossing a patch it should not ([solid boundary conditions](#solid-boundary-conditions)): `error` stops the run, `warn` reports it once per patch, and `ignore` says nothing.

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
    bedCollapse                 false;
    replenish                   false;
    collapseMovesSolidMass      false;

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
| `bedCollapse` | Solid above an emptied cell falls into it | `false` |
| `replenish` | Collapse keeps the top full: fresh fuel | `false` |
| `collapseMovesSolidMass` | Collapse moves the mass, not only the porosity | `false` |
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

<details>
<summary>Old keys</summary>

`equilibrium` still works as `frozenTemperature` but prints a warning. `criticalPorosity`, `minPorosity`, `solidStateTolerance` and `gasTemperatureBelowCriticalPorosity` stop the run and name their replacement in `solidRegimes`; `connectedAboveSolidFraction` is 1 − `criticalPorosity`, and `maxSolidFraction` is 1 − `minPorosity`. `reactionDeltaMin` is read, but no code uses it.

</details>

Example: [`canonical/pyrolysis`](../tutorials/cases/canonical/pyrolysis/constant/pyrolysisProperties). Read by [`pyrolysisModels/pyrolysisModel/`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/); `solidRegimes` by [`volPyrolysis/solidState/solidState.C`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/solidState/solidState.C), and with DEM by [`DEM/connectedBelowPorosity.H`](../porousGasificationMedia/DEM/connectedBelowPorosity.H).

## `constant/heatTransferProperties`

This file sets how fast heat passes between the gas and the solid: the volumetric coefficient `h_v` [W/m³/K] in the solid and gas energy equations ([theory → energy](theory.md#energy)). Every case needs it.

`constCONV` takes `h_v = h · SAV` from two given constants: `h` per area of solid surface, and `SAV`, that area per volume. Every tutorial that has this file uses it. The other two models compute both from the geometry: `cylinderCONV` treats the solid as parallel cylinders, `pipeCONV` the pores as parallel pipes. They take `h` from a Nusselt number and `SAV` from the porosity, so they need only the starting radius.

```cpp
heatTransferModel   constCONV;   // or cylinderCONV, pipeCONV

Parameters
{
    // constCONV
    h       8;
    SAV     468;

    // cylinderCONV, instead of h and SAV
    // cylinderRadius  1e-3;

    // pipeCONV, instead of h and SAV
    // pipeRadius      1e-3;
}
```

| Key | What it is | Default |
|---|---|---|
| `heatTransferModel` | Model name | required |
| `h` | Heat transfer coefficient [W/m²/K] | `constCONV` |
| `SAV` | Solid surface area per volume [1/m] | `constCONV` |
| `cylinderRadius` | Starting cylinder radius [m] | `cylinderCONV` |
| `pipeRadius` | Starting pipe radius [m] | `pipeCONV` |

Example: [`macroTGA_688K`](../tutorials/cases/macroTGA_688K/constant/heatTransferProperties). Read by [`thermophysicalModels/solid/heatTransfer/`](../porousGasificationMedia/thermophysicalModels/solid/heatTransfer/).

## `constant/specieTransferProperties`

This file sets how fast gas species reach the solid surface: the volumetric coefficient `h · SAV` [1/s] that limits a heterogeneous reaction under `diffusionLimitedReactions true` in [`chemistryProperties`](#constantchemistryproperties) ([theory → solid reaction rates](theory.md#solid-reaction-rates)). Without that switch the file is never read.

The models mirror those for heat. `constST` takes `h` and `SAV` as two given constants. `cylinderST` treats the solid as parallel cylinders and `pipeST` the pores as parallel pipes; both compute the coefficient per cell from the porosity, so they need only the starting radius.

```cpp
specieTransferModel constST;   // or cylinderST, pipeST

Parameters
{
    // constST
    h       0.017;
    SAV     468;

    // cylinderST, instead of h and SAV
    // cylinderRadius  1e-3;

    // pipeST, instead of h and SAV
    // pipeRadius      1e-3;
}
```

| Key | What it is | Default |
|---|---|---|
| `specieTransferModel` | Model name | required |
| `h` | Mass transfer coefficient [m/s] | `constST` |
| `SAV` | Solid surface area per volume [1/m] | `constST` |
| `cylinderRadius` | Starting cylinder radius [m] | `cylinderST` |
| `pipeRadius` | Starting pipe radius [m] | `pipeST` |

Example: [`solidAdvection`](../tutorials/cases/solidAdvection/constant/specieTransferProperties) uses `constST` with `diffusionLimitedReactions true`; no tutorial uses `cylinderST` or `pipeST`. Read by [`thermophysicalModels/solid/specieTransfer/`](../porousGasificationMedia/thermophysicalModels/solid/specieTransfer/).

## `constant/porosityProperties` (optional)

This file adds the Forchheimer term to the gas momentum sink ([theory → momentum](theory.md#gas)). Without it only the Darcy term `μ·Df·U` applies, and the log says so. The term matters for fast flow through coarse beds; for slow flow in a fine porous medium the Darcy term is usually enough.

The file holds one key, `forchheimerCoeff` (default 0): one value for the whole mesh, unlike the per-cell `Df`.

```cpp
forchheimerCoeff 3.21e6;
```

Example: [`biomassPressureDrop/p04`](../tutorials/cases/biomassPressureDrop/p04/constant/porosityProperties). Read by [`fieldPorosityModel/fieldPorosityModel.C`](../porousGasificationMedia/fieldPorosityModel/fieldPorosityModel.C).

## `constant/radiationProperties`

This file sets up radiation in the gas and the solid ([theory → energy](theory.md#energy)). Every case needs it, and most tutorials set `none`, which turns radiation off and reads no other key. Of the two radiating models, `heterogeneousP1` solves the P1 equation for the incident radiation `G`, and `heterogeneousMeanTemp` solves no equation: it sets `G` everywhere from the mean temperature of the boundary.

Both radiating models need a `0/G` field, an absorption-emission model and a scatter model. The [case guide](case-guide.md#radiation-parameters-are-the-hardest-to-source) says how to source the coefficients, and [theory → radiation](theory.md#energy) explains what the gas receives under `heterogeneousP1` and the role of `E`.

```cpp
heterogeneousRadiationModel  heterogeneousP1;   // or heterogeneousMeanTemp, none

// heterogeneousP1 and heterogeneousMeanTemp only
radiation       on;
solverFreq      1;

heterogeneousAbsorptionEmissionModel heterogeneousConstantAbsorptionEmission;
heterogeneousConstantAbsorptionEmissionCoeffs
{
    a               a        [ 0 -1  0 0 0 0 0 ] 0;
    as              as       [ 0 -1  0 0 0 0 0 ] 0;
    borderAs        borderAs [ 0 -1  0 0 0 0 0 ] 180;
    E               E        [ 1 -1 -3 0 0 0 0 ] 0;
    borderL         borderL  [ 0  1  0 0 0 0 0 ] 1.5e-3;
}

scatterModel    constantScatter;   // or none
sigma           sigma [ 0 -1 0 0 0 0 0 ] 1;   // constantScatter
C               C     [ 0  0 0 0 0 0 0 ] 1;
```

The coefficients `a` to `borderL`, `sigma` and `C` are dimensioned values, as shown. "Constant" in the table means `heterogeneousConstantAbsorptionEmission`.

| Key | What it is | Default |
|---|---|---|
| `heterogeneousRadiationModel` | Model name | required |
| `radiation` | Radiation on or off | `on` |
| `solverFreq` | Solve radiation every this many time steps | 1 |
| `heterogeneousAbsorptionEmissionModel` | `heterogeneousConstantAbsorptionEmission` or `heterogeneousNoAbsorptionEmission` | P1, MeanTemp |
| `a` | Gas absorption coefficient [1/m] | constant |
| `as` | Solid absorption coefficient [1/m] | constant |
| `borderAs` | Absorption at the solid surface [1/m] | constant |
| `E` | Extra constant gas sink [W/m³]; leave at 0 unless you mean to remove heat | constant |
| `borderL` | Thickness of the surface layer [m] | constant |
| `scatterModel` | `constantScatter` or `none` | P1, MeanTemp |
| `sigma` | Scattering coefficient [1/m] | `constantScatter` |
| `C` | Linear-anisotropic phase function coefficient | `constantScatter` |
| `sootModel` | OpenFOAM soot model | `none` |

`sigma` and `C` may also sit in a `constantScatterCoeffs` subdictionary. A `heterogeneousP1Coeffs` or `heterogeneousMeanTempCoeffs` entry, and `absorptionEmissionModel`, are not used.

Examples: [`canonical/radiation`](../tutorials/cases/canonical/radiation/constant/radiationProperties) (P1) and [`canonical/meanTemp`](../tutorials/cases/canonical/meanTemp/constant/radiationProperties) (MeanTemp). Read by [`radiationModels/heterogeneousRadiationModels/`](../porousGasificationMedia/radiationModels/heterogeneousRadiationModels/) and, for the coefficients, [`radiationModels/heterogeneousAbsorptionEmissionModels/`](../porousGasificationMedia/radiationModels/heterogeneousAbsorptionEmissionModels/).

## `system/` files: key settings

A PGF case uses the usual OpenFOAM `system/` files. These settings matter most:

```cpp
// system/fvSolution
solvers
{
    Ts    { solver PCG; preconditioner DIC; tolerance 1e-10; } // tight, for stability
    Ys    { solver PBiCG; preconditioner DILU; }              // solid species transport
}

PIMPLE
{
    momentumPredictor   yes;
    nOuterCorrectors    2;
    nCorrectors         2;
    nNonOrthogonalCorrectors 0;    // required by the solid model
}

// system/fvSchemes
divSchemes { div(phiSolid) Gauss upwind; }   // transport of the solid itself

// system/controlDict
application     porousGasificationFoam;
adjustTimeStep  yes;
maxCo           5;          // Courant number limit (fluid)
maxDi           5000;       // Diffusion number limit (solid); required
```

The solid model solves `Ts` and the solid species as `Ys`, so both need a solver entry in `fvSolution`, and `Ts` needs a tight tolerance (1e-10) for stability. A `rhos` entry, found in some tutorials, is not used.

`div(phiSolid)` in `fvSchemes` is the scheme of the solid's own transport, used in `pyrolysisModels/pyrolysisModel/volPyrolysis/` by `porosityRecovery/porosityRecovery.C`, `solidSpeciesTransport/solidSpeciesTransport.C` and `solidFluxLimiter/solidFluxLimiter.C`. Most tutorials use `upwind`; others use `SuperBee` or `limitedLinear`.

`maxDi` and `nNonOrthogonalCorrectors` have no default, so the run stops at start-up without them. Step 1 of the [code map → per-time-step flow](code-map.md#per-time-step-flow) explains how `maxCo` and `maxDi` set Δt.

Example: [`canonical/pyrolysis/system`](../tutorials/cases/canonical/pyrolysis/system/). [`volPyrolysis/volPyrolysis.C`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/volPyrolysis.C) reads `maxDi` and `nNonOrthogonalCorrectors`.

## `constant/yadeProperties`

This file turns the DEM coupling on ([DEM coupling](theory-DEM.md#the-idea)). It is optional: without it, or with `active false`, the case runs without DEM. `active true` needs a `WITH_YADE` build (`pgf build --yade`), and `pgf run` then picks that build without asking. A build without YADE runs the case without DEM and gives no error.

```cpp
active          true;
coupler         pgf;
```

`active` defaults to `false`. `coupler` defaults to `pgf`, the only coupler; any other value stops the run.

Example: [`MicroTGA-DEM_lambdaDotApparentVolume`](../tutorials/cases/MicroTGA-DEM_lambdaDotApparentVolume/constant/yadeProperties), and the other DEM cases in [tutorials](tutorials.md). Read by [`porousGasificationFoam/createDEMFields.H`](../porousGasificationFoam/createDEMFields.H) and [`volPyrolysis/demCoupling/demCoupling.C`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/demCoupling/demCoupling.C).

## `constant/lambdaDict`

This file sets what PGF sends back to YADE about each body's size, and how the DEM data are smoothed onto the mesh. It is read only when the DEM coupling is active. [DEM coupling](theory-DEM.md) explains what each mode sends and why, and [DEM exchange](dem-exchange.md) describes the exchange. `system/controlDict` alone sets a coupled run's time; [DEM exchange → Keeping time](dem-exchange.md#keeping-time) gives the step ratio each `lambdaMode` needs.

`lambdaMode` picks one of three models, and its keys are read only under that mode:

- `constant` sends a fixed `lambdaDot` everywhere.
- `exactDifferential` sends `lambdaDot` from how fast `Ts` and each solid specie's mass change. With both coefficients at their `0.0` default it sends `lambdaDot = 0`, so there is no separate "off" mode. The comment above the class in `DEM/lambdaDotModels/exactDifferentialLambdaDot/exactDifferentialLambdaDot.H` gives the equations, and the [case guide](case-guide.md#starting-values-for-exactdifferential) helps you choose a value.
- `apparentVolume` sends the factor `r` that YADE multiplies λ by once per exchange (1 = no change). It needs `rhoApparent` for every solid specie, and counts all species as structural.

Where the solid counts as connected is set in `pyrolysisProperties` by `solidRegimes/connectedAboveSolidFraction`, which a DEM case needs.

```cpp
lambdaMode      exactDifferential;   // or constant, apparentVolume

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
| `lambdaValue` | Fixed `lambdaDot` [m/s] | 0 |
| `dlambdaOverDTs` | dλ/dTs [m/K], either sign | 0 |
| `dlambdaOverDYmi` | dλ/dYm_i [m⁴/kg], either sign; one value for every solid specie, or a dictionary keyed by `solidComponents` name | 0 |
| `minSolidVolume` | Below this old solid volume, `r = 1` | 1e-6 |
| `minVolumeRatio` | Floor on `1 + dV/V_old`; must be > 0 | 1e-6 |

YADE gives a velocity and a size only in cells that hold bodies. Two interpolation solves fill the solid cells between them, so `Us` and `lambda` are continuous over the solid. `laplaceSetValues` pins the cells with bodies and the cells outside the solid to their values; `laplaceAnchored` ties them there with the anchor coefficients instead. Each solve takes its linear-solver controls from the `Us` or `lambda` entry under `solvers` in `system/fvSolution`. Without that entry it uses `smoothSolver`/`symGaussSeidel`, `tolerance 1e-6`, `relTol 0.01`; the DEM tutorials have a `Us` entry but no `lambda` entry.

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

[← Back to the table of contents](README.md)
