# Apptainer images

An Apptainer image lets you run PGF on a server without installing or building anything there. You build the image once on a machine with PGF, copy one file to the server, and run your cases with it.

## Building an image

On the machine where PGF is installed, commit your changes, then:

```bash
./pgf pack              # with DEM (yade); about 30-60 min
./pgf pack --no-yade    # without DEM; a few minutes
```

The image is built from your last commit, not from the files on disk, so `pgf pack` stops if you have uncommitted changes. It writes one file, `pgf-<commit>-yade1.sif` (or `-yade0.sif` without DEM), in the current directory.

You need Apptainer with `--fakeroot` support (unprivileged user namespaces). Every option, such as packing an older build: [`pgf help pack`](pgf-reference.md#pgf-help-pack).

## Running on a server

Copy the `.sif` file to the server. The server needs Apptainer, but no OpenFOAM and no PGF. In a case directory:

```bash
apptainer run pgf-<commit>-yade1.sif ./Allrun     # run the case
apptainer run pgf-<commit>-yade1.sif status       # what the image contains
apptainer run pgf-<commit>-yade1.sif doctor       # check it works
```

A `pgf` command (`status`, `doctor`, `run`, `help`, …) runs that command. Anything else, such as `./Allrun`, runs as a case with `pgf run`, so the run is recorded like any other.

How the image is made: [The build system → Apptainer images](build.md#apptainer-images).

## Related pages

- [Installing](install.md): a machine that builds PGF itself.
- [The pgf tool](pgf.md): settings, builds and runs.
- [All documentation](README.md)
