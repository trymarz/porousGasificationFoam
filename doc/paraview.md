# View results in ParaView

`pgf view` opens a case in ParaView with its views already set up. It can also save the same views as PNG images, without a screen. The case says which views it wants in `system/paraviewViews.py`.

## Requirements

`pgf view` needs a ParaView with Python, and `xvfb` for PNGs without a screen.

- **ParaView with Python.** Install it with `sudo apt install paraview python3-paraview` on Debian or Ubuntu. `pgf doctor` checks this under "ParaView".
- **`xvfb`, for PNGs without a screen (`--png`).** Install it with `apt install xvfb`.

The boxes below hold the details: versions, a package conflict on Debian 13, using another ParaView, and how PNGs render without a screen.

<details>
<summary>Which ParaView versions work, and the error without Python</summary>

Debian 13 gives ParaView 5.13, which this page was written against; Ubuntu 26.04 gives 6.0, which works too. `pgf view` uses `paraview.simple` only.

`paraview` alone has no Python: without `python3-paraview` there is no `pvpython`, and `pgfView` fails with `ModuleNotFoundError: paraview`.

</details>

<details>
<summary>YADE's VTK on Debian 13: a package conflict</summary>

**YADE's VTK on Debian.** On Debian 13, `python3-paraview` conflicts with `python3-vtk9`, which `libvtk9-dev` depends on. So installing it removes the VTK headers that building YADE needs; running YADE does not need them. Ubuntu 26.04 has no such conflict. How to have both: [ParaView and YADE's VTK](paraview-vtk.md).

</details>

<details>
<summary>Which ParaView runs, and how to use another one</summary>

