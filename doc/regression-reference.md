# Regression testing reference

The details behind [regression testing](regression-testing.md): run records, running the drivers by hand, concurrency, the DEM suite, the scripts and the machine-readable listing. Read the main page first.

These sections are for running the drivers by hand, reading their output in detail, or changing the framework.

## Run records and clean-up

Each run goes to `$PGF_RUN_ROOT/pgf-test-<tier>-<time>-<pid>/`, with `build.log`, `driver.log`, `state/` (holding `result.json`) and, for `fast` and `convergence`, `cases/` (the kept case copies). The `dem` tier keeps its copies in `$PGF_RUN_ROOT/yade-<time>-<pid>/` instead. `PGF_RUN_ROOT` defaults to `${TMPDIR:-/tmp}/pgf-runs-$USER`.

The record `${XDG_STATE_HOME:-~/.local/state}/pgf/runs/last/<tier>.json` lies outside the run root, so it survives a reboot. It holds the build key, source fingerprint, git `HEAD`, start and end time, outcome counts, the exit code and the paths to the run's state.

- A tier is **stale** when the key it last tested is not that checkout's current key, or, with `--if-stale AGE`, when that run is older than `AGE`. `--if-stale` also reruns a tier whose last run failed, even for the same key.
- `--rebuild` deletes the tier's prefix and builds it again.
- `--gc` keeps the newest N run dirs plus every dir a record points at, and the newest M prefixes. It never removes that checkout's builds (either variant), the prefix each tier last tested, or a prefix that is being built or used. It does not touch the `yade-…` copy dirs.
- `PGF_TIERS_CONF` points `pgf test` at another tiers file.
- Exit codes are the drivers' (see [Outcomes](regression-testing.md#outcomes)).

## Running the drivers by hand

`pgf test` calls the drivers in `applications/test/regression/`. Run them yourself to test one case, use other flags or override a tolerance. Source OpenFOAM and build the solver first (a missing solver fails the case, never gives a false green).

```bash
cd applications/test/regression
./Allrun                                  # fast tier, one case at a time
./Allrun --tag all                        # every case (adds the convergence tier)
./Allrun --case charOnlyMoveCases/serial  # one case, whatever its tag
./Allrun --list                           # show the selection, run nothing
./Allrun --no-run                         # compare existing output only
./Allrun --rtol 1e-3                      # override relative tolerance
./Allrun --jobs 4                         # four cases at once
./Allrun --run-root /scratch/r --keep-runs  # where the case copies go; keep passed ones too
```

Exit `0` = every case passed; non-zero = at least one did not. A single case without the suite: `tools/runCase.sh tutorials/cases/canonical/pyrolysis [--no-run] [--run-dir D] [--rtol R] [--atol A]`. Run it with the checkout's build by prefixing the command with `./pgf shell --` ([the pgf tool → Builds](pgf.md#builds)).

`--case` accepts the `cases.list` path, a trailing part of it or the basename, and selects every tag unless `--tag` is also given.

**Cases run from a copy.** Each case is copied to `<run root>/<case path with / as __>/<case path>`, then cleaned, run and compared there against the source tree's `reference/`. So the source tree never gets logs, time directories, `processor*/` or `postProcessing/`.

<details>
<summary>How the copy resolves links, where it goes, and when it is kept</summary>

