# Apptainer images

`pgf pack` builds an Apptainer image of one PGF commit. Copy the image to a server and run cases there without building PGF on it.

```bash
./pgf pack                    # image of the checkout's HEAD, DEM variant
./pgf pack <build> --no-yade  # image of a build's commit, without yade
./pgf pack --dry-run          # write the build context and the definition; build nothing
```

Every option: [`pgf help pack`](pgf-reference.md#pgf-help-pack).

## What goes into the image

The image is `pgf-<commit12>-yade<0|1>.sif`. It starts from the base image of `container/pgf-toolchain.def` (ESI's `opencfd/openfoam-run:2606`: Ubuntu 26.04 with its own gcc and Open MPI) and installs the same `openfoam2606-dev` package. Inside the image it compiles:
- the yade-pgf commit pinned by the packed commit's `submodules/yade-pgf` (DEM variant only), without a GUI, with the pin in its version;
- PGF itself, with `pgf build`.

The image is built from a commit, not from your working tree, and nothing from the host build is copied. The commit is either HEAD, which must then be committed and clean, or the commit a named build was compiled from (a build from a dirty tree cannot be packed). The yade-pgf source for the pin is taken from `YADE_TRUNK` or, if that does not have the pin, from the submodule checkout.

`/opt/pgf/manifest.json` in the image records the PGF commit, its build key, the yade-pgf pin and coupling API hash (keys `foam_yade_pin`, `foam_yade_api_hash`), the base image, gcc and the OS. The image is named by commit, not by build key, because the key depends on the compiler and the image's gcc differs from the host's.

Building needs `apptainer build --fakeroot --ignore-subuid` (unprivileged user namespaces). The DEM variant also compiles yade, which takes a long time.

## Running on a server

```bash
apptainer run pgf-<commit12>-yade1.sif ./Allrun     # run the case in the current directory
apptainer run pgf-<commit12>-yade1.sif status       # pgf status inside the image
```

With no argument the image runs `pgf status`. A `pgf` command (`status`, `doctor`, `run`, `help`, …) goes to `pgf`. Anything else, such as `./Allrun`, runs as `pgf run "$PWD" …`: in pgf's clean environment, and recorded.

Inside the image `pgf` reads the yade-pgf pin from the manifest, so the yade check from [Checking that the coupling is in](install.md#checking-that-the-coupling-is-in) works there too.

## Related pages

- [The pgf tool](pgf.md): settings, builds and runs.
- [Installing](install.md): a machine that builds PGF itself.
- [All documentation](README.md)
