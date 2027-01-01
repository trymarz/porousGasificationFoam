# Case fields and boundaries

This page lists the fields a PGF case needs in `0/`, and how the solid's boundary conditions decide where solid may enter or leave. It is part of the [case reference](case-reference.md). Source paths are under `porousGasificationMedia/` unless they start with `porousGasificationFoam/`.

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
| `Df` | Darcy resistance tensor; not read with `resistanceModel Ergun` |
| `<gasName>` (e.g. `O2`, `N2`, `CO`) | Gas species mass fractions; a species without its own file takes `Ydefault` |
| `Y<solidName>` (e.g. `Ywood`, `Yash`) | Solid species mass fractions, one per `solidComponents` name |
| `Ydefault` | Default field for unmatched gas species (set to 0) |
| `Y0Default` | Template for `Y<solidName>0`; read only when a `Y<solidName>0` file is absent, and its values are recomputed at start-up (`ODESolidHeterogeneousChemistryModel.C`) |

All of them are `volScalarField`, except `U` (`volVectorField`) and `Df` (`volTensorField`). Solid species have no default field: every solid component needs its own `Y<solidName>` (`basicSolidMixture.C`).

The *Darcy resistance* `Df` sets how hard it is for the gas to flow through the solid: it is the inverse of the solid's permeability [1/m²]. For an isotropic bed, use a diagonal tensor such as `(1e9 0 0 0 1e9 0 0 0 1e9)`; the tutorials use `1e9` to `1.6e11`.

`Df` acts only in cells that hold solid (`porosityF` below 1), so its value in gas-only cells does not matter. It does not scale with porosity, so a nearly empty cell gets the full resistance, and it does not change in time (`fieldPorosityModel/fieldPorosityModel.C`). For a bed that burns away, use the [`Ergun` model](case-transport.md#constantporosityproperties-optional) instead.

Set it uniform, or with `setFields` for zones of different permeability ([tips → initial porosity](case-tips.md#biomass-distribution-initial-porosityf)).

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

**Where solid may enter.** Only through a declaring patch whose fixed `Yi` sum to more than zero. Anything else would make up solid that is not there:

- through an inheriting patch, it would copy the face cell's mass and enthalpy in;
- through faces whose fixed `Yi` sum to zero, it would bring enthalpy without mass.

**What the fixed `Yi` may sum to.** To 1, or to zero while no solid enters, e.g. at an inlet fed later. With any other sum the run warns and normalises them.

**Walls.** Solid must neither enter nor leave through a patch of mesh type `wall` (in `blockMeshDict`): give it `Us` `slip` or `fixedValue (0 0 0)`. A wall the solid does not cross needs no fixed `Yi`: use `zeroGradient`. Declare inlets and outlets as `type patch`.

**Feeding inside the domain.** Solid can also be added by a feed layer that holds the bed at a level ([`solidFeed`](case-pyrolysis.md#solidfeed-hold-the-bed-at-a-level)); a bed fed that way needs no declaring patch.

When solid does cross a patch it should not, `solidBoundaryPolicy` in [`pyrolysisProperties`](case-pyrolysis.md#constantpyrolysisproperties) decides what happens. The log lists the declaring, inheriting and wall patches at start-up.

<details>
<summary>When a crossing counts and is reported</summary>

A crossing counts once it exceeds `solidStateCheckTolerance` of the face cell's volume in a step.

Solid moving in from a trace or empty face cell carries no mass, so through an inheriting patch it is not reported. Through a declaring patch whose fixed `Yi` sum to zero, or through a wall that declares, it is reported whatever the face cell holds.

</details>

Checked at start-up and during the run by [`pyrolysisModels/pyrolysisModel/volPyrolysis/solidDiagnostics/`](../porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/solidDiagnostics/).

[← Back to the case reference](case-reference.md) · [table of contents](README.md)
