# ParaView and YADE's VTK

This page shows how to have both ParaView, for viewing results, and the VTK packages that building YADE needs ([Install the DEM coupling](install-dem.md)).

YADE needs VTK: DEM cases such as `MicroTGA-DEM_lambdaDot_common` write their sphere output with `VTKRecorder` (C++, in `libpost_vtk.so`). [`pgf view`](paraview.md) needs ParaView with Python.

On **Debian 13**, apt cannot give both. Building YADE needs `libvtk9-dev`, which depends on `python3-vtk9`; `python3-vtk9` and `python3-paraview` both ship the Python package `vtkmodules`, so apt installs only one of them. `apt-mark` does not help.

So take VTK from apt and ParaView from Kitware:

```bash
sudo apt install libvtk9-dev        # removes python3-paraview, if installed
```

then install Kitware's ParaView ([download page](https://www.paraview.org/download/)) and set `PGF_PARAVIEW` as [View results in ParaView](paraview.md#requirements) shows. Debian's `paraview` package may stay installed; `pgf view` does not use it once `PGF_PARAVIEW` is set. Never install `python3-paraview` again: it removes `libvtk9-dev`.

The same works without sudo, for example on a server: unpack Kitware's ParaView in your home directory.

On **Ubuntu 26.04**, the apt packages do not clash; either route works.

<details>
<summary>What each VTK package is for</summary>

- `libvtk9-dev` gives the headers and `VTK_DIR=/usr/lib/x86_64-linux-gnu/cmake/vtk-9.3`, for configuring and compiling YADE.
- `libvtk9.3` gives the `libvtk*-9.3.so.1` that `libyade.so`, `libpost_vtk.so` and others link at run time.

On Ubuntu 26.04, read `9.5` for `9.3`. Neither YADE's Python modules nor PGF's DEM scripts import the `vtk` Python module: `yade.export.VTKExporter` and the cases' `MPI_lambda.py` write VTK files as text. `pgf build --yade` does not need VTK either.

</details>

[← Back to Install the DEM coupling](install-dem.md) · [table of contents](README.md)
