# Run on a server

An *Apptainer image* lets you run PGF on a server without installing or building anything there. You build the image once on a machine with PGF, copy one file to the server, and run your cases with it.

## What you need

The machine that builds the image needs:

- PGF [installed](install.md) from a git checkout; `pgf pack` packs one of its commits.
- Apptainer, installed as in the [official guide](https://apptainer.org/docs/admin/main/installation.html), with `apptainer build --fakeroot` allowed. That needs unprivileged user namespaces, which current Debian and Ubuntu enable by default.
- Internet access: the build downloads ESI's OpenFOAM base image and Ubuntu packages.

The server needs only Apptainer: no OpenFOAM and no PGF.

Check Apptainer on both machines:

```bash
apptainer --version
```

## Building an image

On the machine where PGF is installed, commit your changes, then:

```bash
./pgf pack              # with DEM (yade); about 30-60 min
./pgf pack --no-yade    # without DEM; a few minutes
```

The image is built from your last commit, not from the files on disk, so `pgf pack` stops if you have uncommitted changes. It writes one file, `pgf-<commit>-yade1.sif` (or `-yade0.sif` without DEM), in the current directory.

Warnings about subuid and 'nodev' on /tmp in the build log are expected. A DEM image needs more than 16 GB of temporary space; if `/tmp` is smaller, point `APPTAINER_TMPDIR` at a folder on a larger disk before `pgf pack`. Every option, such as packing an older build: [`pgf help pack`](pgf-reference.md#pgf-help-pack).

## Running on a server

Copy the `.sif` file and a case directory (for example one made with `pgf copy`) to the server. In the case directory:

```bash
apptainer run pgf-<commit>-yade1.sif ./Allrun     # run the case
apptainer run pgf-<commit>-yade1.sif status       # what the image contains
apptainer run pgf-<commit>-yade1.sif doctor       # check it works
```

A `pgf` command (`status`, `doctor`, `run`, `help`, …) runs that command. Anything else, such as `./Allrun`, runs as a case with `pgf run`, so the run is recorded in the case's `.pgf-run.json`. The image's home is read-only, so pgf's run log outside the case is not written.

`status` shows what the image was built from and holds: the PGF commit, the yade-pgf and PgfDemBridge pins, the OS, gcc, Open MPI, VTK and uv. Apptainer binds your home and the current directory; a run root (`PGF_RUN_ROOT`) outside them needs its folder bound too (`-B /scratch`), and `doctor` fails its scratch check until it is. A case script that meshes with `classy_blocks` (`uv run --project "$PGF_ROOT/utilities/py_utils" …`) works in the image without a network: the image holds `uv` and that project's locked environment. `pgf contract` uses the same environment.

This works only with the image's own PGF. If you point `PGF_ROOT` at another checkout, `uv` needs an environment there too, and inside the image it may not download one. Run `pgf contract` outside the image then, on a machine where `uv` has network access.

`mpirun` runs inside the image, so Open MPI comes from the image and the server's own MPI does not matter. That holds on one machine; an image does not span several nodes.

## Running on a shared server

On a server that others use, with no scheduler, give each run a fixed set of idle cores and keep it running after you log out.

**Pick the cores.** Look at the load first, then choose idle cores on one NUMA node, one hardware thread per physical core:

```bash
mpstat -P ALL 5 1      # or htop: which CPUs are busy
lscpu -e               # CPU, CORE and NODE of every hardware thread
```

A DEM run needs one core per rank: the yade ranks (`-ndem`) plus `numberOfSubdomains`.

**Start the run, detached.** `taskset` fences the whole run to those CPUs. `PGF_MPIRUN_FLAGS` binds each rank of a `pgf dem run` to one core inside the fence; `--report-bindings` prints the binding once, to check it:

```bash
cd <scratch>/runs/<case>
export PGF_MPIRUN_FLAGS="--bind-to core --report-bindings"
setsid nohup taskset -c <cpu list> apptainer run -B <scratch>,<storage> \
    <images>/pgf-<commit>-yade1.sif ./Allrun > run.log 2>&1 &
```

`-B` binds the server's directories that the run reads or writes into the image. `PGF_MPIRUN_FLAGS` applies to `pgf dem run` only, not to an `Allrun`'s own `mpirun`.

Open MPI 5 does not keep `--bind-to core` inside the fence on its own: it would bind the ranks to the first cores of the whole machine, which may be another user's. So `pgf dem run` adds `--map-by pe-list=<the fence's cores>:ordered`, and every rank checks it was not bound outside the fence, else the run stops. The exact rules: [`pgf help dem`](pgf-reference.md#pgf-help-dem).

**Watch it.**

```bash
tail -f run.log
pgrep -u "$USER" -a 'yade|porousGasif'   # the run's processes
df -h <scratch>                          # space left for time directories
```

A coupled run that stops exchanging is ended by pgf's stall watchdog with exit 124 (`pgf help dem`), not left hanging.

**Stop and resume.** Stop at the next write, for example by creating the trigger file of an `abort` function object; the solver writes and ends, and yade saves the same moment. To go on, set `startFrom latestTime;` and start the coupled run again with the same image, for example with a case script that runs only `pgf dem run`, as `MicroTGA-DEM_resume/Allrun` does. Details: [Stop and resume](dem-exchange.md#stop-and-resume).

**Keep the results.** Run cases on fast local scratch, then move finished ones to bulk storage and copy what you need home:

```bash
mv <scratch>/runs/<case> <storage>/results/                                   # on the server
rsync -a --info=progress2 <server>:<storage>/results/<case>/ ~/pgf-results/<case>/   # at home
```

How the image is made: [The build system → Apptainer images](build.md#apptainer-images).

[← Back to the table of contents](README.md)
