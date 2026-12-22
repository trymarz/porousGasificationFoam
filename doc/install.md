# Installing porousGasificationFoam

This page takes a clean Debian 13, Ubuntu 22.04, 24.04 or 26.04 machine to a running PGF on OpenFOAM v2606, with the optional DEM coupling to YADE. Steps 1 and 2 are all you need without DEM; step 3 points to its own page. To run on a server without building there, use an [Apptainer image](containers.md) instead.

```mermaid
flowchart LR
  A["1. OpenFOAM v2606<br>apt or source"] --> B["2. PGF<br>pgf setup · build · doctor"]
  B --> C["First tutorial<br>pgf copy · pgf run"]
  B -. optional .-> D["3. DEM coupling<br>YADE + pgf build --yade"]
  D --> C
```

## 1. OpenFOAM v2606

PGF builds on ESI's OpenFOAM v2606 (openfoam.com) and nothing else.

**From ESI's apt repository** (recommended; ESI's page: [OpenFOAM installation on Linux](https://www.openfoam.com/download/openfoam-installation-on-linux)). `openfoam2606-dev` brings OpenFOAM with its headers and `wmake`, the compiler and the system Open MPI:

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

**From source**, if ESI has no package for your system: follow ESI's [installation from source](https://www.openfoam.com/download/openfoam-installation-from-source) for v2606 (OpenFOAM-v2606 and ThirdParty-v2606 sources, `./Allwmake -j`). Then, in step 2, tell pgf where it is with `./pgf setup --foam-bashrc <OpenFOAM-v2606>/etc/bashrc`.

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

DEM cases also need YADE, built from PGF's fork [trymarz/yade-pgf](https://github.com/trymarz/yade-pgf), and a solver built with `pgf build --yade`. A first YADE build takes 30–60 minutes with `make -j4`; a rebuild after a pin move, in the kept build tree, takes seconds to minutes. The steps, and a first coupled run, are on their own page: [Install the DEM coupling](install-dem.md). On Debian 13, read [ParaView and YADE's VTK](paraview-vtk.md) first: YADE's build packages clash with ParaView's.

[← Back to the table of contents](README.md)
