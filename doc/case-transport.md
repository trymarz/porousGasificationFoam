# Heat, flow and radiation files

This page covers how heat and gas species pass between the gas and the solid, the flow resistance of the bed, radiation, and the `system/` settings that matter most for PGF. It is part of the [case reference](case-reference.md).

Each section has the same parts:

- What the file is for, an example, and its keys with their defaults.
- In the Default column, "Required" means the run stops without the key; a model name means only that model needs it.
- A last line naming a tutorial that uses the file and the source that reads it. Source paths are under `porousGasificationMedia/` unless they start with `porousGasificationFoam/`.

## `constant/heatTransferProperties`

This file sets how fast heat passes between the gas and the solid: the volumetric coefficient `h_v` [W/m³/K] in the solid and gas energy equations ([theory → energy](theory-exchange-energy.md)). Every case needs it.

The file picks one of three models:

- **`constCONV`** takes `h_v = h · SAV` from two given constants: `h` per area of solid surface, and `SAV`, that area per m³ of cell. Every tutorial that has this file uses it.
- **`cylinderCONV`** treats the solid as parallel cylinders.
- **`pipeCONV`** treats the pores as parallel pipes.

`cylinderCONV` and `pipeCONV` compute both from the geometry: they take `h` from a Nusselt number and `SAV` from the porosity, so they need only the starting radius.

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
| `SAV` | Solid surface area per m³ of cell [1/m] | `constCONV` |
| `cylinderRadius` | Starting cylinder radius [m] | `cylinderCONV` |
| `pipeRadius` | Starting pipe radius [m] | `pipeCONV` |

Example: [`macroTGA_688K`](../tutorials/cases/macroTGA_688K/constant/heatTransferProperties). Read by [`thermophysicalModels/solid/heatTransfer/`](../porousGasificationMedia/thermophysicalModels/solid/heatTransfer/).

## `constant/specieTransferProperties`

