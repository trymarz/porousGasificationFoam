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
- yade-pgf (DEM variant only), without a GUI. Each PGF commit records the one yade-pgf commit it works with, its *pin*, as the submodule `submodules/yade-pgf`; the image compiles that pin and puts it in yade's version;
- PGF itself, with `pgf build`.

The image is built from one git commit, never from the files on your disk, and nothing from your own builds is copied into it. Which commit:
- `./pgf pack`: the commit your checkout is on (HEAD). Commit your changes first; `pgf pack` refuses to run if there are uncommitted ones, since they would not be in the image.
- `./pgf pack <build>`: the commit that one of your existing builds was compiled from. `<build>` is anything `pgf builds` shows for it: its key (or the start of the key), the commit, or the worktree. Your current files do not matter here. A build compiled from uncommitted changes has no commit and cannot be packed.

`pgf pack` copies the pinned yade-pgf source from your `YADE_TRUNK` clone or, if that does not have the pin, from your `submodules/yade-pgf` checkout.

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
