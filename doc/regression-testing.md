# Regression testing

The regression tests catch changes in results that nobody intended, for example during a refactor. They run selected tutorial cases, take summary numbers from them (OpenFOAM function objects such as `volFieldValue`) and compare these with a committed *baseline*, within a tolerance.

The framework lives in `applications/test/regression/` and needs only bash, `python3` and the OpenFOAM environment.

Most readers need only [Run the tests](#run-the-tests) and [Outcomes](#outcomes). [Add a case](#add-a-case) hooks a new case and captures its baseline. [CI and other toolchains](#ci-and-other-toolchains) says what runs on GitHub Actions, and [Reference](#reference) is for running the drivers by hand, reading their output in detail, or changing the framework.

## Run the tests

`pgf test <tier>` builds the solver if needed, runs one tier of cases against the build of the checkout pgf runs from ([the pgf tool → Builds](pgf.md#builds)), and remembers the result.

```bash
./pgf test fast                        # build or reuse the prefix, run the tier, record it
./pgf test convergence --if-stale 7d   # run only if the last PASS is for other sources or older than 7 days
./pgf test all                         # every tier in order; exits with the first non-zero status
./pgf test --status                    # per tier: last outcome, when, tested key, current or stale
./pgf test --gc --keep-runs 10 --keep-prefixes 5 [--dry-run]
```

*Tiers* are groups of cases, defined in `applications/test/tiers.conf`:

| Tier | Driver and selection | Variant | Jobs | Cadence |
|---|---|---|---|---|
| `fast` | `Allrun --tag fast` | normal | 4 | every push |
| `convergence` | `Allrun --tag convergence` | normal | 2 | nightly or `--if-stale 7d` |
| `dem` | `Allrun.yade` | `--yade`, `pgf shell --mpi loopback` | 1 | before DEM-touching merges |

`fast` runs in CI on every PR and push to `main` ([CI](#ci-on-github-actions)). `convergence` is a mesh-refinement study. The `fast` and `convergence` cases are tagged in `cases.list`; the `dem` cases are listed in `cases_yade.list`.

`pgf test --status` shows, per tier, the last outcome and whether it still matches your sources. Each run keeps its logs and failed case copies in a run directory under `$PGF_RUN_ROOT` ([run records](#run-records-and-clean-up)). Every option: [`pgf help test`](pgf-reference.md#pgf-help-test).

<details>
<summary>Running the tests in a sandbox or container</summary>

Run the tests through `pgf`, not after sourcing OpenFOAM's `etc/bashrc` yourself: pgf's environment already handles what breaks in a sandbox. It silences UCX's "failed to create VFS socket" line, which RunFunctions would read as the application name; with a read-only `/tmp` it preloads a shim that moves Yade's temporary folder into `$TMPDIR`; and on a host whose only interface is `lo` it restricts Open MPI to loopback. Each build has its own folder in the build store, so a test run never overwrites another checkout's binaries. Details: [`pgf help environment`](pgf-reference.md#pgf-help-environment), source in `pgf` (sections 5 and 6).

</details>

## Outcomes

Each case ends in one outcome, taken from its exit status; the summary and suite exit code both reflect it.

| Exit code | Outcome | Meaning |
|---|---|---|
| `0` | `PASS` | ran, compared, within tolerance |
| `1` | `FAIL` | ran, compared, diverged beyond tolerance |
| `2` | `ERROR` | missing case dir or baseline, dirty slate, no `postProcessing/`, comparator missing |
| `124` | `TIMEOUT` | exceeded its timeout; process group terminated |
| `128+N` | `CRASH (SIG…)` | died on signal N (`134` = SIGABRT, `139` = SIGSEGV) |

<details>
<summary>Other ways a case fails or errors, and which suite has a timeout</summary>

A case also FAILs when a reference file is missing from its output, when it breaks an [invariant](#invariants), or when its own `Allrun` exits 1. Any exit code not in the table is an `ERROR`. Only the DEM suite has a timeout; the serial runner has none.

</details>

The suite is green only if at least one case ran and every case passed. There is no skip: a case without a baseline, an empty or unreadable case list, or a `--tag`/`--case` filter matching nothing is an `ERROR` (exit 2). To skip a suite, don't invoke its driver.

## Add a case

To add a tutorial case to the tests, hook up its metrics, list it, and capture its baseline:

1. Add `system/regressionFunctions` with the metrics to extract (example: `tutorials/cases/charOnlyMoveCases/serial/system/regressionFunctions`), and `#includeIfPresent "regressionFunctions"` inside `functions { … }` at the bottom of `system/controlDict`.
2. Add the case path (and optional tag) to `applications/test/regression/cases.list`.
3. Capture and commit a baseline. A case without one fails the suite, so register and baseline together. `Allrun` does not run a case that has no baseline, so run a new case with `tools/runCase.sh` in a copy, then take its whole `postProcessing/`. The run reports the missing baseline as an `ERROR`, but its copy stays:

```bash
case=tutorials/cases/charOnlyMoveCases/serial
./pgf shell -- applications/test/regression/tools/runCase.sh $case --run-dir /scratch/r
mkdir -p $case/reference && cp -r /scratch/r/$case/postProcessing $case/reference/
git add $case/reference && git commit -m "Capture charOnlyMoveCases/serial regression baseline"
```

**Recapture after a model change.** The baseline is only as correct as the run that made it. After an intentional model change, recapture it from a kept run with `tools/captureBaseline.sh`, and say why in the commit message:

```bash
applications/test/regression/tools/captureBaseline.sh $case --run-dir /scratch/r/${case//\//__}/$case [--dry-run] [--all-files]
```

<details>
<summary>What <code>captureBaseline.sh</code> copies, prints and refuses</summary>

By default it copies only the reference files that fail the comparison, so files still within tolerance are not rewritten. `--all-files` copies every reference file, and `--dry-run` copies nothing.

It never adds a file that is not already in `reference/`. For each file it prints the first, middle and last sample before and after. It refuses (exit 1) a run that breaks the case's invariants.

</details>

### Case families

A *family* is a directory of cases that share files through symlinks, the way they share dicts:

- The MicroTGA-DEM lambdaDot fixtures symlink theirs (`system/paraviewViews.py` among them) from `MicroTGA-DEM_lambdaDot_common`.
- `charOnlyMoveCases`, `canonical`, `canonical/conservation` and `prescribedUsCases` keep one `paraviewViews.py` in the family directory, which most of their cases link as `system/paraviewViews.py`.

The regression runner's run copy follows these links too. Copy such a case with `pgf copy`, which copies the linked files instead of links that dangle outside the family.

<details>
<summary>Helper scripts a family shares</summary>

Helper scripts a family shares (`canonical/solveForE`, `canonical/solidRates/solidRates.py`, `canonical/flameEquilibrium/flameCell`, `solidBoundaryPolicy/copyBase`) are called through `${PGF_ROOT:-…}`, whose fallback is the `../` path up to the checkout root, so a copy finds them in the checkout; `pgf copy` refuses a case whose `Allrun` or `Allclean` still reaches a bare `../`.

</details>

### Invariants

The baseline says a column reproduced itself. An invariant says what the column must be, whatever the baseline holds: a conserved total, an exact zero, a bound, a prescribed value. Declare them in the case's `system/regressionInvariants`, one per line, with `#` comments:

```
# <functionObject>        <column>               <check>   <args>
regressionYcharmIntegral   volIntegrate(Ycharm)   constant  1e-9      # max - min <= 1e-9 * max|x|
regressionHeatUpGasReactantsToTs  volIntegrate(heatUpGasReactantsToTs)  zero  1e-12  # every |x| <= 1e-12
regressionPorosityMax      max(porosityF)         <=        1         # every x <= 1 (+ optional tolerance)
regressionPorosityMin      min(porosityF)         >=        0.3 1e-9  # every x >= 0.3 - 1e-9
regressionTsMax            max(Ts)                ==        300 1e-6  # every |x - 300| <= 1e-6
```

`<column>` is the name in the `.dat` header. `tools/checkInvariants.py` checks every row of every start time. `runCase.sh` runs it before the baseline comparison: a broken invariant is a FAIL, and an unknown function object or column is an ERROR.

<details>
<summary>Invariant columns in the baseline</summary>

Invariant columns stay in the baseline too. A run that breaks one has a bug, and `captureBaseline.sh` refuses it; a recapture only rewrites them inside their tolerance, when other columns of the same file moved.

</details>

### Expected failures and log checks

A case that checks how the solver reacts to a bad input has no baseline. In `cases.list`, give it a third column after the tag: `expectFail` or `expectLog`, then an extended regex (the rest of the line), matched against the case's `log.*` files.

- `expectFail` passes when `Allrun` exits non-zero and the regex matches.
- `expectLog` passes when `Allrun` succeeds and the regex matches; with a leading `!`, when it matches nothing.

A signal death is still a CRASH. Example: `tutorials/cases/charOnlyMoveCases/solidBoundaryPolicy/` copies `solidInlet_ash`, changes one boundary setting per case, and expects the matching start-up or run-time message.

## How the comparison works

`tools/compareScalars.py` matches each file under `reference/postProcessing/<funcName>/<time>/` to the fresh one in `postProcessing/` and compares row by row, column by column:

```
pass if  abs(a - b) <= atol + rtol * max(|a|, |b|)
```

Defaults `rtol=1e-4`, `atol=1e-12`. Column names from the `volFieldValue.dat` header appear in failure reports.

## Limitations

- Only scalar reductions are compared, not full fields; a change that cancels in every selected scalar goes undetected. Add metrics to widen coverage.
- A passing metric is not necessarily a live one: a metric can stay flat whatever the solver does. An audit of what each metric can and cannot detect, as of late 2026, is in [a comment on #69](https://github.com/trymarz/porousGasificationFoam/issues/69#issuecomment-7281462913).
- Results depend on MPI decomposition: rerun with the baseline's `numberOfSubdomains`.
- The pilot `charOnlyMoveCases/serial` is serial (1 proc) by design, so no baseline exercises the parallel path. `charOnlyMoveCases/parallel` is not a baseline because its 4-proc run hits a processor-boundary breakdown in the moving-solid immersed boundary.

## CI and other toolchains

This part says which tier runs on GitHub Actions and what it leaves out, and how to check the baselines on another compiler and OpenFOAM build.

### CI on GitHub Actions

`.github/workflows/regression.yml` runs one tier with `pgf test` in a CI image built on the same toolchain as `container/pgf-toolchain.def`. The job builds and runs the cases as an unprivileged user `pgf`: OpenFOAM refuses to compile coded boundary conditions (`codedFixedValue`, used by the `tetrisCompaction` cases) as root.

| Event | Tier |
|---|---|
| pull request to `main`, push to `main` | `fast` |
| nightly (02:17 UTC, default branch only) | `convergence` |
| manual run (`workflow_dispatch`, "Run workflow" on the Actions tab) | `convergence` or `fast`, chosen in the form |

- **Image.** The `From:` line and `FOAM_DEV_VERSION` of `container/pgf-toolchain.def` are the only places the toolchain is pinned, so changing them changes both the local container and CI. A first job, `image`, builds `container/ci.Dockerfile` on them (adding `openfoam2606-dev`, `python3`, `git`, a few tools and `uv` at the version pinned in `utilities/pgf/pack.sh`), pushes it to `ghcr.io/trymarz/porousgasificationfoam/ci-toolchain` under a tag hashed from the pins (including the uv pin) and the Dockerfile, and reuses it while they stay the same; every other job runs in it. ESI's apt mirror and Docker Hub are therefore needed only for a rebuild, which retries for about 25 minutes to ride out a mirror sync. The job fails unless `From:` is a digest-pinned `opencfd/openfoam-run` image.
- **Not covered: DEM runs.** The `dem` tier is local-only. A separate job, `build-yade`, compiles the Yade variant on PRs and pushes, but runs no case: the image has no Yade, so run `./pgf test dem` before DEM-touching merges. That tier needs a yade built at the yade-pgf pin and refuses another before building (`PGF_YADE_OFF_PIN=1` overrides; see [build → YADE DEM coupling](build.md#yade-dem-coupling)).
- **Tooling tests.** A job `tooling` runs every `applications/test/tooling/test_*.sh` and the Python unit tests in `applications/test/regression/tools/tests/` on PRs and pushes, and lists each test's outcome in the run summary. A test it cannot run is skipped by name in that job, with the reason. A stale `doc/pgf-reference.md` fails it (`test_pgfCommands.sh`).
- **Not covered: parallel runs.** No case in `cases.list` compares a parallel run against a baseline. The `startupChecks` decomposition cases run on 2 ranks only to check the start-up check: `omittedEmptyPatch` must start, the others must stop.
- **Baselines.** CI only compares against the committed `reference/`; it never captures one.

<details>
<summary>How the CI job builds, how many jobs it runs, and what it keeps</summary>

- **Build cache.** The job computes the build key (`utilities/pgf/build.sh --print-key`), restores `pgf-builds/<key>` from the Actions cache, builds with `build.sh --isolated` (a no-op on a hit) and saves the prefix on a miss. A change to any source under the build targets, the OpenFOAM version or the compiler gives a new key; a change to cases, baselines or scripts reuses the prefix.
- **Artifacts** (`regression-<tier>-<run id>-<attempt>`, kept 14 days): `ci-build.log`, the run's `build.log` and `driver.log`, the record `state/pgf/runs/last/<tier>.json` (CI sets `XDG_STATE_HOME` under the run root), the run's whole `state/` dir (`result.json` and every case's logs and `compare.log`), and for each failed case the `postProcessing/` and `log.*` files of its kept copy. Only regular files are collected, because the copies symlink back into the source tree.
- **Jobs.** `--jobs` comes from `applications/test/tiers.conf`, as locally. A hosted `ubuntu-24.04` runner has 4 cores for a public repository and 2 for a private one.

</details>

### Baselines on another toolchain

Baselines are captured with one compiler and OpenFOAM build, and nothing guarantees another toolchain reproduces them within `rtol`.

<details>
<summary>What the toolchain image holds</summary>

`container/pgf-toolchain.def` pins one toolchain: ESI's `opencfd/openfoam-run:2606` image (Ubuntu 26.04, system gcc and Open MPI) by digest, plus `openfoam2606-dev` from ESI's apt repository (pinned by version, at present a release candidate) and `python3`; ESI publishes no `openfoam-dev:2606` image. PGF is not built into the image; `pgf test` builds whatever tree it is given.

</details>

`container/compareToolchains.sh` runs the same commit natively and in the image and prints each case's outcome on both sides:

```bash
apptainer build --fakeroot /scratch/pgf-toolchain.sif container/pgf-toolchain.def
container/compareToolchains.sh --image /scratch/pgf-toolchain.sif [--tiers "fast convergence"] [--work DIR]
```

Each side gets its own `git archive` copy of `HEAD` under the work dir (default `$PGF_RUN_ROOT/toolchains-<time>-<pid>`), so uncommitted changes are not tested. The native side uses your `PGF_BUILD_ROOT`; the image side builds into the work dir. It exits 1 when any case fails in the image. The image has no Yade, so the `dem` tier is not covered.

## Reference

These sections are for running the drivers by hand, reading their output in detail, or changing the framework.

### Run records and clean-up

Each run goes to `$PGF_RUN_ROOT/pgf-test-<tier>-<time>-<pid>/`, with `build.log`, `driver.log`, `state/` (holding `result.json`) and, for `fast` and `convergence`, `cases/` (the kept case copies). The `dem` tier keeps its copies in `$PGF_RUN_ROOT/yade-<time>-<pid>/` instead. `PGF_RUN_ROOT` defaults to `${TMPDIR:-/tmp}/pgf-runs-$USER`.

The record `${XDG_STATE_HOME:-~/.local/state}/pgf/runs/last/<tier>.json` lies outside the run root, so it survives a reboot. It holds the build key, source fingerprint, git `HEAD`, start and end time, outcome counts, the exit code and the paths to the run's state.

- A tier is **stale** when the key it last tested is not that checkout's current key, or, with `--if-stale AGE`, when that run is older than `AGE`. `--if-stale` also reruns a tier whose last run failed, even for the same key.
- `--rebuild` deletes the tier's prefix and builds it again.
- `--gc` keeps the newest N run dirs plus every dir a record points at, and the newest M prefixes. It never removes that checkout's builds (either variant), the prefix each tier last tested, or a prefix that is being built or used. It does not touch the `yade-…` copy dirs.
- `PGF_TIERS_CONF` points `pgf test` at another tiers file.
- Exit codes are the drivers' (see [Outcomes](#outcomes)).

### Running the drivers by hand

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

### Concurrency (`--jobs`) is not case decomposition

`--jobs N` is how many **cases** the driver runs at once. It does not become `-np N` and does not touch `decomposeParDict`. Whether a case runs serially, calls `decomposePar`, uses `runParallel`, launches `mpirun` or starts Yade is part of the procedure under test and lives in the case's own `Allrun`. Budget cores accordingly: `--jobs 4` over four 2-rank cases needs eight.

<details>
<summary>What changes in the output with more than one job</summary>

`--jobs 1` is the default sequential run, unchanged. With `N > 1`:

- each case's output goes to a file and is replayed for failing cases after the run, in `cases.list` order;
- a one-line verdict prints as each case finishes;
- without `--state-dir`, a temporary capture directory is created and removed on exit.

A zero, negative or non-numeric `--jobs` is an `ERROR` (exit 2).

</details>

### DEM (Yade) suite

The DEM suite runs the coupled OpenFOAM–Yade cases with its own driver, `Allrun.yade`:

```bash
applications/test/regression/Allrun.yade --short   # smoke: 50 solver steps, no baseline
applications/test/regression/Allrun.yade           # full run (hours)
applications/test/regression/Allrun.yade --list    # selection only
tools/runDEMCase.sh tutorials/cases/MicroTGA-DEM_lambdaDotOff [--timeout S] [--run-dir D [--short-steps N]]
```

- **Needs.** A Yade-enabled build (`pgf build --yade`), Yade, `mpirun` and `uv` on PATH. Each case's `checkFieldSign.py` step reads fields with foamlib from `utilities/py_utils` through `uv run`; the first run syncs that project, which needs a network once. Cases are listed in `cases_yade.list`.
- **One coupler.** The DEM cases run the `pgf` coupler (`pgfDemCoupler` ↔ `PgfCoupling` over PgfDemBridge, protocol v2, no drag). Their baselines come from the `-pgf` copies of [#331](https://github.com/trymarz/porousGasificationFoam/issues/331), captured on v2406.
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

### Scripts

- Serial suite: `Allrun`/`Allclean`, `cases.list`, `tools/runCase.sh`, `tools/compareScalars.py`, `tools/captureBaseline.sh`. DEM suite: `Allrun.yade`, `cases_yade.list`, `tools/runDEMCase.sh`.
- `tools/regressionLib.sh` holds what both runners must agree on: loading the case list, mapping exit status to outcome, deciding if the suite is green, bounded concurrency, and copying a case into a run root (`reg_stage_case`). `tools/regressionState.py` writes run state as JSON (standard library only).
- Both runners return the same outcomes as the suite and accept the state flags below.
- `tools/porousResistanceStudy.py --workdir D` checks the porous resistance against an analytic estimate. It reruns copies of `canonical/darcy` over several `Df` values and inlet velocities, with and without the Forchheimer term. It reports mass closure and the pressure drop next to the isothermal ideal-gas Darcy–Forchheimer estimate. It is not part of the suite; prefix it with `./pgf shell --` to use an isolated build. Its `--expect CASE --df DF --forchheimer F` mode is what the `darcy`, `darcyE` and `forchheimer` Allruns call: it writes the measured over analytic steady pressure drop to `postProcessing/regressionDarcyForchheimer`, which their `system/regressionInvariants` hold at 1.

### Machine-readable listing and run state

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