This file sets how fast gas species reach the solid surface: the volumetric coefficient `h · SAV` [1/s] that limits a heterogeneous reaction under `diffusionLimitedReactions true` in [`chemistryProperties`](case-solid.md#constantchemistryproperties) ([theory → solid reaction rates](theory-exchange.md#solid-reaction-rates)). Without that switch the file is never read.

The models mirror those for heat:

- **`constST`** takes `h` and `SAV` as two given constants.
- **`cylinderST`** treats the solid as parallel cylinders.
- **`pipeST`** treats the pores as parallel pipes.

`cylinderST` and `pipeST` both compute the coefficient per cell from the porosity, so they need only the starting radius. They take `h` from a Sherwood number, the mass-transfer twin of the Nusselt number the heat models use. The correlations are in the source comments.

**A Lewis number of 1.** PGF has no species diffusivity, so these two models take the thermal diffusivity, `thermo:alpha/rho`, in its place. That is roughly right for O₂, CO, CO₂ and H₂O in nitrogen. H₂ diffuses about three times faster, so for it the model underestimates the transfer.

**`SAV` of `constST` is per m³ of solid**, the `1 - porosityF` of the cell, which leaves out the pores inside the pieces. For pieces of size `d`, use the outer area:

`SAV = 6/d · rho/rhoApparent`

Take both densities of the solid that reacts, from [`solidThermophysicalProperties`](case-solid.md#constantsolidthermophysicalproperties). For char pieces of 8 mm with `rho 1050` and `rhoApparent 229` this gives 3439 1/m. The area per m³ of bed is several times smaller; if you enter that one, too little gas reaches the char.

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
| `SAV` | Solid surface area per m³ of solid [1/m], not of cell | `constST` |
| `cylinderRadius` | Starting cylinder radius [m] | `cylinderST` |
| `pipeRadius` | Starting pipe radius [m] | `pipeST` |

Example: [`rectangleGasifier`](../tutorials/cases/rectangleGasifier/constant/specieTransferProperties) uses `constST` with `diffusionLimitedReactions true`; no tutorial uses `cylinderST` or `pipeST`. Read by [`thermophysicalModels/solid/specieTransfer/`](../porousGasificationMedia/thermophysicalModels/solid/specieTransfer/).

## `constant/porosityProperties` (optional)

This file chooses how the solid resists the gas, and how the gas carries its momentum through the bed ([theory → momentum](theory.md#gas)). The two choices are independent.

`resistanceModel` has two models:

- **`DarcyForchheimer`** (default) takes a fixed resistance from the field `0/Df`. It fits a porous block or a fine powder whose structure hardly changes. The quadratic Forchheimer term is one value for the whole mesh, and without this file it is zero.
- **`Ergun`** computes the resistance of a bed of pieces from their size and the space between them. It fits a fixed-bed gasifier: a bed that burns away lets more gas through, and fine ash lets less through. It does not read `0/Df`.

`gasInertiaModel` has two models:

- **`superficial`** (default) gives the gas the momentum of its superficial velocity `U`, as if the solid took up no space. It is good enough where the gas is slow or the resistance sets the flow.
- **`interstitial`** uses the speed between the pieces, `U` divided by the voidage. In a bed with 40 % space the gas moves 2.5 times faster than `U` and carries more momentum.

```cpp
resistanceModel  Ergun;         // or DarcyForchheimer
gasInertiaModel  interstitial;  // or superficial

// DarcyForchheimer only
// forchheimerCoeff 3.21e6;

// Ergun only
ErgunCoeffs
{
    A   150;
    B   1.75;
    pieceSize
    {
        wood    8e-3;
        char    8e-3;
        ash     1e-3;
    }
}
```

| Key | What it is | Default |
|---|---|---|
| `resistanceModel` | Model of the resistance | `DarcyForchheimer` |
| `gasInertiaModel` | Model of the inertia | `superficial` |
| `forchheimerCoeff` | Forchheimer coefficient [1/m] (`DarcyForchheimer`) | 0 |
| `ErgunCoeffs/A` | Coefficient of the friction term | 150 |
| `ErgunCoeffs/B` | Coefficient of the term quadratic in speed | 1.75 |
| `ErgunCoeffs/pieceSize` | Size of the pieces of each solid component [m] | `Ergun` |

`Ergun` and `interstitial` also need `rhoApparent` for every solid component ([solid properties](case-solid.md)), because the space between the pieces is not `porosityF`: that one also counts the pores inside them. Moisture counts as a solid component here too; for `Ergun`, give it the size of the wood that holds it.

What `Ergun` leaves out:

- **Pieces that shrink as they burn.** Each solid keeps its `pieceSize`. A bed changes its mean size only through its mix of solids.
- **Gas that pushes pieces away.** A fast jet in a real bed blows a cavity. In PGF the gas does not push the solid, so only a cavity that burns open can form.
- **Looser packing at a wall**, which matters in vessels less than about ten pieces wide.

What to know about `interstitial`:

- **It matters for fast gas in a loose bed.** A 30 m/s jet of cold nitrogen reached a third deeper into a bed with 70 % space than with `superficial`. In a bed with 40 % space the depth was the same, because the resistance decides there. Both are 2-D runs with `Ergun` and 8 mm pieces ([`jetStudy.py`](../applications/test/regression/tools/jetStudy.py)); they compare the two models, not a model with a measurement.
- **A nozzle needs a few cells without solid in front of it.** An inlet patch takes the voidage of its cell, so gas that enters directly into a bed already moves at the speed between the pieces.
- **The gas leaves a bed without loss.** In reality, part of the pressure gained where the space opens is lost in swirls.
- **Use two or more `nOuterCorrectors` if the pressure swings.** With one pass the energy equation takes `dp/dt` from the step before, so pressure waves fade slowly, or even grow where the voidage jumps and little else slows the gas. The [`canonical/gasInertia`](../tutorials/cases/canonical/gasInertia) test uses three.
- **`maxCo` counts `U`,** not the faster speed between the pieces. Lower it if a fast flow in a dense bed becomes unstable.
- **The energy equation keeps the kinetic energy of `U`.** The difference is about 2.4 kJ/kg, or 2 to 3 K, at 30 m/s and 40 % space.
- **No `bounded` scheme for `div(phi,U)`.** It would drop the pressure change where the voidage changes, so the run stops.

Examples: [`biomassPressureDrop/p10`](../tutorials/cases/biomassPressureDrop/p10/constant/porosityProperties) for `DarcyForchheimer`; [`canonical/ergun`](../tutorials/cases/canonical/ergun) writes its file for `Ergun` and [`canonical/gasInertia`](../tutorials/cases/canonical/gasInertia) for `interstitial`. Read by [`flowResistanceModels/`](../porousGasificationMedia/flowResistanceModels/) and [`fieldPorosityModel/`](../porousGasificationMedia/fieldPorosityModel/); the equations are in the banners of `ErgunResistance.H`, `interstitialInertia.H` and `fieldPorosityModel.H`.

## `constant/radiationProperties`

This file sets up radiation in the gas and the solid ([theory → radiation](theory-exchange-energy.md#radiation)). Every case needs it, and most tutorials set `none`, which turns radiation off and reads no other key.

There are two radiating models:

- **`heterogeneousP1`** solves the P1 equation for the incident radiation `G`.
- **`heterogeneousMeanTemp`** solves no equation: it sets `G` everywhere from the mean temperature of the boundary.

Both radiating models need a `0/G` field, an absorption-emission model and a scatter model. The [tips](case-tips.md#radiation-parameters-are-the-hardest-to-source) say how to source the coefficients, and [theory → radiation](theory-exchange-energy.md#radiation) explains what the gas and the solid receive and the role of `E`.

**A wall's `G` and `T` belong together.** `MarshakRadiation` on `G` lets the wall absorb radiation and emit its own at the wall's `T`. That heat must also be in the wall's heat balance, or the wall creates or destroys energy. Two pairs are consistent:

| `0/G` on the wall | `0/T` on the wall | What the wall does |
|---|---|---|
| `zeroGradient` | `externalWallHeatFluxTemperature` without `qr`, or `zeroGradient` | Reflects all radiation; gains and loses heat by conduction only |
| `MarshakRadiation` | `externalWallHeatFluxTemperature` with `qr qr;` and a small `qrRelaxation` | Absorbs and emits; `qr` lags one step, so without the relaxation the wall `T` can swing ([#435](https://github.com/trymarz/porousGasificationFoam/issues/435)) |

A wall held at a fixed `T` stands for an outside heat source or sink, so Marshak is consistent there too. [`rectangleGasifier`](../tutorials/cases/rectangleGasifier/0.orig/G) uses the first pair, and its `checkEnergy.py` shows the radiation each patch takes up ([#585](https://github.com/trymarz/porousGasificationFoam/issues/585)).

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

<details>
<summary>Another place for <code>sigma</code> and <code>C</code>, and entries that are not used</summary>

`sigma` and `C` may also sit in a `constantScatterCoeffs` subdictionary. A `heterogeneousP1Coeffs` or `heterogeneousMeanTempCoeffs` entry, and `absorptionEmissionModel`, are not used.

</details>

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

`div(phiSolid)` in `fvSchemes` is the scheme of the solid's own transport. Most tutorials use `upwind`; others use `SuperBee` or `limitedLinear`.

<details>
<summary>Where <code>div(phiSolid)</code> is used in the source</summary>

It is used in `pyrolysisModels/pyrolysisModel/volPyrolysis/` by `porosityRecovery/porosityRecovery.C`, `solidSpeciesTransport/solidSpeciesTransport.C` and `solidFluxLimiter/solidFluxLimiter.C`.

</details>

`maxDi` and `nNonOrthogonalCorrectors` have no default, so the run stops at start-up without them. Step 1 of the [code map → per-time-step flow](code-map.md#per-time-step-flow) explains how `maxCo` and `maxDi` set Δt.

Example: [`canonical/pyrolysis/system`](../tutorials/cases/canonical/pyrolysis/system/). [`volPyrolysis/volPyrolysis.C`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/volPyrolysis.C) reads `maxDi` and `nNonOrthogonalCorrectors`.

[← Back to the case reference](case-reference.md) · [table of contents](README.md)
