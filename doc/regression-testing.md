# Regression testing

The regression tests catch changes in results that nobody intended, for example during a refactor. They run selected tutorial cases, take summary numbers from them (OpenFOAM function objects such as `volFieldValue`) and compare these with a committed *baseline*, within a tolerance.

The framework lives in `applications/test/regression/` and needs only bash, `python3` and the OpenFOAM environment.

Most readers need only [Run the tests](#run-the-tests) and [Outcomes](#outcomes). [Add a case](#add-a-case) hooks a new case and captures its baseline. [CI and other toolchains](#ci-and-other-toolchains) says what runs on GitHub Actions, and [Reference](regression-reference.md) is for running the drivers by hand, reading their output in detail, or changing the framework.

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

`pgf test --status` shows, per tier, the last outcome and whether it still matches your sources. Each run keeps its logs and failed case copies in a run directory under `$PGF_RUN_ROOT` ([run records](regression-reference.md#run-records-and-clean-up)). Every option: [`pgf help test`](pgf-reference.md#pgf-help-test).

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


More detail (run records, drivers by hand, the DEM suite, scripts): [regression testing reference](regression-reference.md).

[← Back to the table of contents](README.md)
