# Installing porousGasificationFoam

This page takes a clean Debian 13, Ubuntu 24.04 or Ubuntu 26.04 machine to a running PGF on OpenFOAM v2606, with the optional DEM coupling to YADE. Steps 1 and 2 are all you need without DEM. To run on a server without building there, use an [Apptainer image](containers.md) instead.

---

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

**From source**, if ESI has no package for your system: follow ESI's build guide for v2606 (OpenFOAM-v2606 and ThirdParty-v2606 sources, `./Allwmake -j`). Then name its `etc/bashrc` once with `./pgf setup --foam-bashrc <OpenFOAM-v2606>/etc/bashrc` in step 2.

---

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

---

## 3. DEM coupling (optional)

DEM cases need YADE from [trymarz/yade-pgf](https://github.com/trymarz/yade-pgf) (branch `pgf-main`: YADE 2026.1.0 plus the per-particle `lambda` state and the `PgfCoupling` engine), at the commit PGF pins. Upstream YADE does not work: the per-particle state and the engine exist only in the fork. How the pin and the protocol work: [the build system → YADE DEM coupling](build.md#yade-dem-coupling).

**System packages.** Install YADE's build dependencies and the Python modules that the DEM tutorial scripts import (`scipy`, for one). This is the list `pgf pack` installs (`PGF_PACK_YADE_DEPS` in `utilities/pgf/pack.sh`). It is shorter than the one in [YADE's installation guide](https://yade-dem.org/doc/installation.html): no GUI, no documentation build, and no `python3-pyqt5.qtwebkit`, which Debian 13 and Ubuntu 26.04 no longer have:

```bash
sudo apt-get install cmake git g++ python3-dev python3-numpy python3-scipy python3-mpi4py python3-mpmath python3-matplotlib python3-ipython python3-pygraphviz python3-xlib python3-sphinx python3-tk libboost-all-dev libeigen3-dev libgts-dev libcgal-dev libvtk9-dev libsqlite3-dev libbz2-dev zlib1g-dev libopenblas-dev libsuitesparse-dev libmetis-dev coinor-libclp-dev libmpfr-dev libmpfrc++-dev libmpc-dev
```

On Debian 13, `libvtk9-dev` cannot be installed beside `python3-paraview` ([ParaView and Yade's VTK](#paraview-and-yades-vtk)). On Ubuntu 26.04 the two install side by side.

**yade-pgf at the pin.** The pin is the submodule `submodules/yade-pgf`. YADE and PGF's DEM build both compile the coupling core from `submodules/PgfDemBridge`, PGF's only pin of it, so check out both (not `--recursive`: yade-pgf's `data` submodule is private):

```bash
git submodule update --init submodules/yade-pgf submodules/PgfDemBridge
```

To build from a yade-pgf clone of your own instead, check out the pinned commit (`git ls-tree HEAD submodules/yade-pgf` prints it) and pass `--yade-trunk DIR` to `pgf setup` below.

**Build YADE.** The steps are those of [YADE's installation guide](https://yade-dem.org/doc/installation.html) (`submodules/yade-pgf/doc/sphinx/installation.rst`), with PGF's CMake flags:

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
- `-DPYTHON_EXECUTABLE=/usr/bin/python3`: ties YADE to the system Python, whose `apt` packages it uses ([One Python](#pitfalls)).
- `-DPGFDEMBRIDGE_DIR`: the coupling core YADE's `PgfCoupling` builds; required. `yade -v` then names its commit (`…-bridge-a0c549b`), which `pgf doctor --yade` checks against PGF's pin. When that pin moves, rebuild YADE.

Each `make` job needs about 3 GB of memory, so pick `-jN` from your RAM, not your cores: `-j4` on 16 GB, `-j2` on 8 GB. Too many jobs end in the compiler being killed ([Pitfalls](#pitfalls)). Run the build in a plain shell, not one that has sourced OpenFOAM: YADE and OpenFOAM must use the same MPI, the system Open MPI. CMake must not print `MPI NOT FOUND, YADE-OpenFOAM coupling disabled`. The build tree in `~/.cache` can be deleted after `make install`; keeping it makes a rebuild faster when the pin moves.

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

The run's output, kept in the case's `log.yade`, shows the solver's `DEM coupling: active` and the handshake on both sides, `pgfDemCoupler: handshake ok, protocol v2` and `PgfCoupling: handshake ok, protocol v2`; [Checking that the coupling is in](#checking-that-the-coupling-is-in) lists the other checks.

---

## Checking that the coupling is in

- **Build variant.** A `--yade` solver links `liblambdaDotModel` (which holds `pgfDemCoupler`). In a normal build it does not appear. The solver is on `PATH` only in pgf's environment, so run the check there:

  ```bash
  pgf shell --yade -- bash -c 'ldd "$(command -v porousGasificationFoam)" | grep liblambdaDotModel'
  ```

  It must resolve to a path; `not found` means the directory holding them is not on `LD_LIBRARY_PATH`. For a prefix build, `.pgf-build.json` in the prefix records `"variant": "yade1"`.
- **YADE side.** `$HOME/.local/opt/yade-pgf/bin/yade --help` ends its description with the compiled features; the list must contain `MPI`. `pgf doctor --yade` checks this too.
- **At run time.** A `WITH_YADE` solver prints `DEM coupling: active` (or `inactive (yadeProperties absent or active=false)`) at startup, from `createDEMFields.H`; a normal build prints no such line. `pgf dem run` prints `pgf dem run: N Yade + M OpenFOAM rank(s)` before its `mpirun`. The solver always runs with `-parallel`, so the case must be decomposed (into one `processor0` for one OpenFOAM rank).
- **Handshake.** Once both sides agree, the solver prints `pgfDemCoupler: handshake ok, protocol v2, lambdaMode …, N DEM rank(s)` and YADE prints `PgfCoupling: handshake ok, protocol v2, lambdaMode …, M OpenFOAM rank(s)`; a tutorial's `Allrun` keeps both in `log.yade`. A mismatch stops the run with a message naming both versions. A DEM script without `PgfCoupling` leaves the solver waiting in the handshake; `runDEMCase.sh`'s timeout ends such a run.
- **End.** OpenFOAM's last step ends YADE: it prints `PgfCoupling: OpenFOAM ran its last step; the DEM run ends at iter N`. A YADE run that ends first stops OpenFOAM.

---

## ParaView and Yade's VTK

YADE is configured with `ENABLE_VTK=ON` for `VTKRecorder` (C++, in `libpost_vtk.so`), which DEM cases such as `MicroTGA-DEM_lambdaDot_common` use for their sphere output. That means two packages with different jobs. The names below are Debian 13's, with VTK 9.3; Ubuntu 26.04 ships VTK 9.5, so there read `9.5` for `9.3`:

| Package | Needed for |
|---|---|
| `libvtk9-dev` (depends on `python3-vtk9`) | configuring and compiling YADE (`VTK_DIR=/usr/lib/x86_64-linux-gnu/cmake/vtk-9.3`, the headers) |
| `libvtk9.3` | running YADE: the `libvtk*-9.3.so.1` that `libyade.so`, `libpost_vtk.so` and others link |

Neither YADE's Python modules nor PGF's DEM scripts import the `vtk` Python module: `yade.export.VTKExporter` and the cases' `MPI_lambda.py` write VTK files as text. `pgf build --yade` does not need VTK either.

On Debian 13, `python3-paraview`, which [`pgf view`](paraview.md) needs, conflicts with `python3-vtk9` (both ship the `vtkmodules` Python package), so `libvtk9-dev` and `python3-paraview` cannot be installed together. Ubuntu 26.04 has no such conflict: install both and skip the steps below. On Debian, the route that works:

1. Day to day, keep `paraview python3-paraview` and the runtime `libvtk9.3`. `libvtk9.3` is usually marked as automatically installed, so keep `apt autoremove` from taking it: `sudo apt-mark manual libvtk9.3`.
2. To build or rebuild YADE (for example when the pin moves), swap: `sudo apt install libvtk9-dev` (removes `python3-paraview`), build YADE, then `sudo apt install python3-paraview` (removes `libvtk9-dev` and `python3-vtk9` again). The installed YADE keeps working; `ldd <yade lib dir>/libpost_vtk.so | grep 'not found'` should print nothing.
3. If you need both at once, use a Kitware ParaView binary (its own Python and VTK, no apt packages) with its `bin/` first on `PATH`, and keep `libvtk9-dev`.

`pgf doctor` reports, under "ParaView", whether the ParaView on your `PATH` has Python.

---

## Pitfalls

- **One MPI.** YADE and the solver run in one `mpirun`, so YADE, `mpi4py` and OpenFOAM must use the same Open MPI. Build YADE against the system Open MPI that `openfoam2606-dev` uses, not a ThirdParty or conda one.
- **One Python.** YADE uses the `apt` packages of the system Python (Boost.Python, numpy, mpi4py), so it is built with `/usr/bin/python3` even when conda, a venv or pyenv comes first on `PATH`; otherwise CMake can stop with `NOT FOUND:libboost-python`. pgf runs on the same Python ([`pgf help environment`](pgf-reference.md#pgf-help-environment)), and `pgf doctor --yade` checks that yade does.
- **Memory for the YADE build.** Each `make` job needs about 3 GB, so pick `-j` from the memory, not the core count, and close other large programs first. If `cc1plus` is still killed (`Killed signal terminated program cc1plus`), rerun `make` with a lower `-j`; it resumes.
- **YADE off the pin.** After a `git pull` that moves `submodules/yade-pgf`, rerun the `git submodule update` line above (without `--init`) and rebuild YADE; `pgf doctor --yade` names the commits when they differ.
- **`No OpenFOAM tutorials?`** Every `Allrun` prints this line when OpenFOAM's own tutorials are not installed, as with `openfoam2606-dev` alone. It is harmless: PGF's tutorials are in the checkout. `sudo apt-get install openfoam2606-tutorials` silences it.
- **Single-interface hosts.** On a host whose only network is `lo`, or with docker or libvirt bridges, Open MPI can hang the coupled run; `pgf` then restricts it to loopback by itself (`PGF_MPI=auto`; [`pgf help config`](pgf-reference.md#pgf-help-config)).

All pages are listed in the [table of contents](README.md).
