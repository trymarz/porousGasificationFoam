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

It installs to `/usr/lib/openfoam/openfoam2606`; `pgf setup` finds it there. To check it:

```bash
source /usr/lib/openfoam/openfoam2606/etc/bashrc && foamVersion   # OpenFOAM-v2606
```

Without OpenFOAM's own tutorials, as with `openfoam2606-dev` alone, every `Allrun` prints `No OpenFOAM tutorials?`. It is harmless: PGF's tutorials are in its checkout. `sudo apt-get install openfoam2606-tutorials` silences it.

**From source**, if ESI has no package for your system: follow ESI's build guide for v2606 (OpenFOAM-v2606 and ThirdParty-v2606 sources, `./Allwmake -j`). Then name its `etc/bashrc` once with `./pgf setup --foam-bashrc <OpenFOAM-v2606>/etc/bashrc` in step 2.

## 2. PGF

```bash
git clone https://github.com/trymarz/porousGasificationFoam.git
cd porousGasificationFoam
./pgf setup --yes      # finds OpenFOAM, links pgf into ~/.local/bin
pgf build              # libraries and solver
```

This builds `main`, the latest sources. To build a tested release instead, check out its tag right after `cd porousGasificationFoam`, before `pgf build`; the tags and their notes are on the [Releases page](https://github.com/trymarz/porousGasificationFoam/releases):

```bash
git checkout v2606-testing-2   # a release tag; git checkout main goes back to the latest
```

`pgf copy` files a tutorial copy under the checkout's branch, for example `run/main/…` on `main`; on a tag it uses the commit, `run/<commit>/…`. It prints the copy's path and the `pgf run` line for it.

If `pgf setup` warns that `~/.local/bin is not on your PATH` (a new account: Debian and Ubuntu add it only at the next login once it exists), run `export PATH="$HOME/.local/bin:$PATH"` first.

No submodule is needed without DEM. `pgf doctor` checks the whole setup ([`pgf help doctor`](pgf-reference.md#pgf-help-doctor)). Then copy and run a first tutorial, as in steps 3 and 4 of the [README quick start](../README.md#quick-start). [The pgf tool → Settings](pgf.md#settings) says what setup saves and where.

## 3. DEM coupling (optional)

DEM cases need YADE from [trymarz/yade-pgf](https://github.com/trymarz/yade-pgf) (branch `pgf-main`: YADE 2026.1.0 plus the per-particle `lambda` state and the `PgfCoupling` engine), at the commit PGF pins. Upstream YADE does not work: the per-particle state and the engine exist only in the fork. How the pin and the protocol work: [the build system → YADE DEM coupling](build.md#yade-dem-coupling).

This step has five parts: system packages, the pinned sources, the YADE build, the DEM build of PGF, and a first DEM run.

**System packages.** Install YADE's build dependencies and the Python modules that the DEM tutorial scripts import (`scipy`, for one):

```bash
sudo apt-get install cmake git g++ python3-dev python3-numpy python3-scipy python3-mpi4py python3-mpmath python3-matplotlib python3-ipython python3-pygraphviz python3-xlib python3-sphinx python3-tk libboost-all-dev libeigen3-dev libgts-dev libcgal-dev libvtk9-dev libsqlite3-dev libbz2-dev zlib1g-dev libopenblas-dev libsuitesparse-dev libmetis-dev coinor-libclp-dev libmpfr-dev libmpfrc++-dev libmpc-dev
```

This is the list `pgf pack` installs (`PGF_PACK_YADE_DEPS` in `utilities/pgf/pack.sh`). It is shorter than the one in [YADE's installation guide](https://yade-dem.org/doc/installation.html): no GUI, no documentation build, and no `python3-pyqt5.qtwebkit`, which Debian 13 and Ubuntu 26.04 no longer have. On Debian 13, `libvtk9-dev` cannot be installed beside ParaView's Python package; [ParaView and YADE's VTK](#paraview-and-yades-vtk) below shows how to have both. On Ubuntu 26.04 the two install side by side.

**The pinned sources.** The *pin* is the submodule `submodules/yade-pgf`. YADE and PGF's DEM build both compile the coupling core from `submodules/PgfDemBridge`, PGF's only pin of it, so check out both. Do not use `--recursive`: yade-pgf's `data` submodule is private.

```bash
git submodule update --init submodules/yade-pgf submodules/PgfDemBridge
```

To build from a yade-pgf clone of your own instead, check out the pinned commit (`git ls-tree HEAD submodules/yade-pgf` prints it) and pass `--yade-trunk DIR` to `pgf setup` below.

**Build YADE.** The steps are those of [YADE's installation guide](https://yade-dem.org/doc/installation.html) (`submodules/yade-pgf/doc/sphinx/installation.rst`), with PGF's CMake flags. Run them in a plain shell, one that has not sourced OpenFOAM:

```bash
src="$PWD/submodules/yade-pgf" bridge="$PWD/submodules/PgfDemBridge"
mkdir -p ~/.cache/yade-pgf-build && cd ~/.cache/yade-pgf-build
cmake "$src" -DCMAKE_INSTALL_PREFIX=$HOME/.local/opt/yade-pgf -DENABLE_GUI=OFF -DNOSUFFIX=ON \
    -DCMAKE_BUILD_TYPE=Release -DPYTHON_EXECUTABLE=/usr/bin/python3 -DPGFDEMBRIDGE_DIR="$bridge"
make -j4 install        # 30-60 min
cd -                    # back to the PGF checkout
```

What each flag is for:

- `-DENABLE_GUI=OFF`: PGF drives YADE from scripts; the GUI needs the Qt packages left out above.
- `-DNOSUFFIX=ON`: the binary is `yade`, not `yade-2026.1.0`, so the path below stays the same when the pin moves.
- `-DPYTHON_EXECUTABLE=/usr/bin/python3`: YADE uses the `apt` packages of the system Python (Boost.Python, numpy, mpi4py), so it is built with `/usr/bin/python3` even when conda, a venv or pyenv comes first on `PATH`. Without the flag, CMake can stop with `NOT FOUND:libboost-python`. pgf runs on the same Python ([`pgf help environment`](pgf-reference.md#pgf-help-environment)), and `pgf doctor --yade` checks that yade does.
- `-DPGFDEMBRIDGE_DIR`: the coupling core YADE's `PgfCoupling` builds; required. `yade -v` then names its commit (`…-bridge-a0c549b`), which `pgf doctor --yade` checks against PGF's pin.

Three things decide whether the build succeeds:

- **One MPI.** YADE and the solver run in one `mpirun`, so YADE, `mpi4py` and OpenFOAM must use the same Open MPI: the system Open MPI that `openfoam2606-dev` uses, not a ThirdParty or conda one. That is why the shell must not have sourced OpenFOAM. CMake must not print `MPI NOT FOUND, YADE-OpenFOAM coupling disabled`.
- **Memory.** Each `make` job needs about 3 GB, so pick `-jN` from your RAM, not your cores: `-j4` on 16 GB, `-j2` on 8 GB, and close other large programs first. If the compiler is still killed (`Killed signal terminated program cc1plus`), rerun `make` with a lower `-j`; it resumes.
- **The build tree.** `~/.cache/yade-pgf-build` can be deleted after `make install`; keeping it makes a rebuild faster when the pin moves.

`$HOME/.local/opt/yade-pgf/bin/yade -v` then prints `Yade version: 2026.1.0-git-<commit>`: in a git checkout yade-pgf puts the commit into its version, where `pgf doctor` reads it.

**Build and check the DEM variant of PGF.** In the PGF checkout, where `cd -` above went back to:

```bash
./pgf setup --yade-bin $HOME/.local/opt/yade-pgf/bin/yade
pgf build --yade
pgf doctor --yade      # yade at the pin, with MPI and its Python modules; DEM problems are failures here
```

**Run a DEM tutorial.** When a copy has an active `constant/yadeProperties`, `pgf run` picks the DEM build by itself. The copy's `Allrun` starts 2 YADE and 2 solver ranks in one `mpirun` (`pgf dem run`); the run takes a few minutes:

```bash
pgf copy MicroTGA-DEM_lambdaDotOff
pgf run ~/OpenFOAM/$USER-v2606/run/main/MicroTGA-DEM_lambdaDotOff   # on main; pgf copy prints the path
```

The case's `log.yade` then holds the solver's `DEM coupling: active` and the handshake on both sides, `pgfDemCoupler: handshake ok, protocol v2` and `PgfCoupling: handshake ok, protocol v2`. What else the two sides print at start and end: [DEM exchange → Start and stop](dem-exchange.md#start-and-stop). On a host whose only network is `lo`, or one with docker or libvirt bridges, Open MPI can hang the coupled run; `pgf` restricts it to loopback by itself (`PGF_MPI=auto`; [`pgf help config`](pgf-reference.md#pgf-help-config)).

To check a build without running a case: a `--yade` solver links `liblambdaDotModel` (which holds `pgfDemCoupler`), and a normal build does not. The solver is on `PATH` only in pgf's environment, so check it there:

```bash
pgf shell --yade -- bash -c 'ldd "$(command -v porousGasificationFoam)" | grep liblambdaDotModel'
```

It must print a path; `not found` means the directory holding the library is not on `LD_LIBRARY_PATH`.

**When the pin moves.** After a `git pull` that moves `submodules/yade-pgf` or `submodules/PgfDemBridge`, rerun the `git submodule update` line above (without `--init`) and rebuild YADE; `pgf doctor --yade` names the commits when they differ.

## ParaView and YADE's VTK

YADE needs VTK, because DEM cases such as `MicroTGA-DEM_lambdaDot_common` write their sphere output with `VTKRecorder` (C++, in `libpost_vtk.so`). [`pgf view`](paraview.md) needs ParaView with Python, `python3-paraview`.

**On Ubuntu 26.04** install both; there is nothing more to do.

**On Debian 13** the two clash. `libvtk9-dev`, which building YADE needs, depends on `python3-vtk9`, and `python3-vtk9` and `python3-paraview` both ship the Python package `vtkmodules`, so apt installs only one of them. Running YADE needs only the runtime library `libvtk9.3`, which does not clash. So keep ParaView day to day and swap only to build YADE:

1. Day to day, keep `paraview python3-paraview` and the runtime `libvtk9.3`. `libvtk9.3` is usually marked as automatically installed, so keep `apt autoremove` from taking it: `sudo apt-mark manual libvtk9.3`.
2. To build or rebuild YADE (for example when the pin moves), swap: `sudo apt install libvtk9-dev` (removes `python3-paraview`), build YADE, then `sudo apt install python3-paraview` (removes `libvtk9-dev` and `python3-vtk9` again). The installed YADE keeps working; `ldd <yade lib dir>/libpost_vtk.so | grep 'not found'` should print nothing.
3. If you need both at once, use a Kitware ParaView binary (its own Python and VTK, no apt packages) with its `bin/` first on `PATH`, and keep `libvtk9-dev`.

What each VTK package is for: `libvtk9-dev` gives the headers and `VTK_DIR=/usr/lib/x86_64-linux-gnu/cmake/vtk-9.3` for configuring and compiling YADE; `libvtk9.3` gives the `libvtk*-9.3.so.1` that `libyade.so`, `libpost_vtk.so` and others link at run time. On Ubuntu 26.04, read `9.5` for `9.3`. Neither YADE's Python modules nor PGF's DEM scripts import the `vtk` Python module: `yade.export.VTKExporter` and the cases' `MPI_lambda.py` write VTK files as text. `pgf build --yade` does not need VTK either.

`pgf doctor` reports, under "ParaView", whether the ParaView on your `PATH` has Python.

[← Back to the table of contents](README.md)
