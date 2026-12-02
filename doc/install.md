# Installing porousGasificationFoam

This page takes a clean Debian 13, Ubuntu 24.04 or Ubuntu 26.04 machine to a running PGF on OpenFOAM v2606, with the optional DEM coupling to YADE. Steps 1 and 2 are all you need without DEM. To run on a server without building there, use an [Apptainer image](containers.md) instead.

## 1. OpenFOAM v2606

PGF builds on ESI's OpenFOAM v2606 (openfoam.com) and nothing else.

**From ESI's apt repository** (recommended). `openfoam2606-dev` brings OpenFOAM with its headers and `wmake`, the compiler and the system Open MPI:

```bash
sudo apt-get update
sudo apt-get install curl ca-certificates git python3
curl -s https://dl.openfoam.com/add-debian-repo.sh | sudo bash
sudo apt-get install openfoam2606-dev
```

It installs to `/usr/lib/openfoam/openfoam2606`, where `pgf setup` finds it. To check it:

```bash
source /usr/lib/openfoam/openfoam2606/etc/bashrc && foamVersion   # OpenFOAM-v2606
```

Without OpenFOAM's own tutorials, every `Allrun` prints `No OpenFOAM tutorials?`. It is harmless, since PGF's tutorials are in its own checkout; `sudo apt-get install openfoam2606-tutorials` silences it.

**From source**, if ESI has no package for your system: follow ESI's build guide for v2606 (OpenFOAM-v2606 and ThirdParty-v2606 sources, `./Allwmake -j`). Then, in step 2, tell pgf where it is with `./pgf setup --foam-bashrc <OpenFOAM-v2606>/etc/bashrc`.

## 2. PGF

```bash
git clone https://github.com/trymarz/porousGasificationFoam.git
cd porousGasificationFoam
./pgf setup --yes      # finds OpenFOAM, links pgf into ~/.local/bin
pgf build              # libraries and solver
pgf doctor             # checks the whole setup
```

