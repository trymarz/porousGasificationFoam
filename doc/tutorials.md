# Tutorials

The cases under `tutorials/cases/`, one row per case or family. `pgf copy --list` lists them, `pgf copy <case>` copies one out of the checkout, and `pgf run` runs the copy ([case guide → your first case](case-guide.md#your-first-case)). A case with its own README is the home of what that case shows; the row links to it.

Start with the cases at the top of the table: they show what PGF does. The cases further down are small test cases, each checking one feature.

"Tested" says whether an automatic regression test checks a case's results ([regression testing](regression-testing.md)):
- `fast`: checked on every pull request (`applications/test/regression/cases.list`).
- `convergence`: a mesh-refinement study, run by hand (same list).
- `dem`: DEM cases, run by hand with a `--yade` build (`cases_yade.list`).
- `no`: the case runs, but nothing checks its results.

### Showcase cases

Tested: `no`.

| Case | What it is |
|---|---|
| `gasifier/` | Fixed-bed gasifier, full reactive flow |
| `macroTGA_688K/`, `macroTGA_879K/` | Macro-scale TGA at 688 K / 879 K; `*_fine/` on a finer mesh |
| `macroTGA_experimentalData/` | TGA compared with experimental data |
| `microTGA/` | Micro-scale TGA with radiation; `Allrun` makes a MeanTemp and a P1 variant |
| `flatPlate/` | Flat plate reactive flow |
| `biomassPressureDrop/` | Pressure drop through a biomass bed |
| `solidAdvection/` | Solid advection |

### DEM cases

All need a `--yade` build. Tested: `dem`, except `shrinkingBedDEM/` (`no`). Start a new DEM case from [`MicroTGA-DEM_lambdaDotApparentVolume/`](../tutorials/cases/MicroTGA-DEM_lambdaDotApparentVolume/README.md).

| Case | What it is |
|---|---|
| `MicroTGA-DEM_lambdaDot*` | DEM-coupled micro TGA, one per `lambdaDot` model |
| [`MicroTGA-DEM_charCO2/`](../tutorials/cases/MicroTGA-DEM_charCO2/README.md) | The DEM template with its bed turned into char gasifying in CO₂ |
| `shrinkingBedDEM/` | A 2-D column with one reactive layer under `apparentVolume`: the spheres shrink and the bed above settles |

`MicroTGA-DEM_lambdaDot_common/` and `DEM_common/` hold input the DEM cases share; they are not cases.

### Test cases

Small cases, each checking one feature. Tested: `fast`.

| Case | What it is |
|---|---|
| `canonical/*` | Single-feature cases: pyrolysis, gasification, radiation, enthalpy, Darcy, Forchheimer, … |
| `charOnlyMoveCases/` | Moving char, no reactions: solid inlets, boundary policy, start-up checks |
| `prescribedUsCases/*` | Prescribed solid velocity: converging, diverging, shear, vortex, compaction, … |

In `charOnlyMoveCases/`, `serial` is the small fast case and `parallel` runs it on 4 processes (tested: `no`). `serial_m2` and `serial_m4` are `serial` on 2× and 4× finer meshes (tested: `convergence`).

### Other files

- `tutorials/experimental/` holds DEM cases that are kept but not tested or supported: `simple_line_case/` (a DEM-coupled 1-D packed line, pyrolysing) and `MicroTGA-DEM_Us_UsInterp/` (a long `UsInterp` demonstration run). Both need a `--yade` build.
- `tutorials/CleanAllCases.sh` runs every case's `Allclean` (nested cases included) and exits non-zero if any fails.

## Case families

Some cases share files with the other cases in their directory (their family), through links. Copy them with `pgf copy`, not `cp`: it copies the shared files too. How a family shares files: [regression testing → case families](regression-testing.md#case-families).

## Related pages

- [Case guide](case-guide.md): setting up your own case from one of these.
- [Case reference](case-reference.md): every field and dictionary.
- [Regression testing](regression-testing.md): the test tiers that run them.
- [All documentation](README.md)
