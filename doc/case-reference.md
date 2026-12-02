# Case reference

This page lists the fields and files a PGF case adds to a normal OpenFOAM case, and what their keys do. The sections follow the order in which you build a case, with the DEM files last.

Each file's section is laid out as in the OpenFOAM user guide. **Description** says what the file sets and how its keys work together. **Usage** shows an example and a table of every key, with its type, whether it is required, and its default; a model name under Required means that model needs the key. **Further information** links a tutorial that uses the file and the source that reads it. Source paths in the text are under `porousGasificationMedia/` unless they start with `porousGasificationFoam/`.

The [case guide](case-guide.md) shows how to put a case together, and [theory](theory.md) explains what the quantities mean physically.

---

## Required initial fields

A case needs these fields in `0/` (`0.orig/` in the tutorials).

| Field | Type | Description |
|---|---|---|
| `p` | volScalarField | Pressure [Pa] |
| `U` | volVectorField | Velocity [m/s] |
| `T` | volScalarField | Gas temperature [K] |
| `Ts` | volScalarField | Solid temperature [K] |
| `rhos` | volScalarField | Optional. Solid density [kg/m³] |
| `porosityF` | volScalarField | Porosity (0 = solid, 1 = gas) |
| `porosityF0` | volScalarField | Initial porosity (archival copy) |
| `Df` | volTensorField | Darcy resistance tensor |
| `Us` | volVectorField | Optional. Solid velocity [m/s] |
| `anisotropyK` | volTensorField | Optional. Multiplier on the solid conductivity |
| `<gasName>` (e.g. `O2`, `N2`, `CO`) | volScalarField | Gas species mass fractions; a species without its own file takes `Ydefault` |
| `Y<solidName>` (e.g. `Ywood`, `Yash`) | volScalarField | Solid species mass fractions, one per `solidComponents` name |
| `Ydefault` | volScalarField | Default field for unmatched gas species (set to 0) |
| `Y0Default` | volScalarField | Template for `Y<solidName>0` |
| `YsDefault` | volScalarField | Not read by PGF |