This builds `main`, the latest sources; no submodule is needed without DEM. To build a tested release instead, check out its tag before `pgf build`, for example `git checkout v2606-testing-2` (`git checkout main` goes back). The tags and their notes are on the [Releases page](https://github.com/trymarz/porousGasificationFoam/releases).

If `pgf setup` warns that `~/.local/bin is not on your PATH`, run `export PATH="$HOME/.local/bin:$PATH"`. This happens on a new account: Debian and Ubuntu add the directory to `PATH` only at the next login after it exists.

You are ready to copy and run a first tutorial, as in steps 3 and 4 of the [quick start](../README.md#quick-start). `pgf copy` files each copy under the checkout's branch, for example `run/main/…`, or under the commit on a tag, `run/<commit>/…`; it prints the copy's path and the `pgf run` line for it.

What `pgf setup` saved, and where: [the pgf tool → Settings](pgf.md#settings). Every check `pgf doctor` makes: [`pgf help doctor`](pgf-reference.md#pgf-help-doctor).

## 3. DEM coupling (optional)

DEM cases need YADE built from [trymarz/yade-pgf](https://github.com/trymarz/yade-pgf), at the commit PGF pins. Upstream YADE does not work: the per-particle `lambda` state and the `PgfCoupling` engine exist only in this fork (branch `pgf-main`, YADE 2026.1.0). How the pin works: [the build system → YADE DEM coupling](build.md#yade-dem-coupling).

The step has five parts. Building YADE takes 30–60 minutes; the rest takes a few minutes.

### System packages

These are YADE's build dependencies and the Python modules the DEM tutorial scripts import:

```bash
sudo apt-get install cmake git g++ python3-dev python3-numpy python3-scipy python3-mpi4py python3-mpmath python3-matplotlib python3-ipython python3-pygraphviz python3-xlib python3-sphinx python3-tk libboost-all-dev libeigen3-dev libgts-dev libcgal-dev libvtk9-dev libsqlite3-dev libbz2-dev zlib1g-dev libopenblas-dev libsuitesparse-dev libmetis-dev coinor-libclp-dev libmpfr-dev libmpfrc++-dev libmpc-dev
```

On Debian 13, `libvtk9-dev` cannot be installed beside ParaView's Python package; see [ParaView and YADE's VTK](#paraview-and-yades-vtk).

<details>
<summary>Why this list and not YADE's own</summary>

This is the list `pgf pack` installs (`PGF_PACK_YADE_DEPS` in `utilities/pgf/pack.sh`). It is shorter than the one in [YADE's installation guide](https://yade-dem.org/doc/installation.html): no GUI, no documentation build, and no `python3-pyqt5.qtwebkit`, which Debian 13 and Ubuntu 26.04 no longer have.

</details>

### The pinned sources

In the PGF checkout, check out the two submodules. `submodules/yade-pgf` is the YADE pin. `submodules/PgfDemBridge` is the coupling core that both YADE and PGF's DEM build compile, so it is pinned only once, here.

```bash
git submodule update --init submodules/yade-pgf submodules/PgfDemBridge
```

Do not use `--recursive`: yade-pgf's `data` submodule is private.

To build from a yade-pgf clone of your own instead, check out the pinned commit (`git ls-tree HEAD submodules/yade-pgf` prints it) and later pass `--yade-trunk DIR` to `pgf setup`.

### Build YADE

Run this from the PGF checkout, in a plain shell that has **not** sourced OpenFOAM. YADE, `mpi4py` and the solver run in one `mpirun`, so they must all use the system Open MPI that `openfoam2606-dev` uses; a shell that has sourced OpenFOAM can bring in another one.

```bash
src="$PWD/submodules/yade-pgf" bridge="$PWD/submodules/PgfDemBridge"
mkdir -p ~/.cache/yade-pgf-build && cd ~/.cache/yade-pgf-build
cmake "$src" -DCMAKE_INSTALL_PREFIX=$HOME/.local/opt/yade-pgf -DENABLE_GUI=OFF -DNOSUFFIX=ON \
    -DCMAKE_BUILD_TYPE=Release -DPYTHON_EXECUTABLE=/usr/bin/python3 -DPGFDEMBRIDGE_DIR="$bridge"
make -j4 install        # 30-60 min
cd -                    # back to the PGF checkout
```

Each `make` job needs about 3 GB of memory, so choose `-j` by your RAM, not your cores: `-j4` on 16 GB, `-j2` on 8 GB.

When it is done, `$HOME/.local/opt/yade-pgf/bin/yade -v` prints `Yade version: 2026.1.0-git-<commit>`.

These are the steps of [YADE's installation guide](https://yade-dem.org/doc/installation.html) (`submodules/yade-pgf/doc/sphinx/installation.rst`), with PGF's CMake flags.

<details>
<summary>What each CMake flag is for</summary>

- `-DENABLE_GUI=OFF`: PGF drives YADE from scripts; the GUI needs the Qt packages left out above.
- `-DNOSUFFIX=ON`: the binary is `yade`, not `yade-2026.1.0`, so its path stays the same when the pin moves.
- `-DPYTHON_EXECUTABLE=/usr/bin/python3`: YADE uses the `apt` packages of the system Python (Boost.Python, numpy, mpi4py), so it is built with `/usr/bin/python3` even when conda, a venv or pyenv comes first on `PATH`. Without the flag, CMake can stop with `NOT FOUND:libboost-python`. pgf runs on the same Python ([`pgf help environment`](pgf-reference.md#pgf-help-environment)), and `pgf doctor --yade` checks that yade does.
- `-DPGFDEMBRIDGE_DIR`: the coupling core that YADE's `PgfCoupling` builds; required. `yade -v` then names its commit (`…-bridge-a0c549b`), which `pgf doctor --yade` checks against PGF's pin.

The `<commit>` in `yade -v` is there because yade-pgf, built in a git checkout, puts its commit into its version; `pgf doctor` reads it from there.

</details>

<details>
<summary>If the build fails</summary>

- **CMake prints `MPI NOT FOUND, YADE-OpenFOAM coupling disabled`.** YADE did not find the system Open MPI. Start again in a shell that has not sourced OpenFOAM, and without a ThirdParty or conda MPI first on `PATH`.
- **The compiler is killed** (`Killed signal terminated program cc1plus`). It ran out of memory. Close other large programs and rerun `make` with a lower `-j`; it resumes where it stopped.

The build tree `~/.cache/yade-pgf-build` can be deleted after `make install`; keeping it makes a rebuild faster when the pin moves.

</details>

### Build PGF for DEM

Back in the PGF checkout, tell pgf where YADE is, build the DEM variant and check it:

```bash
./pgf setup --yade-bin $HOME/.local/opt/yade-pgf/bin/yade
pgf build --yade
pgf doctor --yade
```

`pgf doctor --yade` checks that yade is at the pin, has MPI and finds its Python modules. Here DEM problems are failures, not warnings.

### A first DEM run

```bash
pgf copy MicroTGA-DEM_lambdaDotOff
pgf run ~/OpenFOAM/$USER-v2606/run/main/MicroTGA-DEM_lambdaDotOff   # the path pgf copy printed
```

`pgf run` sees the copy's active `constant/yadeProperties` and picks the DEM build by itself. The case's `Allrun` starts 2 YADE and 2 solver ranks in one `mpirun` (`pgf dem run`), and the run takes a few minutes.

The coupling works when the case's `log.yade` holds the solver's `DEM coupling: active` and the handshake on both sides: `pgfDemCoupler: handshake ok, protocol v2` and `PgfCoupling: handshake ok, protocol v2`. What else the two sides print: [DEM exchange → Start and stop](dem-exchange.md#start-and-stop).

<details>
<summary>Checking the build without running a case</summary>

A `--yade` solver links `liblambdaDotModel` (which holds `pgfDemCoupler`); a normal build does not. The solver is on `PATH` only in pgf's environment, so check it there:

```bash
pgf shell --yade -- bash -c 'ldd "$(command -v porousGasificationFoam)" | grep liblambdaDotModel'
```

It must print a path. `not found` means the directory holding the library is not on `LD_LIBRARY_PATH`.

</details>

<details>
<summary>If the coupled run hangs</summary>

On a host whose only network is `lo`, or one with docker or libvirt bridges, Open MPI can hang the coupled run. pgf restricts it to loopback by itself (`PGF_MPI=auto`; [`pgf help config`](pgf-reference.md#pgf-help-config)).

</details>

### When the pin moves

After a `git pull` that moves `submodules/yade-pgf` or `submodules/PgfDemBridge`, rerun `git submodule update submodules/yade-pgf submodules/PgfDemBridge` and rebuild YADE. `pgf doctor --yade` names the commits when they differ.

## ParaView and YADE's VTK

YADE needs VTK: DEM cases such as `MicroTGA-DEM_lambdaDot_common` write their sphere output with `VTKRecorder` (C++, in `libpost_vtk.so`). [`pgf view`](paraview.md) needs ParaView with Python, `python3-paraview`.

On **Ubuntu 26.04**, install both; there is nothing more to do.

On **Debian 13**, the two clash. Building YADE needs `libvtk9-dev`, which depends on `python3-vtk9`; `python3-vtk9` and `python3-paraview` both ship the Python package `vtkmodules`, so apt installs only one of them. Running YADE needs only the runtime library `libvtk9.3`, which does not clash. So keep ParaView day to day, and swap in the VTK headers only while you build YADE:

```bash
sudo apt-mark manual libvtk9.3      # once: keep apt autoremove from taking the runtime library
sudo apt install libvtk9-dev        # removes python3-paraview
#   ... build YADE ...
sudo apt install python3-paraview   # removes libvtk9-dev and python3-vtk9 again
```

The installed YADE keeps working: `ldd <yade lib dir>/libpost_vtk.so | grep 'not found'` should print nothing. If you need both at once, use a Kitware ParaView binary (its own Python and VTK, no apt packages) with its `bin/` first on `PATH`, and keep `libvtk9-dev`.

`pgf doctor` reports, under "ParaView", whether the ParaView on your `PATH` has Python.

<details>
<summary>What each VTK package is for</summary>

- `libvtk9-dev` gives the headers and `VTK_DIR=/usr/lib/x86_64-linux-gnu/cmake/vtk-9.3`, for configuring and compiling YADE.
- `libvtk9.3` gives the `libvtk*-9.3.so.1` that `libyade.so`, `libpost_vtk.so` and others link at run time.

On Ubuntu 26.04, read `9.5` for `9.3`. Neither YADE's Python modules nor PGF's DEM scripts import the `vtk` Python module: `yade.export.VTKExporter` and the cases' `MPI_lambda.py` write VTK files as text. `pgf build --yade` does not need VTK either.

</details>

[← Back to the table of contents](README.md)