- Links inside the case are copied as real files. Every sibling directory on the way up (including `applications/`) is a symlink back into the source tree, so `../MicroTGA-DEM_lambdaDot_common/…` and `../../../applications/…` resolve as usual.
- The run root defaults to `${PGF_RUN_ROOT:-${TMPDIR:-/tmp}/pgf-runs-$USER}/regression-<time>-<pid>`.
- Copies of passed cases are deleted and failed ones kept (the runner prints `run copy <path>`); `--keep-runs` keeps all of them. `--in-place` runs in the source tree instead.
- With `--no-run`, the copy includes whatever output is already in the source case.
- The DEM driver (`Allrun.yade`) does the same ([DEM suite](#dem-yade-suite)).

</details>

## Concurrency (`--jobs`) is not case decomposition

`--jobs N` is how many **cases** the driver runs at once. It does not become `-np N` and does not touch `decomposeParDict`. Whether a case runs serially, calls `decomposePar`, uses `runParallel`, launches `mpirun` or starts Yade is part of the procedure under test and lives in the case's own `Allrun`. Budget cores accordingly: `--jobs 4` over four 2-rank cases needs eight.

<details>
<summary>What changes in the output with more than one job</summary>

`--jobs 1` is the default sequential run, unchanged. With `N > 1`:

- each case's output goes to a file and is replayed for failing cases after the run, in `cases.list` order;
- a one-line verdict prints as each case finishes;
- without `--state-dir`, a temporary capture directory is created and removed on exit.

A zero, negative or non-numeric `--jobs` is an `ERROR` (exit 2).

</details>

## DEM (Yade) suite

The DEM suite runs the coupled OpenFOAM–Yade cases with its own driver, `Allrun.yade`:

```bash
applications/test/regression/Allrun.yade --short   # smoke: 50 solver steps, no baseline
applications/test/regression/Allrun.yade           # full run (hours)
applications/test/regression/Allrun.yade --list    # selection only
tools/runDEMCase.sh tutorials/cases/MicroTGA-DEM_lambdaDotOff [--timeout S] [--run-dir D [--short-steps N]]
```

- **Needs.** A Yade-enabled build (`pgf build --yade`), Yade, `mpirun` and `uv` on PATH. Each case's `checkFieldSign.py` step reads fields with foamlib from `utilities/py_utils` through `uv run`; the first run syncs that project, which needs a network once. Cases are listed in `cases_yade.list`.
- **One coupler.** The DEM cases run the `pgf` coupler (`pgfDemCoupler` ↔ `PgfCoupling` over PgfDemBridge, protocol v3, no drag). Their baselines come from the `-pgf` copies of [#331](https://github.com/trymarz/porousGasificationFoam/issues/331), captured on v2406.
- **Run copies.** Each case runs from a copy under the run root (`--run-root`, default `yade-<time>-<pid>` under the same parent as the serial suite's), as in the serial suite. Passed copies are deleted, failed ones kept; `--keep-runs` keeps all, `--in-place` runs in the source tree.
- **Run length.** The run length comes from the solver's `controlDict`. Each case's Yade script follows it (`tutorials/cases/DEM_common/foamTime.py`; see [DEM exchange → Keeping time](dem-exchange.md#keeping-time)) and sets no step count of its own: the solver's last step ends Yade. A run whose log lacks `PgfCoupling: OpenFOAM ran its last step` is a `FAIL`.
- **`--short`.** It sets each copy's `endTime` to `YADE_SHORT_STEPS` solver steps (default 50, about 5 min per fixture on a loaded machine) and its `writeInterval` to half that. Yade follows the shortened `controlDict` by itself. `YADE_TIMEOUT` defaults to 900 s under `--short` and to 3600 s otherwise.
- **What `--short` shows.** A green `--short` run shows that the coupling handshake works, that both sides exit cleanly and that output and invariants hold. It is not a numerical or physical result: it skips the baseline comparison, whose rows are full-length.

<details>
<summary>What each DEM case is checked for</summary>

- **Invariants under `--short`.** Invariant bounds are calibrated for the full-length run, so under `--short` a `>=` bound above 0 is checked as `> 0` and a `<=` bound below 0 as `< 0` (`checkInvariants.py --short`). The direction holds; the full-run magnitude is not checked.
- **Checks.** Each case is checked for:
  - `RUN FINISH`, the solver's `End` and an active coupling handshake;
  - at least two solver write times after the start;
  - a sphere VTK frame at every solver write time (frame `<iter>` at `iter * deltaT`, start and end included), and no frame off a write time except the last;
  - spring VTK output, and a positive PGF time step in `dtInfo.txt`.

  A case's `system/regressionInvariants` is then checked as in the serial suite, before the baseline comparison.

</details>

<details>
<summary>Jobs, timeouts and the per-run <code>TMPDIR</code></summary>

- **Flags.** It takes the same `--list`, `--json`, `--state-dir` and `--jobs` flags, but defaults to **one** case at a time and warns if you raise it: concurrent DEM runs are unverified, and each starts its own `mpirun` of Yade and solver ranks (`pgf dem run`).
- **Watchdog.** A run that goes silent is stopped first by the stall watchdog of `pgf dem run` (`PGF_DEM_STALL_TIMEOUT`, default 600 s) with exit 124, a `TIMEOUT`. `YADE_TIMEOUT` stays the outer bound: it kills the case by signalling only its own process group (`setsid` + `timeout --kill-after`). There is no host-wide `pkill`, which would kill unrelated solver runs.
- **TMPDIR.** Each run gets its own `TMPDIR` (`$TMPDIR/pgf-dem-XXXXXX`, removed when the case finishes). A killed `mpirun` leaves its `prterun.<host>.<pid>.<uid>` session dir behind, and in a PID namespace the next `mpirun` often gets the same pid and fails with `PMIX_ERR_EXISTS` / `prte_session_dir failed`.

</details>

## Scripts

- Serial suite: `Allrun`/`Allclean`, `cases.list`, `tools/runCase.sh`, `tools/compareScalars.py`, `tools/captureBaseline.sh`. DEM suite: `Allrun.yade`, `cases_yade.list`, `tools/runDEMCase.sh`.
- `tools/regressionLib.sh` holds what both runners must agree on: loading the case list, mapping exit status to outcome, deciding if the suite is green, bounded concurrency, and copying a case into a run root (`reg_stage_case`). `tools/regressionState.py` writes run state as JSON (standard library only).
- Both runners return the same outcomes as the suite and accept the state flags below.
- `tools/porousResistanceStudy.py --workdir D` checks the porous resistance against an analytic estimate. It reruns copies of `canonical/darcy` over several `Df` values and inlet velocities, with and without the Forchheimer term. It reports mass closure and the pressure drop next to the isothermal ideal-gas Darcy–Forchheimer estimate. It is not part of the suite; prefix it with `./pgf shell --` to use an isolated build. Its `--expect CASE --df DF --forchheimer F` mode is what the `darcy`, `darcyE` and `forchheimer` Allruns call: it writes the measured over analytic steady pressure drop to `postProcessing/regressionDarcyForchheimer`, which their `system/regressionInvariants` hold at 1.
- `tools/jetStudy.py run D` measures how far a 30 m/s jet of cold nitrogen reaches into a bed of pieces, for both `gasInertiaModel` choices on three meshes. It reports the depth at which the speed on the axis falls below 10, 5 and 3 m/s. It is a study without an expected value, and not part of the suite; run it inside `./pgf shell`.

## Machine-readable listing and run state

Both are optional; without the flags the drivers write nothing extra.

**Listing.** `--list --json` prints what a run of the same arguments will do. The same code applies the filters, so a listing cannot disagree with the run. A missing, empty or unmatched selection exits 2.

```bash
./Allrun --list --json --tag fast
./Allrun.yade --list --json
```

<details>
<summary>Example listing</summary>

```json
{
  "schema_version": 1, "record": "listing",
  "suite": "regression", "driver": "Allrun",
  "project_root": "/path/to/pgf",
  "cases": [
    { "id": "tutorials/cases/canonical/pyrolysis", "name": "pyrolysis",
      "path": "/path/to/pgf/tutorials/cases/canonical/pyrolysis",
      "runner": "runCase.sh", "tag": "fast" }
  ]
}
```

</details>

A case `id` is its `cases.list`-relative path, not its basename, so same-named cases cannot be confused. `cases.list` is whitespace-delimited, so case paths cannot contain spaces.

**Run state.** `--state-dir DIR` records the run under a directory you own, outside the cases so a case's `Allclean` cannot delete it.

```text
<state-dir>/
  suite.json            selection + options for this run
  events.ndjson         append-only event stream, one JSON object per line
  result.json           final suite result, written atomically
  cases/<case-id>/
    state.json           current phase
    events.ndjson        this case's events
    result.json          this case's terminal result
    stdout.log, stderr.log
    compare.log          comparator output (serial suite)
```

- Events: `suite_started`, `case_queued`, `case_started`, `case_phase`, `case_finished`, `suite_finished`. Phases: `queued`, `clean`, `shorten` (DEM `--short` only), `run`, `assert`, `invariants`, `compare`.
- A terminal result holds the status, **raw exit code**, signal number and name, timestamps, elapsed time, the phase it failed in, a message, artifact paths and comparator file counts.

Two invariants:

- **The exit code is the contract.** JSON is another view of the same outcome, and a failed state write never changes a result.
- **No result is never a pass.** If a runner dies before writing one, the driver builds the outcome from the wait status it observed. If a case's `result.json` disagrees with that status, the observed status wins and the mismatch is recorded (`result_mismatch`), so a stale file cannot turn a crash green.

[← Back to the table of contents](README.md)
