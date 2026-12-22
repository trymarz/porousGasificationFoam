# Case reference

A PGF case is a normal OpenFOAM case with a few extra fields and files for the solid. This page is the map: the table below names each file and the page that describes it, in the order you set up a case. The [case guide](case-guide.md) shows how to put a case together, and [theory](theory.md) explains what the quantities mean physically.

| File | Needed | What it sets |
|---|---|---|
| [Fields in `0/`](case-fields.md#required-initial-fields) | always | the initial gas and solid state |
| [Solid boundary conditions](case-fields.md#solid-boundary-conditions) | always | where solid may enter or leave |
| [`solidThermophysicalProperties`](case-solid.md#constantsolidthermophysicalproperties) | always | the solid components and their material data |
| [`chemistryProperties`](case-solid.md#constantchemistryproperties) | always | the solid reactions and how they are solved |
| [`pyrolysisProperties`](case-pyrolysis.md#constantpyrolysisproperties) | always | the solid model: heat, movement, regimes, checks |
| [`heatTransferProperties`](case-transport.md#constantheattransferproperties) | always | heat exchange between gas and solid |
| [`specieTransferProperties`](case-transport.md#constantspecietransferproperties) | with `diffusionLimitedReactions` | how fast gas reaches the solid surface |
| [`porosityProperties`](case-transport.md#constantporosityproperties-optional) | optional | the Forchheimer flow resistance |
| [`radiationProperties`](case-transport.md#constantradiationproperties) | always | radiation in the gas and the solid |
| [`system/` settings](case-transport.md#system-files-key-settings) | always | the solver settings PGF needs |
| [`yadeProperties`](case-dem.md#constantyadeproperties) | DEM only | turns the DEM coupling on |
| [`lambdaDict`](case-dem.md#constantlambdadict) | DEM only | what PGF sends back to YADE |

The files are on five pages: [case fields and boundaries](case-fields.md), [solid and chemistry files](case-solid.md), [the solid model file](case-pyrolysis.md), [heat, flow and radiation files](case-transport.md) and [DEM case files](case-dem.md). Each section there shows an example file, lists its keys with their defaults, and names a tutorial that uses it and the source that reads it.

[← Back to the table of contents](README.md)