**Which ParaView.** `pgfView` runs the `paraview`, `pvbatch` and `xvfb-run` it finds on your `PATH` (not pgf's clean environment). To use another ParaView, such as a Kitware binary, put its `bin/` first on `PATH`.

</details>

<details>
<summary>How PNGs render without a screen, and when to pass <code>--xvfb</code></summary>

Debian's ParaView renders through X only (no EGL or OSMesa), so without a display `pgfView` runs `pvbatch` under `xvfb-run`. Pass `--xvfb` to force that when `DISPLAY` is set but unusable (for example in a sandbox or over SSH).

</details>

## Use it

```bash
pgf copy solidAdvection && pgf run ~/OpenFOAM/$USER-v2606/run/main/solidAdvection   # a copy with results
case=~/OpenFOAM/$USER-v2606/run/main/solidAdvection
pgf view $case                                      # GUI, one layout tab per view
pgf view $case --png $case/png                      # headless: $case/png/<view>.png
pgf view $case --png $case/png --time 0.5 --size 1600x1200
pgf view $case --palette BlackBackground            # any ParaView palette
pgf view $case --views overview                     # only the views named, here one tab
```

Every option: [`pgf help view`](pgf-reference.md#pgf-help-view).

**Which case.** `<case>` is a finished copy of a tutorial (`pgf copy`, then `pgf run`; the path above is for a checkout on `main`, `pgf copy` prints it for yours) or a `--keep-runs` copy from the regression runner. `pgf view` also works inside `pgf shell`.

**Where the PNGs go.** Give `--png` a path such as `$case/png`: a relative `out/` lands wherever you run the command, the checkout included. Each view becomes one PNG named after it. `overview` becomes one PNG of its whole tab, `--size` large.

**Which time.** Both the GUI and `--png` show the last written time unless `--time T` is given. When T is not a written time, the time at or before it is shown (the first one if T is earlier) with a `WARN` naming the nearest written times; the closing `OK` line names the time shown.

**Colours.** The GUI keeps your own ParaView palette (Edit → Settings → Color Palette); `--png` renders on `WhiteBackground` unless `--palette` names another. `--palette` lasts for that run only (in the GUI it sets the views' backgrounds); your saved ParaView palette is never changed.

**Which views.** The case's `system/paraviewViews.py` lists them ([Add views to a case](#add-views-to-a-case)). `--views overview,demSpheres` shows only the views named, in that order, with the options the file gives them; a view the file does not list runs with its defaults.

**Decomposed cases.** `pgf view` reads a case as decomposed when `processor0` has more time directories than the case root, so a large case needs no reconstruction. It creates a `<case>.foam` file in the case on first use.

<details>
<summary>Open the case in plain ParaView instead</summary>

In plain ParaView, open `<case>.foam` with the built-in OpenFOAM reader (`paraFoam -builtin` uses it) and set its Case Type to Decomposed Case.

</details>

## A DEM-coupled case at a glance

The `overview` view shows a DEM-coupled case in one tab: the gas temperature `T` on the left half of the mesh and the solid temperature `Ts` on the right, `porosityF`, and the DEM spheres. The panes share one camera and the time bar.

```bash
pgf view $case --views overview                        # GUI
pgf view $case --views overview --png $case/png         # one PNG of the whole tab
pgf view user@server:/path/to/CASE --views overview     # a case on a server, copied first
```

- **Play the run.** The time controls at the top of ParaView move every pane together.
- **Colour the spheres by something else.** Click the sphere pane and pick an array (`radius`, `lambda`, `velocity`) in the colour drop-down of the toolbar. To make another choice the default, or to show other fields, give `overview` options in the case's `system/paraviewViews.py`, e.g. `("overview", {"fields": ["T|Ts", "O2"], "colorBy": ["radius"]})` ([the views](#the-views)).
- **Keep watching a server run.** Run the same `user@server:` command again: only new files are copied ([A case on a remote server](#a-case-on-a-remote-server)).

## Compare two cases

```bash
pgf copy canonical/pyrolysis && pgf run ~/OpenFOAM/$USER-v2606/run/main/canonical/pyrolysis
pgf copy canonical/pyrolysisE && pgf run ~/OpenFOAM/$USER-v2606/run/main/canonical/pyrolysisE
a=~/OpenFOAM/$USER-v2606/run/main/canonical/pyrolysis
pgf view $a --compare $a/reference --png $a/cmp             # run against its reference/
pgf view $a --compare ~/OpenFOAM/$USER-v2606/run/main/canonical/pyrolysisE   # GUI, panes side by side
```

`--compare <other>` shows the first case's views for both cases. `<other>` is a second case or run copy, or a `postProcessing`-only directory such as `<case>/reference`.

- `overTime`: each chart overlays both cases, the first solid and `<other>` dashed in the same colour, labelled `<function> (<case name>)`.
- Mesh and DEM views, when `<other>` has a mesh: panes `A | B` with linked cameras and one shared colour range. `meshFields` adds a third pane `A - B` when both meshes have the same number of cells: the cell-by-cell difference on a colour map symmetric about 0 (the magnitude of the difference for vectors).
- Against a `reference/` there are no fields, so only the charts are shown.
- `overview` is left out, with a `WARN`.

The time is the last one both cases have, unless `--time` is given (as above, a T neither case wrote warns). With `--png` each view is one PNG with its panes side by side, each `--size` large; the GUI opens one layout tab per view.

## A case on a remote server

`pgf view` opens a case on a server when you give it as `user@host:/path`. It first copies the case to your machine with `rsync`, leaving out the solver logs, then opens the copy. A decomposed case needs no `reconstructPar` first.

```bash
pgf view user@server:/home/user/OpenFOAM/user-v2606/run/main/CASE --views overview
pgf view user@server:/home/user/OpenFOAM/user-v2606/run/main/CASE --into ~/remote/CASE
```

- The copy goes to `~/OpenFOAM/remote/<host>/<case>` unless `--into DIR` names another folder. Keep it outside the checkout, as for any case.
- Run the same command again to update the copy; `rsync` only transfers what changed. In an open ParaView, press **Reload Files** to see the new times.
- Write the server path in full. A relative path starts in the home directory of the user SSH logs in as.
- The copy mirrors the server: what was removed there is removed from the copy (`rsync --delete`). Your local `.foam` file and `png/` stay.

## The views

PGF has seven kinds of view:

| View | What it shows | Options |
|---|---|---|
| **`meshFields`** | One view per field: `Y<specie>` for each entry of `solidComponents` in `constant/solidThermophysicalProperties`, then `porosityF`, `rhos`, `Ts`, `T`, `lambda`, `lambdaDot`. Fields the case does not write are skipped | `fields`, `slice`, `ranges`, `camera` |
| **`solidRegime`** | `solidRegime` with fixed categories: empty, trace, dispersed, connected (`SolidState::Regime`) | `slice`, `camera` |
| **`porosityThreshold`** | The cells with `porosityF` below `below` (default 0.999), i.e. where solid is left | `below`, `ranges`, `camera` |
| **`demSpheres`** | The YADE spheres (`spheres/vtk-spheres_<iter>.pvtu`, else `spheres/spheres.pvd`) as glyphs scaled by `radii` (or `radius`), one view per colour field. Fields the spheres do not carry are skipped | `colorBy` (default `["radii", "lambda"]`), `ranges`, `camera` |
| **`demSprings`** | The springs (`springs/springs.pvd`) coloured by `springType`, over translucent spheres | `ranges`, `camera` |
| **`overview`** | One tab for a DEM-coupled case: mesh-field panes and the spheres side by side, sharing one camera, with the mesh's longest axis up. Each entry of `fields` is one pane; `"A|B"` shows A on the left half of the mesh and B on the right, which suits a symmetric reactor. The default is `["T|Ts", "porosityF"]`. A 3D mesh is cut by a mid-plane along the long axis unless `slice` says otherwise. `T` and `Ts` share one colour range, so gas and solid compare; `Ts` below it (0 where there is no solid) is grey. The spheres are glyphs scaled by their radius, coloured by the first `colorBy` array they carry (default `lambda`, `velocity`, then the radius) | `fields`, `colorBy`, `slice`, `ranges` |
| **`overTime`** | `postProcessing/<function>/*/*.dat` against time, parsed with the regression runner's own `compareScalars.parse_dat` | `groups`, `skip` (default `["residuals"]`) |

Views take these options:

- **`slice`:** `{"normal": [0, 1, 0], "origin": [x, y, z]}`; the origin defaults to the mesh centre. Without `slice` the whole mesh surface is shown (right for 2D cases).
- **`ranges`:** `{"porosityF": [0, 1]}` fixes a colour range; otherwise it fits the data.
- **`camera`:** `"+x"`, `"-y"`, … the side to look from (`"+z"` puts the camera on +z). The default looks along the slice normal (`+x`, `-y` or `+z`, so the remaining axes point right and up); without a slice it looks along the mesh's thinnest axis, so a 2D case is seen face on.
- **`groups`:** `{"chart title": ["functionA", "functionB"]}` puts several function objects in one chart; without it each function gets its own chart. With `groups`, functions not listed are not shown, and a group none of whose functions the case writes is left out, so a family can share one list.

<details>
<summary>How sphere frames share the time bar with the mesh</summary>

YADE names sphere frames by iteration. `pgfView` writes `spheres/vtk-spheres_.series` that times frame `<iter>` at `iter * deltaT` (from `system/controlDict`), so spheres and mesh share the time bar.

</details>

## Add views to a case

Create `system/paraviewViews.py` with a `views` list; each entry is a view name or `(name, options)`:

```python
views = [
    ("meshFields", {"slice": {"normal": [0, 1, 0]}}),
    "solidRegime",
    ("overTime", {"groups": {"Ts": ["TsMin", "TsAverage", "TsMax"]}}),
]
```

A case without the file gets `meshFields`, `solidRegime` and `overTime`. Do not list species or field names that come from the case: `meshFields` reads `solidComponents`, so renaming or removing a specie needs no edit to the view file.

A family of cases shares one `paraviewViews.py`, linked into each case's `system/` like its other shared files ([tutorials → case families](tutorials.md#case-families)).

The tool is `applications/utilities/paraview/pgfView`, and the library `pgfViews.py` next to it builds the views.

<details>
<summary>For developers: add a new kind of view</summary>

1. Write a function `(case, opts) -> [(title, view), ...]` in `pgfViews.py`.
2. Add it to `VIEWS`.
3. Pass `opts` on to `_color`, so the second case grows the first one's colour range.

`--compare` calls the function once per case, so the new view works there too.

</details>

[← Back to the table of contents](README.md)
