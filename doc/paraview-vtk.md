# ParaView and YADE's VTK

This page shows how to have both ParaView, for viewing results, and the VTK packages that building YADE needs ([Installing the DEM coupling](install-dem.md)).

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

[← Back to Installing the DEM coupling](install-dem.md) · [table of contents](README.md)
