# The pgf tool

`pgf` is PGF's command-line tool. It makes sure you always know which PGF and which yade a case ran with, even when you work with several versions.

To do that, `pgf` builds each checkout into its own build, keyed by sources, variant, OpenFOAM and compiler versions. It runs every case and test in a clean environment with the matching build, and records which one it used.

```mermaid
flowchart LR
    S["Settings<br/>OpenFOAM, yade, directories"] --> B["Builds<br/>one per checkout and toolchain"]
    B --> R["Runs<br/>cases and tests with a known build"]
    R --> C["Run record<br/>which build ran"]
```

`pgf` manages three areas, and has a few other commands:

- **[Settings](#settings):** which OpenFOAM, yade and directories to use (`setup`, `config`, `doctor`).
- **[Builds](#builds):** a build of its own for each checkout (`build`, `builds`, `use`, `gc`).
- **[Runs](#runs):** cases and tests, run with a known build (`copy`, `run`, `dem`, `view`, `contract`, `shell`, `test`).
- **Other:** what pgf uses now (`status`), an image of a commit ([`pack`](containers.md)), the root scripts (`tools`) and help (`help`).

**Which checkout.** `pgf` works on *the checkout it runs from*: the one `pgf setup` put on your `PATH`, or another worktree when you call its `./pgf`. The directory you run it from does not change which checkout or build pgf uses; it only matters for a path you give, such as a case, which is read relative to it.

**Status.** `pgf status` shows what pgf uses now: the checkout, the settings files, the build and your case copies.

**Help.** `pgf help` is the reference: it lists the commands and the help topics. `pgf help <command>` (or `pgf <command> --help`) explains one command, and `pgf help <topic>` explains one topic (`build-selection`, `run-record`, `environment`).

`pgf help --all` shows every page at once, through `less` on a terminal so you can search it; piped, it prints plain text. The same pages are on one page as the [pgf reference](pgf-reference.md). `pgf tools` describes the scripts at the top of the checkout.

To set pgf up and run a first case, follow the [quick start](../README.md#quick-start).

## Settings

*Settings* say which OpenFOAM and yade to use, where builds, scratch and case copies go, and, per checkout, which build to use. They live in two files of `KEY=value` lines:

- **User file:** `~/.config/pgf/env.conf`, for every checkout. `pgf setup` writes it.
- **Checkout file:** `.pgf.conf` at the top of the checkout pgf runs from, git-ignored, so each worktree has its own.

### Setting up

`pgf setup` is the first command you run, once per machine. It finds OpenFOAM (and yade, if you have it), saves where they are in the user file, links `~/.local/bin/pgf` to the checkout and installs Tab completion. Run it again after installing another OpenFOAM or yade, or to put another worktree's `pgf` on your `PATH`.

```bash
./pgf setup         # asks, then saves and links
./pgf setup --yes   # takes what it finds

# use the OpenFOAM installation whose etc/bashrc you name,
# instead of the one pgf setup finds by itself
./pgf setup --foam-bashrc ~/OpenFOAM/OpenFOAM-v2606/etc/bashrc
```

To make the `pgf` command run another worktree's pgf, run `./pgf setup --link-only --force` in that worktree. All options, and where setup looks: [`pgf help setup`](pgf-reference.md#pgf-help-setup).

### Viewing and changing settings

```bash
pgf config get PGF_MPI                       # one value
pgf config set PGF_MPI=loopback --checkout   # only for the checkout pgf runs from
pgf config                                   # every value and where it came from
```

The checkout file wins over the user file, and the environment or a `--set KEY=VALUE` option wins over both. Every key and its default: [`pgf help config`](pgf-reference.md#pgf-help-config).

### Checking the setup

`pgf doctor` answers one question: can you build and run cases, and if not, what do you fix? Run it after `pgf setup`, after changing a setting, or when a build or a run fails. It only reads; it changes nothing.

```bash
pgf doctor          # check everything; DEM problems are only warnings
pgf doctor --yade   # you need DEM: no yade or no coupling sources is a failure
```

It checks OpenFOAM, the checkout's builds, yade and the DEM coupling, MPI, ParaView, and whether `pgf` is on your `PATH`. Each problem gets a `fix:` line saying what to run. A verdict closes the output, and `pgf doctor` exits 1 if any check fails. Every check: [`pgf help doctor`](pgf-reference.md#pgf-help-doctor).

## Builds

A *build* is a compiled solver with its libraries, in a directory of its own under `$PGF_BUILD_ROOT` (by default `~/OpenFOAM/<user>-v2606/pgf-builds`). Its key comes from the sources, the variant (with or without DEM), OpenFOAM and the compiler. So each checkout state gets its own build, reused while the key matches and never overwritten.

[Installing](install.md) covers a first build, [the build system](build.md) how builds work, and [`pgf help config`](pgf-reference.md#pgf-help-config) every directory setting.

```bash
pgf build                  # build the checkout pgf runs from; reused if unchanged
pgf build --yade           # the DEM variant, for cases with an active constant/yadeProperties
pgf builds                 # every build, the checkout that made it, the existing checkouts whose last build it is
pgf gc                     # remove old builds no checkout uses
```

**Using another build.** By default every command uses the build of the checkout pgf runs from. To use another, say an older commit's or another worktree's, select it: `--use SEL` for one command, or `eval "$(pgf use SEL)"` for the terminal. `pgf run` refuses a selected build that is not of that checkout's current sources, unless you add `--allow-stale`. Details: [`pgf help build-selection`](pgf-reference.md#pgf-help-build-selection).

## Runs

A *run* is a case run with a build, in a clean environment. It leaves things in three places (each setting and its default: [`pgf help config`](pgf-reference.md#pgf-help-config)):

- **Your cases:** `$PGF_CASE_ROOT/<branch>/<case>`, by default OpenFOAM's run dir, `~/OpenFOAM/<user>-v2606/run`.
- **Scratch:** `$PGF_RUN_ROOT`, by default `${TMPDIR:-/tmp}/pgf-runs-$USER`, for test runs and temporary files. Under `/tmp` it usually does not survive a reboot.
- **Records:** `~/.local/state/pgf/runs`, a line per run and the last result of each test tier.

```bash
pgf copy --list                       # the tutorials
pgf copy charOnlyMoveCases/serial     # copy one to $PGF_CASE_ROOT/<branch>/charOnlyMoveCases/serial
pgf run <case>                        # run its Allrun; or name Allclean or another script
pgf dem run -ndem 2 MPI_lambda.py     # in a DEM Allrun: Yade and the solver in one mpirun
pgf shell                             # an interactive shell in the same environment
pgf view <case>                       # open the results in ParaView
pgf contract <case>                   # check a DEM-coupled run against the mesh-scaffold contract
pgf test <tier>                       # run a regression tier
```

- **`copy`** copies the whole tutorial and records the checkout and commit it came from. `pgf run` then uses the build of that checkout's current sources, unless you select a build. An existing copy is kept unless `--force`. Run copies, not the tutorials in the checkout.
- **`run`** runs the script in the case directory and writes `<case>/.pgf-run.json`: the command, its exit status and the build it used. Details: [`pgf help run-record`](pgf-reference.md#pgf-help-run-record).
- **`dem run`** starts a coupled DEM run from the case directory: Yade and the solver in one `mpirun`. The DEM tutorials' `Allrun` scripts call it, so run them with `pgf run`. A stall watchdog stops a run that stays silent too long. Details: [`pgf help dem`](pgf-reference.md#pgf-help-dem); the coupled run itself: [DEM exchange → Start and stop](dem-exchange.md#start-and-stop).
- **`shell`** gives you OpenFOAM and the build on `PATH`, and little else from your own environment. `pgf shell -- <command>` runs one command there. Details: [`pgf help environment`](pgf-reference.md#pgf-help-environment).
- **`view`** opens the case in ParaView ([View results in ParaView](paraview.md)).
- **`contract`** reports, for a finished DEM-coupled run, how well the bodies keep the contract of [DEM coupling](theory-DEM.md). Details: [`pgf help contract`](pgf-reference.md#pgf-help-contract).
- **`test`** runs a regression tier ([regression testing](regression-testing.md)).

## Output

**Status lines.** They read `OK`, `WARN`, `FAIL`, `SKIP`, `INFO` (`PASS`/`FAIL` for tests). `setup`, `build`, `copy`, `run`, `test` and `pack` end with a `next:` block that suggests the command to run next.

**Colour.** It is on when both stdout and stderr are a terminal: `--color=auto|always|never` (or `PGF_COLOR`) and `NO_COLOR` control it, and log files never get colour codes.

[← Back to the table of contents](README.md)
