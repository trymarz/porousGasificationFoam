# Regression testing in CI and on other toolchains

How the regression tests run on GitHub Actions and how to capture baselines on another toolchain. Read it when you change the CI workflow or work with a compiler or OpenFOAM version other than the committed baselines'. For running the tests yourself, see [regression testing](regression-testing.md).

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


[← Back to the table of contents](README.md)
