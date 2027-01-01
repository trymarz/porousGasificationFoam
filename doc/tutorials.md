# Tutorials

PGF comes with example cases that you can copy, run and change. Each one is a complete OpenFOAM case, and together they walk from a single wood particle to a full gasifier.

A good first path through them:

1. **See one effect on its own.** Pick a [single-feature case](#single-feature-cases) such as `canonical/pyrolysis`: a tiny mesh, a short run, and one part of the solver to look at.
2. **Heat a real sample.** `microTGA` heats a small wood sample the way a thermogravimetric analyser does; `macroTGA_*` puts a wood sphere in a hot furnace, and you can compare it with measured temperatures and mass loss.
3. **Run a reactor.** `gasifier` and `rectangleGasifier` bring flow, reactions, radiation and a moving or burning bed together.
4. **Let particles move the solid.** The [DEM cases](#dem-cases) hand the solid's motion to YADE.

To try a case, copy it out of the checkout with `pgf copy <case>`, then run the copy with `pgf run` ([case guide → your first case](case-guide.md#your-first-case)). `pgf copy --list` lists every case with its line from the tables below, so each table doubles as a short index.

---

### Showcase cases

These are the cases to start with if you want to see what PGF is for. Each one solves a complete problem, from a sample in a lab instrument to a working reactor.

| Case | What it models |
|---|---|
| `gasifier/` | A fixed-bed gasifier: air flows up through a wood bed lit at its top |
| `rectangleGasifier/` | A plain 2D downdraft gasifier: the wood bed sinks as it burns away below, O₂ enters from both side walls |
| `macroTGA_*` | A wood sphere heating up and pyrolysing in a furnace at 688 K or 879 K; `_fine` on a finer mesh |
| `microTGA/` | A small wood sample in a thermogravimetric analyser, heated at 10 K/min |
| `flatPlate/` | Air flowing along a flat plate covered by a porous layer, cold and hot, without reactions |
| `biomassPressureDrop/` | Gas flowing through a biomass bed at five flow rates, to give the pressure drop |

**Run time.** The gasifier, macroTGA and microTGA cases run on 4 MPI ranks. They simulate 400 s (macroTGA at 879 K) to 4000 s (gasifier, microTGA) of physical time.

**Two radiation models.** `microTGA` runs twice, once with each radiation model (MeanTemp and P1), so you can compare them.

**Comparing with experiments.** The macroTGA cases reproduce a validation from the [PGF paper](https://doi.org/10.1016/j.cpc.2022.108407): dry maple spheres heated in a furnace, measured by Park, Atreya and Baum (Combustion and Flame 157, 2010).

<details>
<summary>Where the measured data are, and how to compare with them</summary>

`tutorials/cases/macroTGA_experimentalData/` holds their measured surface and centre temperatures and the mass loss, with error bars. The cases write probes at the sphere's centre and near its surface, so you can plot your results against these files; PGF does not plot them for you. The `_fine` cases run the same setup on a finer mesh.

</details>

---

### DEM cases

In these cases the mesh still carries the gas and the chemistry, but YADE moves the solid as particles: as the wood shrinks and burns, the particles settle and the bed above them follows. They need a `--yade` build ([installing the DEM coupling](install-dem.md)). To set up your own DEM case, start from `MicroTGA-DEM_lambdaDotApparentVolume/`.

| Case | What it models |
|---|---|
| `MicroTGA-DEM_lambdaDot*` | A small bed of linked wood particles pyrolysing; one case per setting in `constant/lambdaDict` |
| `MicroTGA-DEM_charCO2/` | The MicroTGA-DEM bed as char, gasifying in CO₂ at 1273 K |
| `MicroTGA-DEM_resume/` | `MicroTGA-DEM_lambdaDotTemperature`, stopped halfway and resumed ([Stop and resume](dem-exchange.md#stop-and-resume)) |
| `shrinkingBedDEM/` | A column of particles with one reacting layer: the layer shrinks and the bed above settles |
| `rectangleGasifierDEM/` | `rectangleGasifier` with the full DEM scaffold: spheres move the bed, the mesh removes spheres where the solid stops being connected, a parked pool refills the top, a mesh feed layer holds the bed level |

Two of these cases have a README that explains the setup: [MicroTGA-DEM_lambdaDotApparentVolume](../tutorials/cases/MicroTGA-DEM_lambdaDotApparentVolume/README.md) and [MicroTGA-DEM_charCO2](../tutorials/cases/MicroTGA-DEM_charCO2/README.md). `MicroTGA-DEM_lambdaDot_common/` and `DEM_common/` hold files the DEM cases share; they are not cases.

---

### Single-feature cases

When you want to understand one piece of the solver, or check that a change to your own case behaves, start from one of these. They are small and quick, and each one shows a single part of the solver. PGF's automatic tests run most of them to check that the solver still works ([regression testing](regression-testing.md), for developers).

| Case | What it shows |
|---|---|
| `canonical/*` | One feature each on a tiny mesh: pyrolysis, gasification, radiation, Darcy, Forchheimer and Ergun flow, gas inertia in a bed, … |
| `solidAdvection/` | A band of char carried across the domain at a set solid velocity |
| `charOnlyMoveCases/` | Char moving through the domain without reactions: solid inlets, boundary rules, start-up checks |
| `prescribedUsCases/*` | Char moved by a set solid velocity: converging, diverging, shear, vortices, compaction |

`charOnlyMoveCases/parallel` is the exception: it is not quick. It runs on 4 MPI ranks for 10 000 time steps and takes many hours (one test run reached t = 5.7 of 10 after 5 h 40 min). The tests do not run it; see [regression testing → limitations](regression-testing.md#limitations) for why.

---

### Other files

- `tutorials/experimental/` holds two DEM cases that are kept but not tested or supported: `simple_line_case/` (a thin column of particles, pyrolysing) and `MicroTGA-DEM_Us_UsInterp/` (a long run of the MicroTGA-DEM setup). Both need a `--yade` build.
- `tutorials/CleanAllCases.sh` runs every case's `Allclean` and stops with an error if any of them fails.

## Case families

Some cases share files with the other cases in their directory, their *family*, through links. Copy them with `pgf copy`, not `cp`: it copies the shared files too. How a family shares files: [regression testing → case families](regression-testing.md#case-families).

[← Back to the table of contents](README.md)