The gas fields are the usual OpenFOAM ones. The solid needs its own temperature `Ts`, its composition `Y<solidName>`, and the porosity `porosityF`, which sets each phase's share of a cell. `Df` sets how hard it is for the gas to flow through the solid: it is the inverse of the solid's permeability [1/m²]. For an isotropic bed, use a diagonal tensor such as `(1e9 0 0 0 1e9 0 0 0 1e9)`; the tutorials use `1e9` to `1.6e11`. `Df` acts only in cells that hold solid (`porosityF` below 1), so its value in gas-only cells does not matter. It does not scale with porosity, so a nearly empty cell gets the full resistance, and it does not change in time (`fieldPorosityModel/fieldPorosityModel.C`). Set it uniform, or with `setFields` for zones of different permeability ([case guide → initial porosity](case-guide.md#biomass-distribution-initial-porosityf)).

Each optional field has a fallback:

- `rhos` is read if present (`HGSSolidThermo.C`).
- `Us` is fixed in time and zero when the file is absent. With DEM it comes from YADE each step.
- `anisotropyK` is the unit tensor when the file is absent. It scales the solid conductivity: `K_eff = K · (1−φ) · anisotropyK`.
- `Y0Default` is read only when a `Y<solidName>0` file is absent; its values are recomputed at start-up (`ODESolidHeterogeneousChemistryModel.C`).

`YsDefault` is not read: every solid component needs its own `Y<solidName>` (`basicSolidMixture.C`). Many tutorials still ship one.

A case with radiation also needs `G`. For a DEM case, start from the template case ([case guide → a DEM case](case-guide.md#setting-up-a-dem-case)).

#### Further information

- **Source code:** [`porousGasificationFoam/createFields.H`](../porousGasificationFoam/createFields.H) and the models that own each field read these fields.

---

## Solid boundary conditions

Solid crossing a patch carries mass (`Ym`, from the `Y<solidName>` boundary conditions) and enthalpy (`solidH`, from the `Ts` boundary condition). A patch therefore either **declares** the solid state or **inherits** it from the face cell:

| Solid `Yi` on the patch | `Ts` on the patch | Meaning |
|---|---|---|
| all fixedValue | fixedValue | declares: solid may enter with this composition and temperature (an inlet) |
| none fixed | fixedValue | inherits the composition; a heated wall |
| none fixed | not fixed | inherits everything; a wall or an outlet |
| some fixed, or all fixed without `Ts` | | rejected at start-up |

Solid may enter only through a declaring patch whose fixed `Yi` sum to more than zero. Anything else would make up solid that is not there:

- Solid entering an inheriting patch would copy the face cell's mass and enthalpy in.
- Solid entering faces whose fixed `Yi` sum to zero would bring enthalpy without mass.

Fixed `Yi` may still sum to zero while no solid enters, e.g. an inlet fed later. If they sum to neither zero nor 1, the run warns and normalises them. A wall the solid does not cross needs no fixed `Yi`: use `zeroGradient`.

Solid must neither enter nor leave through a patch of mesh type `wall` (in `blockMeshDict`): give it `Us` `slip` or `fixedValue (0 0 0)`. Declare inlets and outlets as `type patch`.

When solid does cross a patch it should not, `solidBoundaryPolicy` in [`pyrolysisProperties`](#constantpyrolysisproperties) decides what happens. A crossing counts once it exceeds `solidStateCheckTolerance` of the face cell's volume in a step. Solid moving in from a trace or empty face cell carries no mass, so through an inheriting patch it is not reported. Through a declaring patch whose fixed `Yi` sum to zero, or through a wall that declares, it is reported whatever the face cell holds. The log lists the declaring, inheriting and wall patches at start-up.

#### Further information

- **Source code:** [`pyrolysisModels/pyrolysisModel/volPyrolysis/solidDiagnostics/`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/solidDiagnostics/) checks these at start-up and during the run.

---

## `constant/solidThermophysicalProperties`

#### Description

This file lists the solid components and the properties of each pure material. Every case needs it. Each component has a `<name>Coeffs` dictionary and a `Y<name>` field in `0/`.

`rho` and `rhoApparent` are different densities ([theory → notation](theory.md#notation)), and mixing them up is a common error ([why it matters](case-guide.md#solid-thermophysical-properties-skeletal-density-not-bulk)). `rhoApparent` is used only by DEM cases with `lambdaMode apparentVolume`, which need it for every component.

The `thermoType` picks how Cp and the conductivity K depend on temperature:

- `constHeterogeneous`: both constant. The simplest, and enough for most cases.
- `expoHeterogeneous`: `Cp = C0·(T/Tref)^n0` and `K = K0·(T/Tref)^n0`, each with its own `n0` and `Tref`.
- `linearHeterogeneous`: constant Cp and `K = K0 + A·T`.

#### Usage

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

| Property | Description | Type | Required | Default |
|---|---|---|---|---|
| `thermoType` | Property model | word | yes | - |
| `solidComponents` | Component names | words | yes | - |
| `K` | Conductivity [W/m/K] | scalar | `const` | - |
| `Cp` | Heat capacity [J/kg/K] | scalar | `const`, `linear` | - |
| `Hf` | Heat of formation [J/kg] | scalar | yes | - |
| `K0` | Conductivity at `Tref`, or at 0 K [W/m/K] | scalar | `expo`, `linear` | - |
| `C0` | Heat capacity at `Tref` [J/kg/K] | scalar | `expo` | - |
| `n0` | Exponent | scalar | `expo` | - |
| `Tref` | Reference temperature [K] | scalar | `expo` | - |
| `A` | Conductivity slope [W/m/K²] | scalar | `linear` | - |
| `rho` | Skeletal density [kg/m³] | scalar | yes | - |
| `rhoApparent` | Density of one particle with its pores [kg/m³] | scalar | `apparentVolume` | 0 |
| `kappa` | Radiation absorption | scalar | no | 0 |
| `sigmaS` | Radiation scattering | scalar | no | 0 |
| `emissivity` | Emissivity | scalar | no | 0 |

#### Further information

- **Tutorials:** [`canonical/pyrolysis`](../tutorials/cases/canonical/pyrolysis/constant/solidThermophysicalProperties).
- **Source code:** [`thermophysicalModels/HGSSolidThermo/`](../porousGasificationMedia/thermophysicalModels/HGSSolidThermo/) reads the component list; [`thermophysicalModels/solid/`](../porousGasificationMedia/thermophysicalModels/solid/) reads each component's keys.

---

## `constant/chemistryProperties`

#### Description

This file sets the solid chemistry: the gas species the solid exchanges, the solid reactions, and how they are solved. Every case needs it. With `chemistry off` the solid does not react.

- **Rates.** Rates are per kg of solid substrate, and every coefficient is a mass per kg of solid substrate. [Theory → solid reaction rates](theory.md#solid-reaction-rates) explains what that means for a coefficient on a lone solid, for gas substrates and under `diffusionLimitedReactions`, which also needs [`specieTransferProperties`](#constantspecietransferproperties).

- **Reaction heat.** The heat comes either from the components' `Hf` or from each reaction's `heatOfReaction`, as `solidReactionEnergyFromEnthalpy` picks ([theory → reaction heat](theory.md#energy)). The tutorials mostly set `false`. [Case guide → heat of reaction](case-guide.md#heat-of-reaction-at-reaction-temperature) says which `heatOfReaction` value to give.

- **Time step.** `solidChemistryTimeStepControl` lets the solid chemistry shorten the time step when `adjustTimeStep` is on; step 1 of the [code map](code-map.md#per-time-step-flow) says what the cap does.

- **Gas reactions** are separate from all of this. They go through OpenFOAM's `CombustionModel`, set up by `chemistryType`, `odeCoeffs`, the gas `reactions` and, where a case has one, `constant/combustionProperties`. Their keys are OpenFOAM's, as in its `reactingFoam` tutorials.

#### Usage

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

| Property | Description | Type | Required | Default |
|---|---|---|---|---|
| `chemistry` | Turn the solid chemistry on | bool | yes | - |
| `solver` | Only `solidOde` | word | yes | - |
| `method` | Only `ODESolidHeterogeneousChemistryModel` | word | yes | - |
| `solidThermoType` | Only `const<constRad<constThermo<constRho>>>` | word | yes | - |
| `initialChemicalTimeStep` | First chemistry sub-step [s] | scalar | yes | - |
| `solidReactionEnergyFromEnthalpy` | `true`: heat from `Hf`; `false`: from `heatOfReaction` | bool | no | `true` |
| `stoichiometricReactions` | Mass-conserving stoichiometry | bool | no | `false` |
| `diffusionLimitedReactions` | Limit rates by mass transfer | bool | no | `false` |
| `showRelativeReactionRates` | Print the relative reaction rates | bool | no | `false` |
| `solidChemistryTimeStepControl` | Let the solid chemistry cap Δt | bool | no | `false` |
| `solidOdeCoeffs/solver` | OpenFOAM ODE integrator | word | yes | - |
| `solidOdeCoeffs/maxSteps` | Most integration steps | label | no | 10000 |
| `species` | Gas species the solid exchanges | words | yes | - |
| `solidReactions` | The reactions | list | yes | - |

Each reaction takes three lines: its type, its equation, and its parameters in brackets, `(A Ta Tcrit heatOfReaction n1 n2 …)`:

| Parameter | Description | Unit |
|---|---|---|
| `A` | Pre-exponential factor | varies |
| `Ta` | Activation temperature `Ea/R` | K |
| `Tcrit` | Lowest temperature at which it runs | K |
| `heatOfReaction` | Heat per kg of solid substrate, < 0 exothermic | J/kg |
| `n1, n2, …` | Order for each left-hand species, in order | - |

The type is `irreversibleSolidArrheniusHeterogeneousReaction`, `irreversibleSolidTemperatureArrheniusHeterogeneousReaction`, `irreversibleSolidModArrHeterogeneousReaction` or `irreversibleSolidConstHeterogeneousReaction`. Each name in the equation must be in `solidComponents` or `species`.

`species` and `solidReactions` may also sit in a file that `chemistryProperties` pulls in with `#include`; some tutorials keep them in `constant/reactions` this way.

Old keys: `chemistrySolver` is an older name for `solver`. `gasChemistryTimeStepControl`, `maxChemicalTimeStep` and `Treact` are read, but no code uses them.

#### Further information

- **Tutorials:** [`canonical/pyrolysis`](../tutorials/cases/canonical/pyrolysis/constant/chemistryProperties), which takes `species` from an included [`constant/reactions`](../tutorials/cases/canonical/pyrolysis/constant/reactions).
- **Source code:** [`thermophysicalModels/porousSolidChemistryModel/`](../porousGasificationMedia/thermophysicalModels/porousSolidChemistryModel/); the reactions in [`thermophysicalModels/solid/reaction/`](../porousGasificationMedia/thermophysicalModels/solid/reaction/); the time-step key in [`readChemistryTimeControls.H`](../porousGasificationFoam/readChemistryTimeControls.H).

---

## `constant/pyrolysisProperties`

#### Description

This file turns the solid model on and sets how the solid exchanges heat, moves, and is checked during the run. Only `active` and `heterogeneousPyrolysisModel` are required; every key in `pyrolysisCoeffs` has a default.

- **Heat.** The gas and the solid exchange heat at the rate the [heat transfer model](#constantheattransferproperties) gives. With `subintegrateHeatTransfer` the exchange is the exact relaxation of the two temperatures over the time step, which stays stable when the exchange is fast. `frozenTemperature true` solves no energy equation at all ([theory](theory.md#energy)).

- **Solid regimes.** Each cell's solid fraction puts it in one of four regimes, and each regime switches parts of the model on or off ([theory → solid regimes](theory.md#solid-regimes)). The thresholds must nest, `dispersedAboveSolidFraction` < `connectedAboveSolidFraction` < `maxSolidFraction` < 1, or the run stops at start-up. DEM cases must set `connectedAboveSolidFraction`; without it they stop at start-up.

  The log prints the regimes with their values at start-up. Every write time holds `solidRegime` (0 empty, 1 trace, 2 dispersed, 3 connected) and `solidPresent` (1 where α > 0), both as at the start of the step. Colour by `solidRegime` in ParaView to see the regimes.

- **Checks.** The solver checks the solid state as it goes. `solidStateCheckTolerance` is the slack, in solid fraction, that these checks and the limiter report allow. It changes no result, only whether a run warns or aborts. `solidBoundaryPolicy` covers solid crossing a patch it should not ([solid boundary conditions](#solid-boundary-conditions)): `error` stops the run, `warn` reports it once per patch, and `ignore` says nothing.

#### Usage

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

| Property | Description | Type | Required | Default |
|---|---|---|---|---|
| `active` | Turn the solid model on | bool | yes | - |
| `heterogeneousPyrolysisModel` | Model name; only `volPyrolysis` | word | yes | - |
| `subintegrateHeatTransfer` | Exact heat relaxation over Δt | bool | no | `false` |
| `frozenTemperature` | Solve no energy equation | bool | no | `false` |
| `advectSolidFields` | Move the solid; `false`: chemistry only | bool | no | `true` |
| `nSolidFluxLimiterCorrectors` | Limiter sweeps; 0 turns it off | label | no | 3 |
| `bedCollapse` | Solid above an emptied cell falls into it | bool | no | `false` |
| `replenish` | Collapse keeps the top full: fresh fuel | bool | no | `false` |
| `collapseMovesSolidMass` | Collapse moves the mass, not only the porosity | bool | no | `false` |
| `emptyFlippedCells` | Empty a flipped cell, destroying its solid | bool | no | `false` |
| `poroProtectSolidInflowFluxTolerance` | Solid inflow [kg/m³/s] above which a cell is not emptied | scalar | no | 1e-12 |
| `dispersedAboveSolidFraction` | Trace below, dispersed above | scalar | no | 1e-8 |
| `connectedAboveSolidFraction` | Dispersed below, connected above | scalar | DEM | 1e-4 |
| `maxSolidFraction` | Packing cap | scalar | no | 0.9999 |
| `dispersedSolidTemperature` | Temperature of dispersed solid | word | no | `solid` |
| `solidStateCheckTolerance` | Slack of the checks [solid fraction] | scalar | no | 1e-8 |
| `solidBoundaryPolicy` | What a wrong crossing does | word | no | `error` |
| `failOnInvalidSolidState` | Abort on an impossible solid state | bool | no | `true` |
| `maxSolidTemperature` | Highest credible `Ts` [K] | scalar | no | 1e5 |

Old keys: `equilibrium` still works as `frozenTemperature` but prints a warning. `criticalPorosity`, `minPorosity`, `solidStateTolerance` and `gasTemperatureBelowCriticalPorosity` stop the run and name their replacement in `solidRegimes`; `connectedAboveSolidFraction` is 1 − `criticalPorosity`, and `maxSolidFraction` is 1 − `minPorosity`. `reactionDeltaMin` is read, but no code uses it.

#### Further information

- **Tutorials:** [`canonical/pyrolysis`](../tutorials/cases/canonical/pyrolysis/constant/pyrolysisProperties).
- **Source code:** [`pyrolysisModels/pyrolysisModel/`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/); `solidRegimes` in [`volPyrolysis/solidState/solidState.C`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/solidState/solidState.C), and with DEM in [`DEM/connectedBelowPorosity.H`](../porousGasificationMedia/DEM/connectedBelowPorosity.H).

---

## `constant/heatTransferProperties`

#### Description

This file sets how fast heat passes between the gas and the solid: the volumetric coefficient `h_v` [W/m³/K] in the solid and gas energy equations ([theory → energy](theory.md#energy)). Every case needs it. There are three models:

- `constCONV` takes `h_v = h · SAV` from two given constants: `h` per area of solid surface, and `SAV`, that area per volume.
- `cylinderCONV` treats the solid as parallel cylinders and `pipeCONV` treats the pores as parallel pipes. Both compute `h` from a Nusselt number and `SAV` from the porosity, so they need only the starting radius.

#### Usage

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

| Property | Description | Type | Required | Default |
|---|---|---|---|---|
| `heatTransferModel` | Model name | word | yes | - |
| `h` | Heat transfer coefficient [W/m²/K] | scalar | `constCONV` | - |
| `SAV` | Solid surface area per volume [1/m] | scalar | `constCONV` | - |
| `cylinderRadius` | Starting cylinder radius [m] | scalar | `cylinderCONV` | - |
| `pipeRadius` | Starting pipe radius [m] | scalar | `pipeCONV` | - |

#### Further information

- **Tutorials:** every tutorial with this file uses `constCONV`, e.g. [`macroTGA_688K`](../tutorials/cases/macroTGA_688K/constant/heatTransferProperties).
- **Source code:** [`thermophysicalModels/solid/heatTransfer/`](../porousGasificationMedia/thermophysicalModels/solid/heatTransfer/)

---

## `constant/specieTransferProperties`

#### Description

This file sets how fast gas species reach the solid surface: the volumetric coefficient `h · SAV` [1/s] that limits a heterogeneous reaction under `diffusionLimitedReactions true` in [`chemistryProperties`](#constantchemistryproperties) ([theory → solid reaction rates](theory.md#solid-reaction-rates)). Without that switch the file is never read. The models mirror those for heat:

- `constST` takes `h` and `SAV` as two given constants.
- `cylinderST` treats the solid as parallel cylinders and `pipeST` treats the pores as parallel pipes. Both compute the coefficient per cell from the porosity, so they need only the starting radius.

#### Usage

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

| Property | Description | Type | Required | Default |
|---|---|---|---|---|
| `specieTransferModel` | Model name | word | yes | - |
| `h` | Mass transfer coefficient [m/s] | scalar | `constST` | - |
| `SAV` | Solid surface area per volume [1/m] | scalar | `constST` | - |
| `cylinderRadius` | Starting cylinder radius [m] | scalar | `cylinderST` | - |
| `pipeRadius` | Starting pipe radius [m] | scalar | `pipeST` | - |

#### Further information

- **Tutorials:** [`solidAdvection`](../tutorials/cases/solidAdvection/constant/specieTransferProperties) uses `constST` with `diffusionLimitedReactions true`. No tutorial uses `cylinderST` or `pipeST`.
- **Source code:** [`thermophysicalModels/solid/specieTransfer/`](../porousGasificationMedia/thermophysicalModels/solid/specieTransfer/)

---

## `constant/porosityProperties` (optional)

#### Description

This file adds the Forchheimer term to the gas momentum sink ([theory → momentum](theory.md#gas)). Without it only the Darcy term `μ·Df·U` applies, and the log says so. The term matters for fast flow through coarse beds; for slow flow in a fine porous medium the Darcy term is usually enough.

#### Usage

```cpp
forchheimerCoeff 3.21e6;
```

| Property | Description | Type | Required | Default |
|---|---|---|---|---|
| `forchheimerCoeff` | Forchheimer coefficient, one value for the whole mesh (unlike the per-cell `Df`) | scalar | no | 0 |

#### Further information

- **Tutorials:** [`biomassPressureDrop/p04`](../tutorials/cases/biomassPressureDrop/p04/constant/porosityProperties).
- **Source code:** [`fieldPorosityModel/fieldPorosityModel.C`](../porousGasificationMedia/fieldPorosityModel/fieldPorosityModel.C)

---

## `constant/radiationProperties`

#### Description

This file sets up radiation in the gas and the solid ([theory → energy](theory.md#energy)). Every case needs it. There are three models:

- `none` turns radiation off and reads no other key.
- `heterogeneousP1` solves the P1 equation for the incident radiation `G`.
- `heterogeneousMeanTemp` solves no equation: it sets `G` everywhere from the mean temperature of the boundary.

Both radiating models need a `0/G` field, an absorption-emission model and a scatter model. The [case guide](case-guide.md#radiation-parameters-are-the-hardest-to-source) says how to source the coefficients.

#### Usage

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

| Property | Description | Type | Required | Default |
|---|---|---|---|---|
| `heterogeneousRadiationModel` | Model name | word | yes | - |
| `radiation` | Radiation on or off | switch | no | `on` |
| `solverFreq` | Solve radiation every this many time steps | label | no | 1 |
| `heterogeneousAbsorptionEmissionModel` | `heterogeneousConstantAbsorptionEmission` or `heterogeneousNoAbsorptionEmission` | word | P1, MeanTemp | - |
| `a` | Gas absorption coefficient [1/m] | dimensioned | constant model | - |
| `as` | Solid absorption coefficient [1/m] | dimensioned | constant model | - |
| `borderAs` | Absorption at the solid surface [1/m] | dimensioned | constant model | - |
| `E` | Extra constant gas sink [W/m³]; leave at 0 unless you mean to remove heat | dimensioned | constant model | - |
| `borderL` | Thickness of the surface layer [m] | dimensioned | constant model | - |
| `scatterModel` | `constantScatter` or `none` | word | P1, MeanTemp | - |
| `sigma` | Scattering coefficient [1/m] | dimensioned | `constantScatter` | - |
| `C` | Linear-anisotropic phase function coefficient | dimensioned | `constantScatter` | - |
| `sootModel` | OpenFOAM soot model | word | no | `none` |

`sigma` and `C` may also sit in a `constantScatterCoeffs` subdictionary. A `heterogeneousP1Coeffs` or `heterogeneousMeanTempCoeffs` entry, and `absorptionEmissionModel`, are not used. [Theory → radiation](theory.md#energy) explains what the gas receives under `heterogeneousP1` and the role of `E`.

#### Further information

- **Tutorials:** [`canonical/radiation`](../tutorials/cases/canonical/radiation/constant/radiationProperties) (P1) and [`canonical/meanTemp`](../tutorials/cases/canonical/meanTemp/constant/radiationProperties) (MeanTemp). Most other tutorials use `none`.
- **Source code:** [`radiationModels/heterogeneousRadiationModels/`](../porousGasificationMedia/radiationModels/heterogeneousRadiationModels/) and, for the coefficients, [`radiationModels/heterogeneousAbsorptionEmissionModels/`](../porousGasificationMedia/radiationModels/heterogeneousAbsorptionEmissionModels/)

---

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

- `fvSolution`: the solid model solves `Ts` and the solid species as `Ys`, so both need a solver entry; `Ts` needs a tight tolerance (1e-10) for stability. A `rhos` entry, found in some tutorials, is not used.
- `fvSchemes`: `div(phiSolid)` is the scheme of the solid's own transport, used in `pyrolysisModels/pyrolysisModel/volPyrolysis/` by `porosityRecovery/porosityRecovery.C`, `solidSpeciesTransport/solidSpeciesTransport.C` and `solidFluxLimiter/solidFluxLimiter.C`. Most tutorials use `upwind`; others use `SuperBee` or `limitedLinear`.
- `controlDict` and `PIMPLE`: `maxDi` and `nNonOrthogonalCorrectors` have no default, so the run stops at start-up without them (`volPyrolysis/volPyrolysis.C`). Step 1 of the [code map → per-time-step flow](code-map.md#per-time-step-flow) explains how `maxCo` and `maxDi` set Δt.

#### Further information

- **Tutorials:** [`canonical/pyrolysis/system`](../tutorials/cases/canonical/pyrolysis/system/).
- **Source code:** [`volPyrolysis/volPyrolysis.C`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/volPyrolysis.C) reads `maxDi` and `nNonOrthogonalCorrectors`.

---

## `constant/yadeProperties`

#### Description

This file turns the DEM coupling on ([DEM coupling](theory-DEM.md#the-idea)). It is optional: without it, or with `active false`, the case runs without DEM. `active true` needs a `WITH_YADE` build (`pgf build --yade`), and `pgf run` then picks that build without asking. A build without YADE runs the case without DEM and gives no error.

#### Usage

```cpp
active          true;
coupler         pgf;
```

| Property | Description | Type | Required | Default |
|---|---|---|---|---|
| `active` | Couple to YADE | switch | no | `false` |
| `coupler` | Coupler name; `pgf` is the only one, any other value stops the run | word | no | `pgf` |

#### Further information

- **Tutorials:** [`MicroTGA-DEM_lambdaDotApparentVolume`](../tutorials/cases/MicroTGA-DEM_lambdaDotApparentVolume/constant/yadeProperties), and the other DEM cases in [tutorials](tutorials.md).
- **Source code:** [`porousGasificationFoam/createDEMFields.H`](../porousGasificationFoam/createDEMFields.H) and [`volPyrolysis/demCoupling/demCoupling.C`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/demCoupling/demCoupling.C)

---

## `constant/lambdaDict`

#### Description

This file sets what PGF sends back to YADE about each body's size, and how the DEM data are smoothed onto the mesh. It is read only when the DEM coupling is active. [DEM coupling](theory-DEM.md) explains what each mode sends and why, and [DEM exchange](dem-exchange.md) describes the exchange.

- **The mode.** `lambdaMode` picks one of three models:

  - `constant` sends a fixed `lambdaDot` everywhere.
  - `exactDifferential` sends `lambdaDot` from how fast `Ts` and each solid specie's mass change. With both coefficients at their `0.0` default it sends `lambdaDot = 0`, so there is no separate "off" mode. The comment above the class in `DEM/lambdaDotModels/exactDifferentialLambdaDot/exactDifferentialLambdaDot.H` gives the equations, and the [case guide](case-guide.md#starting-values-for-exactdifferential) helps you choose a value.
  - `apparentVolume` sends the factor `r` that YADE multiplies λ by once per exchange (1 = no change). It needs `rhoApparent` for every solid specie, and counts all species as structural.

- **The smoothing.** YADE gives a velocity and a size only in cells that hold bodies. Two interpolation solves fill the solid cells between them, so `Us` and `lambda` are continuous over the solid. `laplaceSetValues` pins the cells with bodies and the cells outside the solid to their values; `laplaceAnchored` ties them there with the anchor coefficients instead. Each solve takes its linear-solver controls from the `Us` or `lambda` entry under `solvers` in `system/fvSolution`. Without that entry it uses `smoothSolver`/`symGaussSeidel`, `tolerance 1e-6`, `relTol 0.01`; the DEM tutorials have a `Us` entry but no `lambda` entry.

- **Time.** `system/controlDict` alone sets a coupled run's time. [DEM exchange → Keeping time](dem-exchange.md#keeping-time) gives the step ratio each `lambdaMode` needs.

#### Usage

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

| Property | Description | Type | Required | Default |
|---|---|---|---|---|
| `lambdaMode` | Model name | word | no | `constant` |
| `lambdaValue` | Fixed `lambdaDot` [m/s] | scalar | no | 0 |
| `dlambdaOverDTs` | dλ/dTs [m/K], either sign | scalar | no | 0 |
| `dlambdaOverDYmi` | dλ/dYm_i [m⁴/kg], either sign; one value for every solid specie, or a dictionary keyed by `solidComponents` name | scalar or dict | no | 0 |
| `minSolidVolume` | Below this old solid volume, `r = 1` | scalar | no | 1e-6 |
| `minVolumeRatio` | Floor on `1 + dV/V_old`; must be > 0 | scalar | no | 1e-6 |
| `interpolateUs` | Smooth `UsDEM` into `Us` | switch | no | `true` |
| `interpolationMode` | `laplaceSetValues` or `laplaceAnchored` | word | no | `laplaceSetValues` |
| `solidPorosityCutoff` | With `interpolateUs false`: `Us = 0` where `porosityF` is at or above it | scalar | no | 1 |
| `nLaplaceSetValuesCorrectors` | Extra solves, `laplaceSetValues` | label | no | 0 |
| `demVelocityAnchorCoeff` | Anchor in cells with bodies, `laplaceAnchored` | scalar | no | 1e6 |
| `backgroundUsAnchorCoeff` | Anchor outside the solid, `laplaceAnchored` | scalar | no | 1e-12 |
| `nUsInterpolationCorrectors` | Solves, `laplaceAnchored` | label | no | 1 |
| `interpolateLambda` | Smooth `lambdaDEM` into `lambda` | switch | no | `true` |
| `lambdaInterpolationMode` | As `interpolationMode`, for `lambda` | word | no | `laplaceSetValues` |
| `lambdaBackgroundValue` | `lambda` held outside the solid [m] | scalar | no | 1.0 |
| `nLaplaceSetValuesLambdaCorrectors` | As above, for `lambda` | label | no | 0 |
| `demLambdaAnchorCoeff` | As above, for `lambda` | scalar | no | 1e6 |
| `backgroundLambdaAnchorCoeff` | As above, for `lambda` | scalar | no | 1e-12 |
| `nLambdaInterpolationCorrectors` | As above, for `lambda` | label | no | 1 |

The mode keys are read only under their own `lambdaMode`. Where the solid counts as connected is set in `pyrolysisProperties` by `solidRegimes/connectedAboveSolidFraction`, which a DEM case needs.

#### Further information

- **Tutorials:** [`MicroTGA-DEM_lambdaDotApparentVolume`](../tutorials/cases/MicroTGA-DEM_lambdaDotApparentVolume/constant/lambdaDict); the other `MicroTGA-DEM_*` cases use `exactDifferential`.
- **Source code:** [`DEM/lambdaDotModel.C`](../porousGasificationMedia/DEM/lambdaDotModel.C) (the mode and the smoothing switches), [`DEM/lambdaDotModels/`](../porousGasificationMedia/DEM/lambdaDotModels/) (the mode keys), [`DEM/interpolationModels/`](../porousGasificationMedia/DEM/interpolationModels/) (the smoothing keys), [`porousGasificationFoam/createYadeCoupling.H`](../porousGasificationFoam/createYadeCoupling.H) and [`volPyrolysis/demCoupling/`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/demCoupling/)

All pages are listed in the [table of contents](README.md).
