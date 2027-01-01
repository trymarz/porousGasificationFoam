# DEM exchange

Once per PGF time step, or every few steps if the case asks for it, YADE sends PGF where its DEM bodies are and how fast they move, and PGF sends back how the size $\lambda$ of each body changes. This page follows that exchange, step 2 of the [per-time-step flow](code-map.md#per-time-step-flow). Read it when you write a YADE script for a coupled case, choose its time steps, or stop and resume a run.

[DEM coupling](theory-DEM.md) explains why the coupling works this way, and the [case guide → Setting up a DEM case](case-guide.md#setting-up-a-dem-case) how to set up and run a coupled case.

## One exchange, step by step

```mermaid
sequenceDiagram
  participant Y as YADE
  participant P as PGF (each rank)
  Y->>P: 1. bodies: position, velocity, λ
  Note over P: 2. bodies per cell → Us, lambda
  P->>Y: 3. per body: λ̇ or r, and an action code
  Note over Y: 4. apply λ̇ or r, keep or remove
  P->>Y: 5. time to the next exchange, last one?
  Note over Y: run to the next exchange
```

### 1. Bodies go up

YADE sends each body's position, velocity and $\lambda$ to every OpenFOAM rank whose mesh bounding box holds the body's centre.

### 2. Bodies land on the mesh

Each rank finds the cell holding each body and averages the bodies per cell into `UsDEM` and `lambdaDEM`. These are smoothed over the solid region into two fields ([`constant/lambdaDict`](case-dem.md#constantlambdadict)):

- `Us` moves the solid in this step's solid transport;
- `lambda` is output only, since YADE owns each body's $\lambda$.

### 3. Size changes and actions go down

Each rank returns two numbers per body:

- **The size change**: the rate $\dot\lambda$ or the factor $r$, depending on the [body size model](theory-DEM.md#body-size-models). It is the value the solid step assembled in the previous time step, because this step's solid step has not run yet.
- **The action code**: 0 keep, 1 remove ([Removing bodies whose solid has failed](theory-DEM.md#removing-bodies-whose-solid-has-failed)). YADE stops the run on a code it does not know.

Cells that are almost all gas send the neutral value, which changes nothing: 0 for a rate and 1 for $r$. Almost all gas means `porosityF ≥ 1 − connectedAboveSolidFraction`, from `solidRegimes` in `pyrolysisProperties`.

### 4. YADE applies them

YADE integrates a rate over its own DEM steps; $r$ multiplies $\lambda$ once, here.

A body near a rank boundary may be sent to several ranks. Only the ranks that found it in their cells answer, and YADE takes the lowest such rank's value. A body no rank found keeps its previous value and is counted in `PgfCoupling.nLost`.

<details>
<summary>Why only the ranks that found a body answer</summary>

The first coupler, Foam-Yade's `FoamYade`, took the value from every OpenFOAM rank whose bounding box held the body, so the last rank won. A rank that had not found the body sent a zero. A body at a rank cut could then get $\dot\lambda = 0$ and stop shrinking, and the result depended on the number of ranks. The rate fixtures split the mesh through the bed, and 13 of their 100 bodies were stuck ([#229](https://github.com/trymarz/porousGasificationFoam/issues/229)).

Since [#235](https://github.com/trymarz/porousGasificationFoam/pull/235), only a rank that found the body answers. No body is stuck any more, and $\lambda$ matches a run with the cut outside the bed to 2·10⁻¹².

</details>

### 5. YADE runs to the next exchange

The solver tells YADE the time to the next exchange (`deltaT`, times `exchangeEvery`) and whether this was the last one. YADE then moves the bodies until the next exchange.

## Adding and removing bodies during a run

A script that feeds, parks or erases bodies must change the list of coupled bodies on the engine that runs:

- `mp.fluidCouplingEngine().insertBodyId(id)` couples a body;
- `mp.fluidCouplingEngine().eraseId(id)` takes it out.

Do not use the `PgfCoupling()` object the script built. On a worker it is not the engine that runs, because `mp.mpirun` splits the scene and gives each worker a copy. Edits to the script's object are lost without an error: a new body never sends its velocity or receives a $\lambda$ value, and a parked one stays coupled ([#462](https://github.com/trymarz/porousGasificationFoam/issues/462)).

**Removing a body is the script's job.** The action code lands on each body the mesh found as `b.state.action` (0 keep, 1 remove), next to $\lambda$. The engine does not remove the body. The script:

1. moves or erases it;
2. calls `.eraseId(id)`;
3. resets `action` to 0 on a spare it puts back.

A case that sets `removeDisconnected` without a script that reads the list keeps its bodies.

Coupling a body adds no solid to the mesh. It only lets the body take part in the exchange above ([The idea](theory-DEM.md#the-idea)).

## Keeping time

The solver's `system/controlDict` alone sets the run's time. The YADE script reads `deltaT` and `writeInterval` from it through `tutorials/cases/DEM_common/foamTime.py` and sets no step count of its own: the solver's last step ends YADE ([Start and stop](#start-and-stop)).

YADE runs several DEM steps per exchange, set by `O.dt = exchangeInterval / DEM_SUBSTEPS` with a whole number of substeps. `exchangeInterval` is `deltaT`, times `exchangeEvery` when the case sets it; read `deltaT` below as that interval.

- **Rate modes** (`constant`, `exactDifferential`). YADE integrates $\dot\lambda$ every DEM step, so $\lambda$ advances by $\dot\lambda$ · `deltaT` per exchange only when the DEM steps fill the PGF step exactly. The run stops unless YADE's `dt` divides `deltaT` to within 10⁻⁶.
- **`apparentVolume`.** $r$ is applied once per exchange, so the ratio of the steps does not change $\lambda$, and no exact ratio is needed: YADE exchanges every `int(deltaT / dt)` DEM steps, or every step when `dt ≥ deltaT`.

Both rules are in `PgfCoupling::setExchangeInterval` (yade-pgf `pkg/openfoam/PgfCoupling.cpp`).

<details>
<summary>Why a rate mode stops instead of rounding the step ratio</summary>

Before [#235](https://github.com/trymarz/porousGasificationFoam/pull/235), nothing checked the two steps ([#230](https://github.com/trymarz/porousGasificationFoam/issues/230)):

- When YADE's `dt` was at least `deltaT`, YADE exchanged every DEM step and so ran a whole `dt` per PGF step. The fixtures ran YADE at 5·10⁻⁶ s against `deltaT` 10⁻⁶ s, so in the rate modes $\lambda$ moved 5 times too fast and the DEM clock ran 5 times ahead.
- When the ratio was not a whole number, it was rounded down, and $\lambda$ moved too little.

A wrong $\lambda$ gave no message, so a rate mode now stops at startup instead. `apparentVolume` applies $r$ once per exchange, so neither error reached it.

</details>

## Exchanging less often

The bodies in a slowly burning bed hardly move in one PGF step, so a case can exchange every `N` steps with `exchangeEvery N;` in [`constant/lambdaDict`](case-dem.md#constantlambdadict). Between exchanges `Us` and `lambda` keep their last values, and YADE covers the `N` steps with fewer, longer DEM steps if its contacts allow them.

No size change is lost. Each exchange sends what the `N` solid steps before it add up to: the product of their $r$, or the mean of their $\dot\lambda$, which YADE integrates over the `N` steps. `lambdaDotModel::updateLambdaDot()` does the sum, cell by cell, in the field `lambdaDotToSend`.

Two things follow from the longer interval:

- **A body should stay in its cell.** It gets the change of the cell it is in at the exchange, so it should move much less than a cell in `N · deltaT`.
- **Holds last longer.** `removeAfterExchanges` counts exchanges, so the same number means `N` times the time.

An exchange must fall on the first step after every write, or the run could not resume there. So the run stops at a `writeInterval` that is not a multiple of `N · deltaT`, and at `adjustTimeStep yes`.

## Start and stop

At startup a `WITH_YADE` solver prints `DEM coupling: active`, or `inactive (yadeProperties absent or active=false)` (`createDEMFields.H`); a normal build prints no such line. `pgf dem run` prints `pgf dem run: N Yade + M OpenFOAM rank(s)` before its `mpirun`. The solver always runs with `-parallel`, so the case must be decomposed, into one `processor0` for one OpenFOAM rank.

Once both sides agree, the solver prints `pgfDemCoupler: handshake ok, protocol v3, lambdaMode …, N DEM rank(s)` and YADE prints `PgfCoupling: handshake ok, protocol v3, lambdaMode …, M OpenFOAM rank(s)`; a tutorial's `Allrun` keeps both in `log.yade`.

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

## Stop and resume

A coupled run can stop and go on later from its last solver write, with YADE's bodies where they were then. OpenFOAM restarts from a time directory as usual; `tutorials/cases/DEM_common/demState.py` gives YADE the matching state ([#322](https://github.com/trymarz/porousGasificationFoam/issues/322)).

### How the state is saved

At every solver write, each YADE rank saves its scene (`O.save`) and a pickle of the script's own state in `demState/<iter>/`. It saves at the start of the DEM iteration at the write time, before any engine runs, so a resumed run repeats nothing. The run's last state is saved when it ends. `purgeWrite` in `system/controlDict` limits the saves as it limits the time directories.

### Stop a run

Let the run end at its next regular write, in one of two ways:

- Set `stopAt nextWrite;`.
- List OpenFOAM's `abort` function object in `system/controlDict`, and create a file named `stop` in the case when you want the run to end:

    ```
    stop { type abort; libs (utilityFunctionObjects); file "<case>/stop"; }
    ```

    The function object deletes the file when the run starts again, so `controlDict` needs no edit between chunks ([#478](https://github.com/trymarz/porousGasificationFoam/issues/478)).

The solver writes and ends, and YADE saves the same moment. A run that is killed resumes from its last regular write.

Avoid `stopAt writeNow` between two write times: OpenFOAM counts `writeInterval` from the time a run starts, so the resumed run would write on a shifted grid.

### Resume it

Set `startFrom latestTime;` (or a `startTime` with a save) and start the run as before. When the solver starts later than its first time directory, every YADE rank loads the state saved at that time and the run goes on. If there is none, or it was saved by a different number of YADE ranks, both programs stop with a message naming the time.

<details>
<summary>What a YADE script must do to resume</summary>

`MicroTGA-DEM_lambdaDot_common/MPI_lambda.py` shows the steps; the module's docstring lists them. The script builds its scene as usual, then `restore()` replaces it with the saved one and returns the script state it passed as `scriptState` (springs, plot data, frame counters). Python state the script keeps outside that dictionary is lost.

The coupling engine is new after a restore: it handshakes with the new solver, and gets the saved list of coupled bodies. That list is not part of `O.save`, so bodies taken out with `eraseId` (parked) stay out only through it.

</details>

<details>
<summary>How close a resumed run comes to an uninterrupted one</summary>

YADE's state is restored exactly. PGF reads its fields back from the time directory, with those that only a restart needs: `lambdaDot`, which the next exchange sends; `TsForLambdaOld`, the `Ts` that `exactDifferential` takes its next `dTs/dt` from; and, with `exchangeEvery` above 1, `lambdaDotToSend`.

With `writeFormat ascii` the fields come back rounded to `writePrecision`, which a resume does not forgive: at 8 digits, cells with porosity 0.99999999 came back in another solid regime, and $\lambda - 1$ drifted from the uninterrupted run by up to 0.5 %. Use `writePrecision 17` (a double's full precision) or `writeFormat binary` in a run you may resume. `demState.py` warns at the start of a run written with less, and a resume from such a save stops.

`MicroTGA-DEM_resume` (in the DEM tier) stops `MicroTGA-DEM_lambdaDotTemperature` at its middle write, resumes it, and must match that case's uninterrupted baseline within the regression tolerance.

The saves assume a fixed `deltaT`: a case with `adjustTimeStep yes` stops at startup.

</details>

## The fixtures' spring model

What a body does with $\lambda$ is up to the DEM script ([DEM coupling](theory-DEM.md#pgf--dem-the-body-length-scale-λ)); YADE itself only updates $\lambda$, sends it to PGF and writes it to its VTK output ([DEM coupling → Limitations](theory-DEM.md#limitations)).

- **The DEM regression fixtures** join the spheres with springs and set their rest length. The springs are written in Python in the fixtures' shared script, `tutorials/cases/MicroTGA-DEM_lambdaDot_common/MPI_lambda.py`.
- **The `shrinkingBedDEM` tutorial** sets each sphere's radius to $\lambda$ times its initial radius.

In the fixtures each sphere is joined to its 6 nearest neighbours. A spring's rest length is its initial length times the mean $\lambda$ of its two ends, so a growing $\lambda$ pushes the spheres apart and a shrinking one pulls them together. The force is linear in the stretch; very compressed springs go slack and very stretched ones break. Parameters: [the reference DEM-spring case](../tutorials/cases/MicroTGA-DEM_lambdaDotApparentVolume/README.md).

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
| $\lambda$ integration in YADE | `NewtonIntegrator` |
| Stop and resume, YADE side | `tutorials/cases/DEM_common/demState.py` |
| Shared protocol | [PgfDemBridge](https://github.com/trymarz/PgfDemBridge) (`submodules/PgfDemBridge`), described in `src/PgfDemBridge.hpp` |

Both sides build the same protocol core, and neither includes the other's headers.

## Limitations

- **Cross-rank springs.** Each YADE rank computes every spring whose two bodies it can see, and remote copies of bodies carry a stale $\lambda$. With 2 or more YADE workers, a spring across ranks is counted 0, 1 or 2 times ([#231](https://github.com/trymarz/porousGasificationFoam/issues/231)). The fixtures run one YADE worker, so it does not occur there.

[DEM coupling → Limitations](theory-DEM.md#limitations) lists the limits of the coupling itself.

[← Back to the table of contents](README.md)
