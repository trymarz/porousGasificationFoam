# Case reference

This page lists the fields and files a PGF case adds to a normal OpenFOAM case, and what their keys do. The sections follow the order in which you build a case, with the DEM files last. Each snippet explains its keys in comments; the text below it explains how they work together.

Each section ends with the source that reads the file; the full key list and the defaults are there. Source paths are under `porousGasificationMedia/` unless they start with `porousGasificationFoam/`. The [case guide](case-guide.md) shows how to put a case together, and [theory](theory.md) explains what the quantities mean physically.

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

`porousGasificationFoam/createFields.H` and the models that own each field read these fields.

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

`pyrolysisModels/pyrolysisModel/volPyrolysis/solidDiagnostics/` checks these at start-up and during the run.

## `constant/solidThermophysicalProperties`

This file lists the solid components and the properties of each pure material.

```cpp
thermoType solidMixtureThermo<constHeterogeneous>;  // property model, see below

solidComponents         // each needs a Y<name> field in 0/
(
    ash wood
);

woodCoeffs              // one <name>Coeffs per component
{
    transport       { K           0.341; }              // conductivity [W/m/K]
    thermodynamics  { Cp          1800;  Hf -1.04e6; }  // [J/kg/K], [J/kg]
    density         { rho         1050; rhoApparent 630; }
        // rho:         skeletal density, the material without its pores [kg/m³]
        // rhoApparent: one particle with its pores [kg/m³]; optional
    // kappa, sigmaS, emissivity: optional radiation properties, 0 when absent
};

ashCoeffs { ... }
```

