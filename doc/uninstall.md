# Clean rebuild and uninstall

This page undoes what [Installing](install.md) and `pgf` set up: first a clean rebuild that keeps PGF, then removing PGF, YADE and OpenFOAM.

## Clean rebuild

PGF's *in-tree build cache* (`lnInclude/` and `Make/<WM_OPTIONS>/` in each library and the solver) remembers the OpenFOAM tree it was built with. So after you switch to another OpenFOAM, or install it elsewhere, the next build can stop with `No rule to make target …/lnInclude/…` ([#360](https://github.com/trymarz/porousGasificationFoam/issues/360)).

Clean the cache, point pgf at the OpenFOAM you use now, and build again:

```bash
./Allwclean                 # same as pgf build clean --all, DEM targets included
./pgf setup --foam-bashrc <OpenFOAM>/etc/bashrc
pgf build                   # add --yade for the DEM variant
```

`./Allwclean` leaves the finished builds in the build store alone; `pgf gc` removes the ones no checkout uses ([`pgf help gc`](pgf-reference.md#pgf-help-gc)).

## Removing PGF

Besides the checkout, pgf writes only to the places below. `pgf status` prints where they are on your machine; the table shows the defaults.

| What | Default location | Made by |
|---|---|---|
| The `pgf` link | `~/.local/bin/pgf` | `pgf setup` |
| Bash completion | `~/.local/share/bash-completion/completions/pgf` | `pgf setup` |
| User settings | `~/.config/pgf/` | `pgf setup`, `pgf config` |
| Checkout settings | `<checkout>/.pgf.conf` | `pgf setup --checkout` |
| Run records, last test outcomes | `~/.local/state/pgf/` | `pgf run`, `pgf test` |
| Cached yade commit lookups | `~/.cache/pgf/` | `pgf doctor`, `pgf test dem` |
| Builds | `$WM_PROJECT_USER_DIR/pgf-builds` | `pgf build` |
| Test runs and scratch | `$TMPDIR/pgf-runs-$USER` | `pgf test` |
| Case copies | `$WM_PROJECT_USER_DIR/run/<branch>/` | `pgf copy` |

`$WM_PROJECT_USER_DIR` is OpenFOAM's per-user directory, for v2606 usually `~/OpenFOAM/$USER-v2606`. The last three places can be moved with `PGF_BUILD_ROOT`, `PGF_RUN_ROOT` and `PGF_CASE_ROOT`, and the `~/.config`, `~/.local` and `~/.cache` ones with the `XDG_*_HOME` variables.

To remove PGF at the default locations, delete everything but the case copies, then the checkout itself. Keep the case copies if they hold results you want.

```bash
rm -f ~/.local/bin/pgf ~/.local/share/bash-completion/completions/pgf
rm -rf ~/.config/pgf ~/.local/state/pgf ~/.cache/pgf
rm -rf "${TMPDIR:-/tmp}/pgf-runs-$USER"
rm -rf ~/OpenFOAM/$USER-v2606/pgf-builds
rm -rf <checkout>           # the git clone, with its submodules
```

## Removing YADE (DEM coupling)

The YADE built for [DEM coupling](install.md#3-dem-coupling-optional) lives in its install prefix and its build tree:

```bash
rm -rf ~/.local/opt/yade-pgf ~/.cache/yade-pgf-build
```

The system packages it needed stay; remove them with `apt` if nothing else uses them. If you swapped VTK packages for the build ([ParaView and YADE's VTK](install.md#paraview-and-yades-vtk)), `sudo apt-mark auto libvtk9.3` lets `apt autoremove` take the runtime library again.

## Removing OpenFOAM

Remove OpenFOAM only if nothing else uses it. For ESI's package:

```bash
sudo apt-get remove openfoam2606-dev
```

An OpenFOAM built from source is its own directory tree (`OpenFOAM-v2606`, `ThirdParty-v2606`).

`~/OpenFOAM/$USER-v2606` holds your OpenFOAM user files as well as PGF's builds and case copies; remove it only when none of them is needed.

[← Back to the table of contents](README.md)
