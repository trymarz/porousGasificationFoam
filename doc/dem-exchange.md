# DEM exchange

Once per PGF time step, YADE sends PGF where its DEM bodies are and how fast they move, and PGF sends back how each body's λ changes. This page follows that exchange, step 2 of the [per-time-step flow](code-map.md#per-time-step-flow).

[DEM coupling](theory-DEM.md) explains why the coupling works this way, and the [case guide → Setting up a DEM case](case-guide.md#setting-up-a-dem-case) how to set up and run a coupled case.

## One exchange, step by step

1. **Bodies go up.** YADE sends each body's position, velocity and λ to every OpenFOAM rank whose mesh bounding box holds the body's centre.
2. **Bodies land on the mesh.** Each rank finds the cell holding each body and averages the bodies per cell into `UsDEM` and `lambdaDEM`. These are smoothed over the solid region into `Us` and `lambda` ([`constant/lambdaDict`](case-dem.md#constantlambdadict)). `Us` then moves the solid in this step's solid transport; `lambda` is output only, since YADE owns each body's λ.
3. **λ values go down.** Each rank returns one value per body: the rate `λ̇` or the factor `r`, depending on the [body size model](theory-DEM.md#body-size-models). It is the value the solid step assembled in the previous time step, because this step's solid step has not run yet. Cells that are almost all gas (`porosityF ≥ 1 − connectedAboveSolidFraction`, from `solidRegimes` in `pyrolysisProperties`) send the neutral value, 0 for a rate and 1 for `r`.
4. **YADE applies them.** A body near a rank boundary may be sent to several ranks. Only the ranks that found it in their cells answer, and YADE takes the lowest such rank's value. A body no rank found keeps its previous value and is counted in `PgfCoupling.nLost`. A rate is then integrated by YADE every DEM step; `r` multiplies λ once, here.
5. **YADE runs to the next exchange.** The solver tells YADE its `deltaT` and whether this was its last step. YADE moves the bodies until the next exchange.

<details>
<summary>Why only the ranks that found a body answer</summary>

The first coupler, Foam-Yade's `FoamYade`, took the value from every OpenFOAM rank whose bounding box held the body, so the last rank won. A rank that had not found the body sent a zero. A body at a rank cut could then get λ̇ = 0 and stop shrinking, and the result depended on the number of ranks. The rate fixtures split the mesh through the bed, and 13 of their 100 bodies were stuck ([#229](https://github.com/trymarz/porousGasificationFoam/issues/229)).

Since [#235](https://github.com/trymarz/porousGasificationFoam/pull/235), only a rank that found the body answers. No body is stuck any more, and λ matches a run with the cut outside the bed to 2·10⁻¹².

</details>

## Keeping time

The solver's `system/controlDict` alone sets the run's time. The YADE script reads `deltaT` and `writeInterval` from it through `tutorials/cases/DEM_common/foamTime.py` and sets no step count of its own: the solver's last step ends YADE ([Start and stop](#start-and-stop)).

YADE runs several DEM steps per PGF step, set by `O.dt = deltaT / DEM_SUBSTEPS` with a whole number of substeps.

- **Rate modes** (`constant`, `exactDifferential`). YADE integrates `λ̇` every DEM step, so λ advances by `λ̇ · deltaT` per exchange only when the DEM steps fill the PGF step exactly. The run stops unless YADE's `dt` divides `deltaT` to within 10⁻⁶.
- **`apparentVolume`.** `r` is applied once per exchange, so the ratio of the steps does not change λ, and no exact ratio is needed: YADE exchanges every `int(deltaT / dt)` DEM steps, or every step when `dt ≥ deltaT`.

Both rules are in `PgfCoupling::setExchangeInterval` (yade-pgf `pkg/openfoam/PgfCoupling.cpp`).

<details>
<summary>Why a rate mode stops instead of rounding the step ratio</summary>

Before [#235](https://github.com/trymarz/porousGasificationFoam/pull/235), nothing checked the two steps ([#230](https://github.com/trymarz/porousGasificationFoam/issues/230)):

- When YADE's `dt` was at least `deltaT`, YADE exchanged every DEM step and so ran a whole `dt` per PGF step. The fixtures ran YADE at 5·10⁻⁶ s against `deltaT` 10⁻⁶ s, so in the rate modes λ moved 5 times too fast and the DEM clock ran 5 times ahead.
- When the ratio was not a whole number, it was rounded down, and λ moved too little.

A wrong λ gave no message, so a rate mode now stops at startup instead. `apparentVolume` applies `r` once per exchange, so neither error reached it.

</details>

## Start and stop

At startup a `WITH_YADE` solver prints `DEM coupling: active`, or `inactive (yadeProperties absent or active=false)` (`createDEMFields.H`); a normal build prints no such line. `pgf dem run` prints `pgf dem run: N Yade + M OpenFOAM rank(s)` before its `mpirun`. The solver always runs with `-parallel`, so the case must be decomposed, into one `processor0` for one OpenFOAM rank.

Once both sides agree, the solver prints `pgfDemCoupler: handshake ok, protocol v2, lambdaMode …, N DEM rank(s)` and YADE prints `PgfCoupling: handshake ok, protocol v2, lambdaMode …, M OpenFOAM rank(s)`; a tutorial's `Allrun` keeps both in `log.yade`.

<details>
<summary>What the handshake checks, and when it stops the run</summary>

To agree, the two sides compare:

- the protocol version,
- the buffer layout,
- the MPI thread level,
- `lambdaMode`.

On a mismatch both stop with a message naming it. They also stop if the OpenFOAM ranks disagree on `lambdaMode`, or if `PgfCoupling.expectLambdaMode` in the YADE script differs from the case's. A YADE script without the `PgfCoupling` engine leaves the solver waiting at startup; `runDEMCase.sh`'s timeout ends such a run.

</details>

The solver's last step ends YADE, with `PgfCoupling: OpenFOAM ran its last step` in the log. A YADE run that ends first stops the solver, and an MPI error on either side aborts both.

## The fixtures' spring model

What a body does with λ is up to the DEM script ([DEM coupling](theory-DEM.md#pgf--dem-the-body-length-scale-λ)); YADE itself only updates λ, sends it to PGF and writes it to its VTK output ([DEM coupling → Limitations](theory-DEM.md#limitations)).

In the DEM regression fixtures the script sets the rest length of springs, written in Python in their shared script `tutorials/cases/MicroTGA-DEM_lambdaDot_common/MPI_lambda.py`. The `shrinkingBedDEM` tutorial instead sets each sphere's radius to λ times its initial radius.

Each sphere is joined to its 6 nearest neighbours. A spring's rest length is its initial length times the mean λ of its two ends, so a growing λ pushes the spheres apart and a shrinking one pulls them together. The force is linear in the stretch; very compressed springs go slack and very stretched ones break. Parameters: [the reference DEM-spring case](../tutorials/cases/MicroTGA-DEM_lambdaDotApparentVolume/README.md).

The springs must add their forces between `ForceResetter` and `NewtonIntegrator` in the engine list (the fixtures run them right after `PgfCoupling`).

<details>
<summary>Why the engine order matters, and how the fixtures check it</summary>

YADE resets forces every step, so a force added after `NewtonIntegrator` is lost ([#231](https://github.com/trymarz/porousGasificationFoam/issues/231)).

The `springForceAtNewton` output records the spring force `NewtonIntegrator` actually integrates, and most fixtures assert in `system/regressionInvariants` that it is positive.

</details>

## Where it lives in the code

| Piece | Location |
|---|---|
| PGF side of the exchange | `porousGasificationMedia/DEM/pgfDemCoupler/` |
| Bodies to `Us` and `lambda`, gating | `porousGasificationMedia/DEM/lambdaDotModel.C`, smoothing in `interpolationModels/` |
| The body size models | `porousGasificationMedia/DEM/lambdaDotModels/` |
| YADE side | `PgfCoupling` engine, `pkg/openfoam/PgfCoupling.cpp` in [yade-pgf](https://github.com/trymarz/yade-pgf) (`submodules/yade-pgf`) |
| λ integration in YADE | `NewtonIntegrator` |
| Shared protocol | [PgfDemBridge](https://github.com/trymarz/PgfDemBridge) (`submodules/PgfDemBridge`), described in `src/PgfDemBridge.hpp` |

Both sides build the same protocol core, and neither includes the other's headers.

## Limitations

- **Cross-rank springs.** Each YADE rank computes every spring whose two bodies it can see, and remote copies of bodies carry a stale λ. With 2 or more YADE workers, a spring across ranks is counted 0, 1 or 2 times ([#231](https://github.com/trymarz/porousGasificationFoam/issues/231)). The fixtures run one YADE worker, so it does not occur there.

[DEM coupling → Limitations](theory-DEM.md#limitations) lists the limits of the coupling itself.

[← Back to the table of contents](README.md)