`rho` and `rhoApparent` are different densities ([theory → notation](theory.md#notation)), and mixing them up is a common error ([why it matters](case-guide.md#solid-thermophysical-properties-skeletal-density-not-bulk)).

The `thermoType` picks how Cp and the conductivity depend on temperature. There are three variants (`HGSSolidMixtureThermos.C`):

| Variant | Cp(T) | Transport | Notes |
|---|---|---|---|
| `constHeterogeneous` | constant | constant | Simplest, adequate for most cases |
| `expoHeterogeneous` | `C0·(T/Tref)^n0` | `K0·(T/Tref)^n0` | T-dependent Cp and K |
| `linearHeterogeneous` | constant | `K0 + A·T` | T-dependent K |

Each variant takes its own keys in `transport` and `thermodynamics`. `expoHeterogeneous` needs `C0`, `n0`, `Tref` and `Hf` in `thermodynamics` and `K0`, `n0`, `Tref` in `transport`. `linearHeterogeneous` needs `K0` and `A` in `transport`.

`thermophysicalModels/HGSSolidThermo/` reads the component list; `thermophysicalModels/solid/` (`transport/`, `thermo/`, `rhoType/`, `radiation/`) reads each component's keys.

## `constant/chemistryProperties`

This file sets the solid chemistry: the gas species the solid exchanges, the solid reactions, and how they are solved.

```cpp
chemistry           on;

solidChemistryType
{
    solver              solidOde;
    method              ODESolidHeterogeneousChemistryModel;
    solidThermoType     const<constRad<constThermo<constRho>>>;
}

initialChemicalTimeStep 1e-5;            // first chemistry sub-step [s]

solidReactionEnergyFromEnthalpy false;   // true = use Hf, false = use heatReact
stoichiometricReactions false;           // true = mass-conserving stoichiometry
diffusionLimitedReactions true;          // enable mass-transfer limitation
showRelativeReactionRates false;         // print the relative reaction rates
solidChemistryTimeStepControl false;     // true + adjustTimeStep: cap Δt by the solid chemistry

solidOdeCoeffs
{
    solver      seulex;                  // ODE integrator
    maxSteps    10000;                   // optional; most integration steps
}

species  // Pyrolysis gas names (must match gas species fields in 0/)
(
    CO N2 O2
);

solidReactions
(
    // Format (3 lines per reaction):
    // irreversibleSolidArrheniusHeterogeneousReaction
    // wood + 1.25 O2 = 0.5 ash + 1.75 CO
    // (5.61e9 1.96e4 300 -6.22e6 1.0 1.0)
    //  A      Ta     Tcrit heatOfReaction n1 n2 ...
);
```

Each reaction's third line holds its parameters:

| Parameter | Meaning | Units |
|---|---|---|
| `A` | Pre-exponential factor | varies |
| `Ta` | Activation temperature `Ea/R` | [K] |
| `Tcrit` | Minimum temperature for reaction | [K] |
| `heatOfReaction` | Heat released/absorbed (<0 = exothermic), per kg of solid substrate | [J/kg] |
| `n1, n2, ...` | Reaction order for each LHS species in order | — |

**Rates.** Rates are per kg of solid substrate, and every coefficient is a mass per kg of solid substrate. [Theory → solid reaction rates](theory.md#solid-reaction-rates) explains what that means for a coefficient on a lone solid, for gas substrates and under `diffusionLimitedReactions`.

**Reaction heat.** The heat comes either from the components' `Hf` or from each reaction's `heatOfReaction`, as `solidReactionEnergyFromEnthalpy` picks ([theory → reaction heat](theory.md#energy)). It defaults to `true` in the code; the tutorials mostly set `false`. [Case guide → heat of reaction](case-guide.md#heat-of-reaction-at-reaction-temperature) says which `heatOfReaction` value to give.

**Time step.** `solidChemistryTimeStepControl` lets the solid chemistry shorten the time step. `porousGasificationFoam/readChemistryTimeControls.H` reads it, and step 1 of the [code map](code-map.md#per-time-step-flow) says what the cap does.

Three more keys are read but no code uses them: `gasChemistryTimeStepControl` (`readChemistryTimeControls.H`), `maxChemicalTimeStep` (`basicPorousChemistryModel.C`) and `Treact` (`ODESolidHeterogeneousChemistryModel.C`). `chemistrySolver` is an older name for `solver` in `solidChemistryType`.

`species` and `solidReactions` may also sit in a file that `chemistryProperties` pulls in with `#include`; some tutorials keep them in `constant/reactions` this way.

Gas-phase reactions are separate from all of this. They go through OpenFOAM's `CombustionModel` (`porousGasificationFoam/createFields.H`), set up by `chemistryType`, `odeCoeffs`, the gas `reactions` and, where a case has one, `constant/combustionProperties`. Their keys are OpenFOAM's, as in its `reactingFoam` tutorials.

`thermophysicalModels/porousSolidChemistryModel/` (`basicPorousChemistryModel`, `ODESolidHeterogeneousChemistryModel`) reads this file. `thermophysicalModels/HGSSolidMixtureThermo/` also reads `species` and `solidReactions`, and `thermophysicalModels/solid/specieTransfer/` reads `diffusionLimitedReactions`.

## `constant/pyrolysisProperties`

This file turns the solid model on and sets how the solid exchanges heat, moves, and is checked during the run.

```cpp
active          true;
heterogeneousPyrolysisModel  volPyrolysis;

pyrolysisCoeffs
{
    subintegrateHeatTransfer true;       // exact gas–solid heat relaxation over Δt
    frozenTemperature       false;       // optional; true: no energy solve
    bedCollapse             false;       // solid above an emptied cell falls into it
    replenish               false;       // collapse keeps the top full: fresh fuel

    solidRegimes                         // optional; the defaults are shown
    {
        dispersedAboveSolidFraction  1e-8;    // trace below, dispersed above
        connectedAboveSolidFraction  1e-4;    // dispersed below, connected above
        maxSolidFraction             0.9999;  // packing cap
        dispersedSolidTemperature    solid;   // solid | gas
    }
    solidStateCheckTolerance 1e-8;       // optional; slack of the checks
    solidBoundaryPolicy     error;       // optional: error | warn | ignore
}
```

**Heat.** The gas and the solid exchange heat at the rate the [heat transfer model](#constantheattransferproperties) gives. With `subintegrateHeatTransfer` the exchange is the exact relaxation of the two temperatures over the time step, which stays stable when the exchange is fast. `frozenTemperature true` solves no energy equation at all ([theory](theory.md#energy)). The old key `equilibrium` still works but prints a deprecation warning.

**Solid regimes.** Each cell's solid fraction puts it in one of four regimes, and each regime switches parts of the model on or off ([theory → solid regimes](theory.md#solid-regimes)). The thresholds must nest, `dispersedAboveSolidFraction` < `connectedAboveSolidFraction` < `maxSolidFraction` < 1, or the run stops at start-up. DEM cases must set `connectedAboveSolidFraction`.

The log prints the regimes with their values at start-up. Every write time holds `solidRegime` (0 empty, 1 trace, 2 dispersed, 3 connected) and `solidPresent` (1 where α > 0), both as at the start of the step. Colour by `solidRegime` in ParaView to see the regimes.

`solidRegimes` replaced four older keys: `criticalPorosity`, `minPorosity`, `solidStateTolerance` and `gasTemperatureBelowCriticalPorosity`. They now stop the run with the exact replacement. `connectedAboveSolidFraction` is 1 − `criticalPorosity`, and `maxSolidFraction` is 1 − `minPorosity`.

**Checks.** The solver checks the solid state as it goes. `solidStateCheckTolerance` is the slack, in solid fraction, that these checks and the limiter report allow. It changes no result, only whether a run warns or aborts. `solidBoundaryPolicy` covers solid crossing a patch it should not ([solid boundary conditions](#solid-boundary-conditions)): `error` (the default) stops the run, `warn` reports it once per patch, and `ignore` says nothing.

**More keys.** A few more `pyrolysisCoeffs` keys are not in the snippet. Each is read, with its default, in the file named above it, under `pyrolysisModels/pyrolysisModel/`:

```cpp
// volPyrolysis/porosityRecovery/porosityRecovery.C
emptyFlippedCells            // empty a flipped cell, destroying its solid
poroProtectSolidInflowFluxTolerance  // solid inflow [kg/m³/s] above which a cell is not emptied
// volPyrolysis/bedCollapse/bedCollapse.C
collapseMovesSolidMass       // collapse moves the solid mass, not only the porosity
// volPyrolysis/solidFluxLimiter/solidFluxLimiter.C
advectSolidFields            // false: the solid changes by chemistry only
nSolidFluxLimiterCorrectors  // limiter sweeps; 0 turns the limiter off
// volPyrolysis/solidDiagnostics/solidDiagnostics.C
failOnInvalidSolidState      // abort where an impossible solid state appears
maxSolidTemperature          // highest credible Ts [K]
// heterogeneousPyrolysisModel/heterogeneousPyrolysisModel.C
reactionDeltaMin             // read, but no code uses it
```

`pyrolysisModels/pyrolysisModel/heterogeneousPyrolysisModel/` and `volPyrolysis/` read this file; `volPyrolysis/solidState/solidState.C` reads `solidRegimes`, and with DEM `DEM/connectedBelowPorosity.H` reads `connectedAboveSolidFraction`.

## `constant/heatTransferProperties`

### Description

This file sets how fast heat passes between the gas and the solid: the volumetric coefficient `h_v` [W/m³/K] in the solid and gas energy equations ([theory → energy](theory.md#energy)). Every case needs it. There are three models:

- `constCONV` takes `h_v = h · SAV` from two given constants: `h` per area of solid surface, and `SAV`, that area per volume.
- `cylinderCONV` treats the solid as parallel cylinders and `pipeCONV` treats the pores as parallel pipes. Both compute `h` from a Nusselt number and `SAV` from the porosity, so they need only the starting radius.

### Usage

```cpp
heatTransferModel   constCONV;   // constCONV, cylinderCONV or pipeCONV

Parameters
{
    // Mandatory entries (constCONV)
    h       8;      // Heat transfer coefficient [W/m²/K]
    SAV     468;    // Solid surface area per volume [1/m]

    // Mandatory entries (cylinderCONV)
    // cylinderRadius  1e-3;   // Starting cylinder radius [m]

    // Mandatory entries (pipeCONV)
    // pipeRadius      1e-3;   // Starting pipe radius [m]
}
```

| Property | Description | Type | Required | Default |
|---|---|---|---|---|
| `heatTransferModel` | Model name | word | yes | - |
| `h` | Coefficient [W/m²/K] | scalar | `constCONV` | - |
| `SAV` | Area per volume [1/m] | scalar | `constCONV` | - |
| `cylinderRadius` | Radius [m] | scalar | `cylinderCONV` | - |
| `pipeRadius` | Radius [m] | scalar | `pipeCONV` | - |

### Further information

- **Tutorials:** every tutorial with this file uses `constCONV`, e.g. [`macroTGA_688K`](../tutorials/cases/macroTGA_688K/constant/heatTransferProperties).
- **Source code:** [`thermophysicalModels/solid/heatTransfer/`](../porousGasificationMedia/thermophysicalModels/solid/heatTransfer/)

## `constant/specieTransferProperties`

This file sets how fast gas species reach the solid surface. It is read only when `diffusionLimitedReactions true`. The models are `constST`, `cylinderST` and `pipeST`.

```cpp
specieTransferModel constST;
Parameters
{
    h       0.017;    // Mass transfer coefficient [m/s]
    SAV     468;      // Specific surface area [1/m]
}
```

As for heat, `constST` uses `h · SAV` [1/s]. `cylinderST` also needs `cylinderRadius` and `pipeST` needs `pipeRadius` [m] in `Parameters`.

`thermophysicalModels/solid/specieTransfer/` reads this file.

## `constant/porosityProperties` (optional)

This file adds the Forchheimer term to the momentum sink ([theory → momentum](theory.md#gas)).

```cpp
forchheimerCoeff 3.21e6;   // one scalar for the whole mesh; 0 without the file
```

Without the file, only the Darcy term `μ·Df·U` applies. Unlike `Df`, which is a per-cell field, `forchheimerCoeff` is one scalar for the whole mesh. It matters for fast flow through coarse beds; for slow flow in a fine porous medium the Darcy term is usually enough.

`fieldPorosityModel/fieldPorosityModel.C` reads this file.

## `constant/radiationProperties`

This file sets up radiation in the gas and the solid.

```cpp
radiation       on;
heterogeneousRadiationModel  heterogeneousP1;
solverFreq 1;

heterogeneousAbsorptionEmissionModel heterogeneousConstantAbsorptionEmission;
heterogeneousConstantAbsorptionEmissionCoeffs
{
    a               a  [ 0 -1  0 0 0 0 0 ] 0;       // Gas absorption coefficient [1/m]
    as              as [ 0 -1  0 0 0 0 0 ] 0;       // Solid absorption coefficient [1/m]
    borderAs        borderAs [ 0 -1  0 0 0 0 0 ] 180; // Surface absorption [1/m]
    E               E  [ 1 -1 -3 0 0 0 0 ] 0.0;     // Extra constant gas sink [W/m3]
    borderL         borderL  [ 0 1 0 0 0 0 0 ] 1.5e-3; // Surface layer [m]
}
```

[Theory → radiation](theory.md#energy) explains what the gas receives under `heterogeneousP1` and the role of `E`. Leave `E` at 0 unless you mean to remove heat. The [case guide](case-guide.md#radiation-parameters-are-the-hardest-to-source) says how to source the coefficients.

`radiationModels/heterogeneousRadiationModels/` reads this file, and `radiationModels/heterogeneousAbsorptionEmissionModels/` reads the coefficients.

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

## `constant/yadeProperties`

This file turns the DEM coupling on.

```cpp
active          true;   // false, or no file: the case runs without DEM
coupler         pgf;    // optional; the only coupler, any other value stops the run
```

`active true` needs a `WITH_YADE` build (`pgf build --yade`), and `pgf run` then picks that build without asking. A build without YADE never reads this file, so it runs the case without DEM and gives no error.

`porousGasificationFoam/createDEMFields.H` reads this file.

## `constant/lambdaDict`

This file sets what PGF sends back to YADE about each body's size, and how the DEM data are smoothed onto the mesh. It is read only when the DEM coupling is active. [DEM coupling](theory-DEM.md) explains what each mode sends and why, and [DEM exchange](dem-exchange.md) describes the exchange.

```cpp
lambdaMode      exactDifferential;  // constant | exactDifferential | apparentVolume

// -- lambdaMode constant
lambdaValue     0.0;         // [m/s]  fixed lambdaDot everywhere

// -- lambdaMode exactDifferential; both coefficients default to 0.0 and may
//    take either sign
dlambdaOverDTs             1e-6;    // [m/K]     dlambda/dTs
dlambdaOverDYmi            2.5e-6;  // [m^4/kg]  dlambda/dYm_i, one value for
                                    //           every solid specie...
// dlambdaOverDYmi { char 2.5e-6; wood 1e-6; }  // ...or per specie, keyed by
                                    //           solidComponents name; species
                                    //           left out read 0.0

// -- lambdaMode apparentVolume: lambdaDot is the dimensionless factor r that
//    YADE multiplies lambda by once per exchange (1 = no change); needs each
//    specie's rhoApparent, all species count as structural
minSolidVolume             1e-6;    // [-] V_old below this: r = 1 (optional)
minVolumeRatio             1e-6;    // [-] floor on 1 + dV/V_old (optional)

// -- Us interpolation (UsDEM -> Us), consumed by lambdaDotModel
interpolateUs              true;
interpolationMode          laplaceSetValues;  // laplaceAnchored | laplaceSetValues
solidPorosityCutoff        1;       // interpolateUs false only: Us = 0 at/above it
nLaplaceSetValuesCorrectors 0;
demVelocityAnchorCoeff     1e6;     // laplaceAnchored only
backgroundUsAnchorCoeff    1e-12;   // laplaceAnchored only
nUsInterpolationCorrectors 1;       // laplaceAnchored only

// -- lambda interpolation (lambdaDEM -> lambda), same two strategies
interpolateLambda          true;
lambdaInterpolationMode    laplaceSetValues;
lambdaBackgroundValue      1.0;     // [m] value held outside the solid region
nLaplaceSetValuesLambdaCorrectors 0;
demLambdaAnchorCoeff       1e6;     // laplaceAnchored only
backgroundLambdaAnchorCoeff 1e-12;  // laplaceAnchored only
nLambdaInterpolationCorrectors 1;   // laplaceAnchored only
```

**The mode.** `lambdaMode` defaults to `constant` when the key is absent. Leaving every `exactDifferential` coefficient at its `0.0` default gives `lambdaDot = 0`, which is why there is no separate "off" mode. The comment above the class in `DEM/lambdaDotModels/exactDifferentialLambdaDot/exactDifferentialLambdaDot.H` gives the equations and the dimensions of the coefficients. [Case guide → starting values](case-guide.md#starting-values-for-exactdifferential) helps you choose a value.

**The smoothing.** YADE gives a velocity and a size only in cells that hold bodies. The two interpolation solves fill the solid cells between them, so `Us` and `lambda` are continuous over the solid. `laplaceSetValues` pins the cells with bodies and the cells outside the solid to their values; `laplaceAnchored` ties them there with the anchor coefficients instead.

Each solve looks up its linear-solver controls under `system/fvSolution`'s `solvers` by the name of the field it smooths, `Us` or `lambda`. When the entry is absent, it falls back to in-code controls (`smoothSolver`/`symGaussSeidel`, `tolerance 1e-6`, `relTol 0.01`). The name `UsDEMInterpolation` is not consulted. The DEM tutorials have a `Us` entry; none has a `lambda` entry, so the `lambda` solve uses the built-in settings.

**Time.** `system/controlDict` alone sets a coupled run's time. [DEM exchange → Keeping time](dem-exchange.md#keeping-time) gives the step ratio each `lambdaMode` needs.

`DEM/lambdaDotModel.C` (the mode and how the DEM fields are smoothed onto the mesh), `porousGasificationFoam/createYadeCoupling.H` (the mode), `DEM/interpolationModels/` (the smoothing keys) and `pyrolysisModels/pyrolysisModel/volPyrolysis/demCoupling/` (which model computes `lambdaDot`) read this file. The models are in `DEM/lambdaDotModels/`.

All pages are listed in the [table of contents](README.md).
