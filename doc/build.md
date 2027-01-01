# The build system

This page helps you change PGF's code: it explains what a build is, how to edit and rebuild, the DEM variant, and cleaning.

There is one way to build: `pgf build` (or `./Allwmake`, which runs it) compiles PGF into a *prefix* of its own. To install PGF and YADE on a machine, see [Installing](install.md); for the tool around the build (settings, choosing a build, running cases), see [the pgf tool](pgf.md).

## How a build works

pgf decides *what* to build and *where* it goes; OpenFOAM's own `wmake` does the compiling:

![pgf build reuses a build it has, or has wmake compile one into the build folder; pgf run runs cases with that folder](img/build-flow.svg)

1. **pgf build** names the build from your sources, the variant (normal or DEM), the OpenFOAM version and the compiler, in a clean shell that loads OpenFOAM.
2. **Built before?** Then it is reused at once: nothing compiles, the checkout is not touched.
3. **Variant switched** between normal and DEM since the last build? pgf cleans the two parts that differ (pyrolysis library, solver) so they recompile; you do not clean by hand for this.
4. **wmake** (OpenFOAM's own tool) compiles each part. It keeps compiled pieces next to the source (the **worktree cache**, which makes the next build quick) and puts the solver and libraries in the **build folder**, `pgf-builds/<key>/`.
5. **pgf run** (and `pgf shell`) run cases with that build folder.

`./Allwclean` empties the worktree cache; `pgf gc` removes old build folders.

<details>
<summary>Why not call <code>utilities/pgf/build.sh</code> directly</summary>

`utilities/pgf/build.sh` is the engine behind step 4, not a second way in: called directly, it exits with `needs --isolated or --prefix DIR` and names the `pgf build` command to run instead.

</details>

## Where things land

A build touches two places: your checkout, which keeps wmake's cache, and the prefix, which gets the finished solver and libraries.

| What | Where |
|---|---|
| Source | your checkout |
| `lnInclude/`, `Make/<WM_OPTIONS>/` | beside the source, in the checkout: wmake's object cache (git-ignored, never commit) |
| Libraries, executables | `$PGF_BUILD_ROOT/<build key>/lib`, `…/bin` (the prefix; `pgf build --print-prefix` names it) |
| wmake's output | `<prefix>/build.log`; `pgf build -v` streams it instead |

[`pgf help build-selection`](pgf-reference.md#pgf-help-build-selection) and [`pgf help config`](pgf-reference.md#pgf-help-config) explain the build key, the build store `PGF_BUILD_ROOT` and how a command picks its build.

OpenFOAM v2606 embeds no RPATH, so a prefix works anywhere as long as its `lib/` is on `LD_LIBRARY_PATH`. Nothing goes into OpenFOAM's own user output folders (`$FOAM_USER_LIBBIN`, `$FOAM_USER_APPBIN`).

<details>
<summary>When a prefix counts as complete: the build record</summary>

A prefix is complete once its `.pgf-build.json`, written last, exists; a DEM build records `"variant": "yade1"` there, a normal one `"yade0"`. That record's fields, the per-key lock and the registry of checkouts are in `utilities/pgf/build.sh` and `utilities/pgf/registry.py`.

</details>

## Editing and rebuilding

After editing the sources, run `pgf build` again. The new sources have a new key, so the build goes into a new prefix and recompiles only what wmake finds changed. An unchanged tree is a cache hit and returns at once. The previous prefix stays as it was for whatever still uses it; `pgf gc` removes old ones.

Do not run `wmake` yourself inside `pgf shell`: there the user output directories point at the active build's prefix, so a `wmake` would overwrite a build that its key says came from other sources.

`pgf shell` refuses it with `pgf: refusing wmake: it would install into the cached build <key>.` and a pointer to `pgf build`.

(OpenFOAM's own `wmake` for coded functions, under a case's `dynamicCode/`, is not affected.)

## Switching variants

`wmake` recompiles by source timestamp and does not notice that `WITH_YADE` changed. So the in-tree objects of the targets whose code differs between the variants (the pyrolysis library and the solver) belong to one variant at a time.

`pgf build` records which variant built them; when you build the other one, it drops those targets' `Make/<WM_OPTIONS>/` first and says so:

```
INFO switching to the DEM variant: cleaned the normal objects of pyrolysisModels porousGasificationFoam; they recompile now
```

So `pgf build`, `pgf build --yade`, `pgf build` works with no clean in between. When the wanted prefix already exists, `pgf build` reuses it and leaves the objects alone.

## YADE DEM coupling

`--yade` turns on the `DEM` library target and compiles the pyrolysis library and the solver with `WITH_YADE=1`, which switches on the `#ifdef WITH_YADE` coupling code. Without it the solver has no DEM support and Yade hangs waiting for MPI communication.

Building needs no YADE: `pgf build --yade` compiles nothing from it. The OpenFOAM half of the coupling, `pgfDemCoupler`, is PGF code that needs only OpenFOAM, MPI and the `PgfDemBridge` submodule. Running a DEM case needs a YADE built with MPI from yade-pgf at the pin; [Install the DEM coupling](install-dem.md) builds it and checks the coupling.

### The protocol

PGF links nothing from YADE and includes none of its headers.

`pgfDemCoupler` and YADE's `PgfCoupling` engine (`pkg/openfoam/PgfCoupling.cpp` in yade-pgf, built into `libpkg_openfoam.so`) both build the same `PgfDemBridge` (protocol v3, [#328](https://github.com/trymarz/porousGasificationFoam/issues/328)).

A startup handshake checks that both sides agree, the buffer layout included, and stops both by name on a mismatch; what it compares: [DEM exchange → start and stop](dem-exchange.md#start-and-stop).

This run-time check replaces any build-time check of the buffer layout.

### The submodule and its pin

yade-pgf is the submodule `submodules/yade-pgf` (`.gitmodules`). The pinned commit is the gitlink in this repository's tree:

```bash
git submodule update --init submodules/yade-pgf
git ls-tree HEAD submodules/yade-pgf     # the pinned commit
git submodule status submodules/yade-pgf # a leading '+' means the checkout differs from the pin
```

When the pin moves, rebuild YADE. PGF's `--yade` build does not depend on the pin, so its key ignores it.

`submodules/PgfDemBridge` holds the core of coupling v2 ([#328](https://github.com/trymarz/porousGasificationFoam/issues/328), [PgfDemBridge](https://github.com/trymarz/PgfDemBridge), GPL-3.0-or-later). `pgf build --yade` compiles it into `liblambdaDotModel` (`porousGasificationMedia/DEM/pgfDemCoupler/PgfDemBridge.C`), so the submodule must be checked out at the pin (`git submodule update --init submodules/PgfDemBridge`); `pgf build --yade` refuses a bridge that is off the pin, has local changes or is not checked out. YADE builds the same checkout (`-DPGFDEMBRIDGE_DIR`, [Install the DEM coupling](install-dem.md)), so this is the only bridge pin; `pgf doctor --yade` checks the bridge commit `yade -v` names against it.

### The pin checks

`pgf shell --yade` (and `run`, `status`, `doctor`, `test dem`) checks the yade binary (`YADE_BIN`, or `yade` on `PATH`) against the pin, with three verdicts:

- **The pinned commit:** OK.
- **Another commit with the same coupling API:** a warning, since it can still give other results.
- **Another coupling API:** a failure.

`pgf test dem` refuses any yade that is not OK, because its baselines were made with the pin ([`pgf help test`](pgf-reference.md#pgf-help-test) names the override). `pgf doctor --yade` shows the verdict with the command that fixes it ([`pgf help doctor`](pgf-reference.md#pgf-help-doctor)); the rules are in `utilities/pgf/coupling.sh`.

### `YADE_TRUNK`

`YADE_TRUNK` is the yade-pgf source checkout. The build compiles nothing from it; a DEM build only records it and its coupling API hash in `.pgf-build.json`. `pgf` uses it for the pin checks above (its `PgfCoupling` sources and `py/mpy.py`).

With `--yade`, `pgf` defaults `YADE_TRUNK` to `submodules/yade-pgf`; set it (or `pgf setup --yade-trunk DIR`) to use another checkout.

## Cleaning

`./Allwclean` cleans this checkout's in-tree cache: `lnInclude/` and `Make/<WM_OPTIONS>/` of every target, through `wclean`. Built prefixes are not touched; `pgf gc` removes those. Switching variants does not need it.

Two cases do need a clean: renamed or deleted headers, and a change of OpenFOAM tree.

<details>
<summary>Stale cache after renaming headers or changing OpenFOAM</summary>

`wmake` does not prune a symlink in `lnInclude/` whose source you deleted or renamed. It dangles, so an include of it fails loudly instead of picking up stale content. Run `./Allwclean` after renaming or deleting headers.

The cache also records the headers of the OpenFOAM tree it was built against. After a change of OpenFOAM tree (another version, a reinstall), `make` can stop with `No rule to make target '…/lnInclude/….H'`. `pgf build` and `pgf doctor` then name the stale targets; run `pgf build clean`, then `pgf build`. pgf does not clean on its own.

</details>

## Choosing targets

`pgf build [clean]` acts on all active targets, which you switch on or off with flags; later flags override earlier ones. Every option: [`pgf help build`](pgf-reference.md#pgf-help-build) and `utilities/pgf/build.sh --help`.

```bash
pgf build --apps-only                          # apps on, libs off
pgf build clean --reset-all --radiationModels  # all off, then radiationModels on: clean only that
pgf build --all --no-DEM                       # everything except DEM
```

`./Allwmake` is `pgf build --all --no-DEM` and `./Allwclean` is `pgf build clean --all` (which cleans DEM too); both forward extra arguments.

| Target | Type | Depends on |
|---|---|---|
| DEM (off unless `--yade`) | library | — |
| fieldPorosityModel | library | — |
| radiationModels | library | — |
| thermophysicalModels | 4 libraries | — |
| flowResistanceModels | library | fieldPorosityModel, thermophysicalModels |
| pyrolysisModels | library | thermophysicalModels; DEM with `--yade` |
| porousGasificationFoam | executable | all libraries (DEM with `--yade`) |

## Apptainer images

`pgf pack` turns one PGF commit into an Apptainer image; [Apptainer images](containers.md) shows how to build and run one. The code is `utilities/pgf/pack.sh`.

The image is built from a commit, never from the working tree, and copies nothing from a host build. It compiles PGF with `pgf build` and, for the DEM variant, yade-pgf at the commit's [pin](#the-submodule-and-its-pin), without a GUI.

<details>
<summary>Which commit is packed, the base image, the image name and its manifest</summary>

The commit is HEAD, which must be clean, or the commit of an existing build named on the command line; a build made from a dirty tree has no commit and cannot be packed. The pinned yade-pgf source comes from `YADE_TRUNK` or `submodules/yade-pgf`, whichever has the pinned commit. [`pgf help pack`](pgf-reference.md#pgf-help-pack) gives the selection rules.

The base image is that of `container/pgf-toolchain.def` (ESI's OpenFOAM image), with the same `openfoam2606-dev` package. The image is named by commit, `pgf-<commit12>-yade<0|1>.sif`, not by build key: the key depends on the compiler, and the image's gcc differs from the host's.

`/opt/pgf/manifest.json` records the commit, the image's own build key, the yade-pgf pin and coupling API hash, the PgfDemBridge pin, the base image, gcc, the OS, and the Open MPI, VTK (DEM image only) and uv versions; `pgf status` shows it, and `pgf` reads the pin from it, so the [pin checks](#the-pin-checks) work inside the image.

The image also holds `uv`, pinned by version and checksum in `pack.sh`, and `utilities/py_utils/.venv` synced from its `uv.lock` at build time; `/etc/uv/uv.toml` keeps `uv run` offline and without a cache, since the image is read-only.

</details>

`pgf pack --dry-run` writes the build context and the image definition without building, to inspect them. [`pgf help pack`](pgf-reference.md#pgf-help-pack) says where the build context goes and covers `PGF_PACK_DIR`.

[← Back to the table of contents](README.md)
