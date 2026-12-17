"""
pgfViews -- scripted ParaView views for porousGasificationFoam cases.

Run under pvpython / pvbatch / the ParaView GUI (see pgfView next to this
file). Every builder takes a Case and its options from the case's
system/paraviewViews.py and returns a list of (title, view) pairs.

The case decides *what* to show (system/paraviewViews.py); this module
decides *how*. Field names come from the case (solidComponents, the arrays
the reader finds), so a renamed or removed specie needs no edit here.
"""

import glob
import json
import os
import re
import runpy
import sys
from pathlib import Path

import paraview.simple as pv

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "..", "test", "regression", "tools"))
from compareScalars import collect_dat_files, parse_dat  # noqa: E402

# Default mesh fields after the solid species, shown when present.
MESH_FIELDS = ["porosityF", "rhos", "Ts", "T", "lambda", "lambdaDot"]

# SolidState::Regime (solidState.H), in order of rising solid fraction.
SOLID_REGIMES = ["empty", "trace", "dispersed", "connected"]

# Chart line colours (Okabe-Ito), cycled per series.
SERIES_COLORS = [(0.0, 0.45, 0.7), (0.84, 0.37, 0.0), (0.0, 0.62, 0.45),
                 (0.8, 0.47, 0.65), (0.9, 0.62, 0.0), (0.34, 0.71, 0.91)]

VIEW_FILE = os.path.join("system", "paraviewViews.py")
DEFAULT_VIEWS = [("meshFields", {}), ("solidRegime", {}), ("overTime", {})]


# --------------------------------------------------------------------------
# Case
# --------------------------------------------------------------------------

def _readDictList(path, key):
    """Return the word list `key ( a b c );` from an OpenFOAM dict, or []."""
    try:
        with open(path) as f:
            text = f.read()
    except OSError:
        return []
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//[^\n]*", "", text)
    m = re.search(r"\b" + key + r"\s*\(([^)]*)\)", text)
    return m.group(1).split() if m else []


def _readDictScalar(path, key):
    try:
        with open(path) as f:
            m = re.search(r"^\s*" + key + r"\s+([^;\s]+)\s*;", f.read(), re.M)
    except OSError:
        return None
    return float(m.group(1)) if m else None


def _timeDirs(path):
    out = []
    for d in os.listdir(path):
        try:
            out.append(float(d))
        except ValueError:
            pass
    return out


class Case:
    """A case directory (source tutorial or a run copy) and its readers."""

    def __init__(self, path, label=None, needSystem=True):
        self.path = os.path.abspath(path)
        if needSystem and not os.path.isdir(os.path.join(self.path, "system")):
            raise SystemExit("pgfView: not an OpenFOAM case: " + self.path)
        self.name = os.path.basename(self.path)
        self.label = label or self.name
        self._mesh = None

    def hasMesh(self):
        """False for a postProcessing-only directory such as <case>/reference."""
        return any(os.path.isdir(self.file(*d)) for d in
                   (("constant", "polyMesh"), ("processor0", "constant", "polyMesh")))

    def file(self, *parts):
        return os.path.join(self.path, *parts)

    def solidComponents(self):
        return _readDictList(
            self.file("constant", "solidThermophysicalProperties"),
            "solidComponents",
        )

    def decomposed(self):
        """True when processor0 holds more time directories than the root."""
        proc = self.file("processor0")
        if not os.path.isdir(proc):
            return False
        return len(_timeDirs(proc)) > len(_timeDirs(self.path))

    def mesh(self):
        """OpenFOAM reader on <case>/<name>.foam (touched on demand)."""
        if self._mesh is None:
            foam = self.file(self.name + ".foam")
            if not os.path.exists(foam):
                open(foam, "w").close()
            r = pv.OpenFOAMReader(registrationName=self.label, FileName=foam)
            r.CaseType = "Decomposed Case" if self.decomposed() else "Reconstructed Case"
            r.MeshRegions = ["internalMesh"]
            r.UpdatePipelineInformation()
            r.CellArrays = list(r.CellArrays.Available)
            r.UpdatePipeline((r.TimestepValues or [0.0])[-1])  # bounds for slices
            self._mesh = r
        return self._mesh

    def cellArrays(self):
        return list(self.mesh().CellArrays.Available)

    def times(self):
        return list(self.mesh().TimestepValues or [0.0])

    def deltaT(self):
        return _readDictScalar(self.file("system", "controlDict"), "deltaT")

    def demSeries(self, subdir, pattern):
        """A .series file for YADE frames <stem>_<iter>, timed iter*deltaT.

        Gives the DEM frames the mesh's time axis; returns None if absent.
        """
        files = glob.glob(self.file(subdir, pattern))
        if not files:
            return None
        dt = self.deltaT() or 1.0
        frames = []
        for f in files:
            m = re.search(r"_(\d+)\.\w+$", f)
            if m:
                frames.append((int(m.group(1)) * dt, os.path.basename(f)))
        frames.sort()
        series = self.file(subdir, pattern.replace("*", "") + ".series")
        with open(series, "w") as out:
            json.dump({"file-series-version": "1.0",
                       "files": [{"name": n, "time": t} for t, n in frames]},
                      out, indent=1)
        return series

    def viewSpec(self, only=None):
        """The (name, options) list from system/paraviewViews.py; with `only`
        (names, from --views), those views, with the file's options if it lists them."""
        path = self.file(VIEW_FILE)
        spec = DEFAULT_VIEWS
        if os.path.exists(path):
            spec = runpy.run_path(path).get("views")
            if spec is None:
                raise SystemExit("pgfView: %s defines no `views` list" % path)
            spec = [(v, {}) if isinstance(v, str) else (v[0], dict(v[1])) for v in spec]
        if only:
            opts = dict(spec)
            spec = [(n, opts.get(n, {})) for n in only]
        return spec


# --------------------------------------------------------------------------
# Building blocks
# --------------------------------------------------------------------------

def _renderView(title):
    name, n = title, 2
    while pv.FindView(name):  # the second case of a comparison
        name, n = "%s (%d)" % (title, n), n + 1
    v = pv.CreateRenderView(registrationName=name)
    v.OrientationAxesVisibility = 1
    v.CameraParallelProjection = 1
    return v


def _color(rep, view, assoc, field, opts):
    pv.ColorBy(rep, (assoc, field))
    lut = pv.GetColorTransferFunction(field)
    rng = opts.get("ranges", {}).get(field)
    if rng:
        lut.RescaleTransferFunction(*rng)
        lut.AutomaticRescaleRangeMode = "Never"
    else:
        # In a comparison the second case grows the first one's range.
        rep.RescaleTransferFunctionToDataRange(bool(opts.get("_extend")), True)
    rep.SetScalarBarVisibility(view, True)
    bar = pv.GetScalarBar(lut, view)
    bar.Title, bar.ComponentTitle = field, ""
    bar.WindowLocation = "Any Location"
    bar.Position, bar.ScalarBarLength = [0.89, 0.1], 0.8
    bar.TitleFontSize = bar.LabelFontSize = 14
    bar.RangeLabelFormat = "%-#.6g"
    return lut


def _sliced(case, opts, name, src=None):
    """`src` (default: the mesh), or a slice of it named `name` when opts['slice'] is set."""
    src = src or case.mesh()
    sl = opts.get("slice")
    if not sl:
        return src
    s = pv.Slice(registrationName=name, Input=src)
    s.SliceType = "Plane"
    b = case.mesh().GetDataInformation().GetBounds()
    n = sl.get("normal", [0, 0, 1])
    # Nudge the default centre off a cell-face plane, where slices break up.
    s.SliceType.Origin = sl.get("origin", [
        (b[2 * k] + b[2 * k + 1]) / 2 + 1e-3 * n[k] * (b[2 * k + 1] - b[2 * k]) for k in range(3)
    ])
    s.SliceType.Normal = n
    return s


def _camera(view, opts, fallback="+z"):
    """Look from the `camera` side ("+z": camera on +z, looking down -z)."""
    axis = opts.get("camera", fallback)
    toward = "Negative" if axis[0] == "+" else "Positive"
    getattr(view, "ResetActiveCameraTo" + toward + axis[-1].upper())()
    view.ResetCamera(False)


def _unlit(rep):
    """Exact colour-map colours on flat surfaces (no shading)."""
    rep.Ambient, rep.Diffuse = 1.0, 0.0


def _outline(case, view):
    rep = pv.Show(case.mesh(), view)
    rep.SetRepresentationType("Outline")
    rep.AmbientColor = rep.DiffuseColor = [0.2, 0.2, 0.2]
    rep.ColorArrayName = ["POINTS", ""]


# --------------------------------------------------------------------------
# Views
# --------------------------------------------------------------------------

def meshFields(case, opts):
    """One view per field: Y<specie> from solidComponents, then MESH_FIELDS."""
    have = set(case.cellArrays())
    fields = opts.get("fields") or (
        ["Y" + s for s in case.solidComponents()] + MESH_FIELDS
    )
    src = _sliced(case, opts, case.label + " slice")
    out = []
    for f in fields:
        if f not in have:
            continue
        v = _renderView(f)
        rep = pv.Show(src, v)
        _color(rep, v, "CELLS", f, opts)
        _unlit(rep)
        if opts.get("slice"):
            _outline(case, v)
        _camera(v, opts, _viewAxis(case, opts))
        out.append((f, v))
    return out


def _viewAxis(case, opts):
    """Look along the slice normal, else the mesh's thinnest axis (2D cases).

    The side is the one that keeps the remaining axes right-handed.
    """
    sl = opts.get("slice")
    if sl:
        n = sl.get("normal", [0, 0, 1])
        k = max(range(3), key=lambda i: abs(n[i]))
    else:
        b = case.mesh().GetDataInformation().GetBounds()
        k = min((2, 1, 0), key=lambda i: b[2 * i + 1] - b[2 * i])
    return ("+x", "-y", "+z")[k]


def solidRegime(case, opts):
    """solidRegime with fixed categories (SolidState::Regime)."""
    if "solidRegime" not in case.cellArrays():
        return []
    v = _renderView("solidRegime")
    rep = pv.Show(_sliced(case, opts, case.label + " solidRegime slice"), v)
    _unlit(rep)
    lut = _color(rep, v, "CELLS", "solidRegime", {})
    lut.InterpretValuesAsCategories = 1
    lut.Annotations = sum(([str(i), n] for i, n in enumerate(SOLID_REGIMES)), [])
    lut.IndexedColors = [0.85, 0.85, 0.85, 0.99, 0.75, 0.30, 0.35, 0.65, 0.85, 0.40, 0.20, 0.10]
    if opts.get("slice"):
        _outline(case, v)
    _camera(v, opts, _viewAxis(case, opts))
    return [("solidRegime", v)]


def porosityThreshold(case, opts):
    """Cells with porosityF below opts['below'] (default 0.999): the solid."""
    t = pv.Threshold(registrationName=case.label + " porosityThreshold", Input=case.mesh())
    t.Scalars = ["CELLS", "porosityF"]
    t.LowerThreshold, t.UpperThreshold = 0.0, opts.get("below", 0.999)
    v = _renderView("porosityThreshold")
    rep = pv.Show(t, v)
    _color(rep, v, "CELLS", "porosityF", opts)
    _outline(case, v)
    _camera(v, opts, _viewAxis(case, {}))
    return [("porosityThreshold", v)]


def _spheres(case):
    """YADE VTKRecorder frames, else a spheres/spheres.pvd written by the case."""
    series = case.demSeries("spheres", "vtk-spheres_*.pvtu")
    if series is None and os.path.exists(case.file("spheres", "spheres.pvd")):
        series = case.file("spheres", "spheres.pvd")
    if not series:
        return None
    src = pv.OpenDataFile(series, registrationName=case.label + " spheres")
    src.UpdatePipeline()
    return src


def _radiusArray(src):
    have = src.PointData.keys()
    return next((a for a in ("radii", "radius") if a in have), None)


def _sphereGlyphs(src, name):
    g = pv.Glyph(registrationName=name, Input=src, GlyphType="Sphere")
    g.ScaleArray = ["POINTS", _radiusArray(src)]
    g.ScaleFactor = 2.0  # unit glyph has radius 0.5
    g.GlyphMode = "All Points"
    g.GlyphType.ThetaResolution = g.GlyphType.PhiResolution = 16
    return g


def demSpheres(case, opts):
    """YADE spheres as glyphs scaled by radii, coloured by opts['colorBy']."""
    src = _spheres(case)
    if src is None:
        return []
    g = _sphereGlyphs(src, case.label + " sphere glyphs")
    have = src.PointData.keys()
    out = []
    for f in opts.get("colorBy", [_radiusArray(src), "lambda"]):
        if f not in have:
            continue
        v = _renderView("spheres " + f)
        rep = pv.Show(g, v)
        _color(rep, v, "POINTS", f, opts)
        _outline(case, v)
        _camera(v, opts, "-y")
        out.append(("spheres_" + f, v))
    return out


def demSprings(case, opts):
    """Springs (springs/springs.pvd) by springType over translucent spheres."""
    pvd = case.file("springs", "springs.pvd")
    if not os.path.exists(pvd):
        return []
    v = _renderView("springs")
    springs = pv.PVDReader(registrationName=case.label + " springs", FileName=pvd)
    rep = pv.Show(springs, v)
    rep.LineWidth = 2.0
    lo, hi = springs.CellData["springType"].GetRange() if "springType" in springs.CellData.keys() else (0, 0)
    if hi - lo >= 1:  # springType holds small integers; skip a degenerate range
        _color(rep, v, "CELLS", "springType", opts)
    else:
        rep.ColorArrayName = ["CELLS", ""]
        rep.AmbientColor = rep.DiffuseColor = [0.0, 0.45, 0.7]
    src = _spheres(case)
    if src is not None:
        s = pv.Show(_sphereGlyphs(src, case.label + " springs spheres"), v)
        s.ColorArrayName = ["POINTS", ""]
        s.Opacity = 0.25
    _outline(case, v)
    _camera(v, opts, "-y")
    return [("springs", v)]


def _table(path):
    """postProcessing .dat -> vtkTable, parsed by compareScalars.parse_dat."""
    from vtkmodules.vtkCommonCore import vtkDoubleArray
    from vtkmodules.vtkCommonDataModel import vtkTable
    cols, rows = parse_dat(path)
    width = len(rows[0]) if rows else 0
    names = cols if len(cols) == width else ["col%d" % i for i in range(width)]
    t = vtkTable()
    for i, n in enumerate(names):
        a = vtkDoubleArray()
        a.SetName(n)
        for r in rows:
            a.InsertNextValue(r[i])
        t.AddColumn(a)
    return t, names


def _datFiles(case):
    """{function: [.dat path, ...]} under the case's postProcessing/."""
    root = case.file("postProcessing")
    byFn = {}
    if os.path.isdir(root):
        for p in sorted(collect_dat_files(Path(root))):
            fn = os.path.relpath(str(p), root).split(os.sep)[0]
            byFn.setdefault(fn, []).append(p)
    return byFn


def overTime(case, opts):
    """postProcessing/<function>/*.dat plotted against time.

    opts['groups'] = {title: [function, ...]} puts several in one chart;
    otherwise one chart per function. opts['skip'] lists functions to omit.
    """
    return overTimeCharts([case], opts)


def overTimeCharts(cases, opts):
    """overTime for one case, or overlaid for several: the first solid, the
    next dashed, a series keeping its colour across cases."""
    files = [_datFiles(c) for c in cases]
    skip = set(opts.get("skip", ["residuals"]))
    groups = opts.get("groups") or {
        fn: [fn] for fn in sorted(set().union(*files)) if fn not in skip}
    out = []
    for title, fns in groups.items():
        if not any(fn in byFn for byFn in files for fn in fns):
            continue
        v = pv.CreateView("XYChartView", registrationName="overTime " + title)
        v.ChartTitle = title
        v.BottomAxisTitle = "Time [s]"
        v.LeftAxisLabelNotation, v.LeftAxisLabelPrecision = "Mixed", 6
        palette, colors = iter(SERIES_COLORS * 4), {}
        for k, (case, byFn) in enumerate(zip(cases, files)):
            suffix = " (%s)" % case.label if len(cases) > 1 else ""
            for fn in fns:
                for p in byFn.get(fn, []):
                    table, names = _table(p)
                    src = pv.PVTrivialProducer(registrationName=fn + suffix)
                    src.GetClientSideObject().SetOutput(table)
                    rep = pv.Show(src, v, "XYChartRepresentation")
                    rep.AttributeType = "Row Data"
                    rep.UseIndexForXAxis = 0
                    rep.XArrayName = names[0]
                    ys = names[1:]
                    rep.SeriesVisibility = ys
                    rep.SeriesLabel = sum(([n, (fn if len(names) == 2 else n) + suffix] for n in ys), [])
                    rgb = [colors.setdefault((fn, n), next(palette)) for n in ys]
                    rep.SeriesColor = sum(([n] + [str(c) for c in col] for n, col in zip(ys, rgb)), [])
                    rep.SeriesLineThickness = sum(([n, "2"] for n in ys), [])
                    rep.SeriesLineStyle = sum(([n, "1" if k == 0 else "2"] for n in ys), [])
        out.append(("overTime_" + title, v))
    return out


def _upAxis(case):
    """The mesh's longest axis, drawn upwards in `overview`."""
    b = case.mesh().GetDataInformation().GetBounds()
    return max(range(3), key=lambda i: b[2 * i + 1] - b[2 * i])


def _overviewSlice(case, opts):
    """opts['slice'], else none for a 2D mesh and a mid-plane along the up axis for 3D."""
    if "slice" in opts or _is2D(case):
        return opts.get("slice")
    n = [0, 0, 0]
    n[0 if _upAxis(case) != 0 else 1] = 1
    return {"normal": n}


def _is2D(case):
    """One mesh axis far thinner than the others (a one-cell-thick case)."""
    b = case.mesh().GetDataInformation().GetBounds()
    ext = sorted(b[2 * i + 1] - b[2 * i] for i in range(3))
    return ext[0] < 0.05 * ext[1]


def _screenRight(look, up):
    """+1 or -1: the sign of the `across` axis pointing right on screen (-e_look x e_up)."""
    return -1 if (up - look) % 3 == 1 else 1


def _lookUp(view, bounds, look, up):
    """Look along axis `look`, axis `up` pointing up the screen, the scene's
    height filling the pane and the scene left of centre: the scalar bar is on the right."""
    across = 3 - look - up
    c = [(bounds[2 * i] + bounds[2 * i + 1]) / 2 for i in range(3)]
    c[across] += _screenRight(look, up) * 0.18 * (bounds[2 * across + 1] - bounds[2 * across])
    far = 10 * max(bounds[2 * i + 1] - bounds[2 * i] for i in range(3))
    view.CameraFocalPoint = c
    view.CameraPosition = [c[i] + (far if i == look else 0.0) for i in range(3)]
    view.CameraViewUp = [1.0 if i == up else 0.0 for i in range(3)]
    view.CameraParallelScale = 0.53 * (bounds[2 * up + 1] - bounds[2 * up])


def _sharedTemperatureRange(src, fields):
    """{T: r, Ts: r}, one range from min T to the larger max, so gas and solid compare."""
    if not {"T", "Ts"} <= set(fields):
        return {}
    src.UpdatePipeline(pv.GetAnimationScene().AnimationTime)
    (tlo, thi), (_, shi) = (src.CellData[f].GetRange() for f in ("T", "Ts"))
    return {"T": [tlo, max(thi, shi)], "Ts": [tlo, max(thi, shi)]}


def _narrowBar(lut, view, title=None):
    """A scalar bar that fits a narrow pane: title on top, inside the right edge."""
    bar = pv.GetScalarBar(lut, view)
    bar.HorizontalTitle = 1
    bar.Position, bar.ScalarBarLength = [0.80, 0.1], 0.75
    bar.RangeLabelFormat = "%-#.4g"
    if title:
        bar.Title = title


def _halves(case, src, bounds, look, up):
    """The screen-left and screen-right halves of `src`, whole cells, split at the mesh centre."""
    across = 3 - look - up
    n = [0.0] * 3
    n[across] = float(_screenRight(look, up))
    out = []
    for side, invert in (("left", 1), ("right", 0)):
        c = pv.Clip(registrationName="%s overview %s half" % (case.label, side), Input=src)
        c.ClipType = "Plane"
        c.ClipType.Origin = [(bounds[2 * i] + bounds[2 * i + 1]) / 2 for i in range(3)]
        c.ClipType.Normal = n
        c.Crinkleclip, c.Invert = 1, invert
        out.append(c)
    return out


def overview(case, opts):
    """One tab: mesh field panes (default T|Ts halves, porosityF) | DEM spheres,
    linked cameras, the long axis up. "A|B" puts A on the left half and B on the right."""
    sl = _overviewSlice(case, opts)
    fopts = dict(opts, slice=sl) if sl else {k: v for k, v in opts.items() if k != "slice"}
    have = set(case.cellArrays())
    src = _sliced(case, fopts, case.label + " overview slice")
    bounds = case.mesh().GetDataInformation().GetBounds()
    up = _upAxis(case)
    if sl:
        look = max(range(3), key=lambda i: abs(sl["normal"][i]))
    else:
        look = min((i for i in range(3) if i != up), key=lambda i: bounds[2 * i + 1] - bounds[2 * i])
    panes = [[f for f in p.split("|") if f in have] for p in opts.get("fields", ["T|Ts", "porosityF"])]
    panes = [p for p in panes if p]
    opts = dict(opts, ranges=dict(_sharedTemperatureRange(src, sum(panes, [])), **opts.get("ranges", {})))
    views = []
    for fields in panes:
        v = _renderView("overview " + "|".join(fields))
        parts = _halves(case, src, bounds, look, up) if len(fields) == 2 else [src]
        for k, (part, f) in enumerate(zip(parts, fields)):
            rep = pv.Show(part, v)
            lut = _color(rep, v, "CELLS", f, opts)
            # One bar for both halves: their ranges match when they are T and Ts.
            rep.SetScalarBarVisibility(v, k == 0)
            _narrowBar(lut, v, "%s left, %s right" % tuple(fields) if len(fields) == 2 else None)
            if f in ("T", "Ts"):  # Ts is 0 where there is no solid: grey, not cold
                lut.UseBelowRangeColor, lut.BelowRangeColor = 1, [0.8, 0.8, 0.8]
            _unlit(rep)
        if parts[0] is not case.mesh():  # the outline would replace the mesh's own surface
            _outline(case, v)
        views.append(v)
    spheres = _spheres(case)
    if spheres is not None:
        keys = spheres.PointData.keys()
        f = next((c for c in opts.get("colorBy", ["lambda", "velocity", _radiusArray(spheres)])
                  if c in keys), None)
        if f:
            v = _renderView("overview spheres " + f)
            rep = pv.Show(_sphereGlyphs(spheres, case.label + " overview glyphs"), v)
            _narrowBar(_color(rep, v, "POINTS", f, opts), v)
            _outline(case, v)
            views.append(v)
    if views:
        t = pv.Show(pv.AnnotateTime(registrationName=case.label + " overview time",
                                    Format="t = {time:g} s"), views[0])
        t.WindowLocation, t.FontSize, t.Color = "Upper Left Corner", 14, [0.1, 0.1, 0.1]
    for i, v in enumerate(views):
        v.OrientationAxesVisibility = 0
        _lookUp(v, bounds, look, up)
        if i:
            pv.AddCameraLink(views[0], v, "overview camera %d" % i)
    return [("overview", views)] if views else []


VIEWS = {f.__name__: f for f in
         (meshFields, solidRegime, porosityThreshold, demSpheres, demSprings, overTime, overview)}

#: Views whose builder returns several panes for one tab: (title, [view, ...]).
MULTI_PANE = {"overview"}


# --------------------------------------------------------------------------
# Entry points
# --------------------------------------------------------------------------

#: PNGs default to a white background; the GUI keeps the user's palette (#287).
PNG_PALETTE = "WhiteBackground"


def _palette(name):
    """Load ParaView palette `name` (None: none), for pvbatch only: ParaView saves
    the palette on exit, so pgfView runs pvbatch with --dr (#290)."""
    if name:
        pv.LoadPalette(name)


def paletteBackground(name):
    """{view property: palette property} of palette `name`'s background, read
    without loading the palette."""
    p = pv.servermanager.ProxyManager().SMProxyManager.GetPrototypeProxy("palettes", name)
    if p is None:
        raise SystemExit("pgfView: no ParaView palette %r" % name)
    pairs = {"Background": "BackgroundColor", "Background2": "BackgroundColor2",
             "BackgroundColorMode": "BackgroundColorMode"}
    return {v: p.GetProperty(k) for v, k in pairs.items() if p.GetProperty(k)}


def _backgrounds(name, views):
    """Palette `name`'s background on these views only: the GUI keeps the user's
    palette, which ParaView would save on exit (#290)."""
    if not name:
        return
    bg = paletteBackground(name)
    for v in views:
        if v.SMProxy.GetProperty("UseColorPaletteForBackground"):
            v.UseColorPaletteForBackground = 0
            for k, prop in bg.items():
                v.SMProxy.GetProperty(k).Copy(prop)
            v.SMProxy.UpdateVTKObjects()


def note(level, text):
    """A status line in pgf's style (#286): `  WARN text`."""
    print("  %-4s %s" % (level, text), flush=True)


def _fmt(t):
    return "%g" % t


def writtenTime(times, t):
    """(time to render, warning or None) for a requested time `t`.

    ParaView shows the written time at or before `t` (the first if none is);
    say so when `t` itself was not written."""
    if t is None:
        return times[-1], None
    tol = 1e-9 * max(1.0, abs(t))
    if any(abs(x - t) <= tol for x in times):
        return t, None
    before = [x for x in times if x < t]
    shown = before[-1] if before else times[0]
    after = [x for x in times if x > t]
    near = " and ".join(_fmt(x) for x in (before[-1:] + after[:1]))
    return shown, "no results written at t = %s; rendering t = %s (nearest written: %s)" % (
        _fmt(t), _fmt(shown), near)


def _setTime(times, time):
    t, warn = writtenTime(times, time)
    if warn:
        note("WARN", warn)
    scene = pv.GetAnimationScene()
    scene.UpdateAnimationUsingDataTimeSteps()
    scene.AnimationTime = t
    return t


def build(case, time=None, only=None):
    """Build the case's views at `time` (default: last mesh time); returns
    [(title, [view, ...])], one tab each, and the time shown."""
    # Set the time first: colour ranges are fitted to the data shown at build.
    t = _setTime(case.times(), time)
    out = []
    for name, opts in case.viewSpec(only):
        if name not in VIEWS:
            raise SystemExit("pgfView: unknown view %r (have: %s)" % (name, ", ".join(VIEWS)))
        out += [(title, v if name in MULTI_PANE else [v]) for title, v in VIEWS[name](case, opts)]
    if not out:
        raise SystemExit("pgfView: no views apply to " + case.path)
    return out, t


def _startup():
    """The GUI's startup layout and its views (the empty RenderView1)."""
    v = pv.GetActiveView()
    first = pv.GetLayout(v) if v else None
    return first, (pv.GetViewsInLayout(first) if first else [])


def _showTabs(startup, tabs):
    """[(title, [view, ...])] as one layout tab each, replacing the startup tab."""
    for title, views in tabs:
        _paneLayout(title, views)
    first, stale = startup
    if first is not None:
        pv.RemoveLayout(first)
    for v in stale:
        pv.Delete(v)
    pv.SetActiveView(tabs[0][1][0])


def showGui(case, palette=None, time=None, only=None):
    """One layout tab per view, the time bar on `time` (default: last mesh time)."""
    startup = _startup()
    built, t = build(case, time, only)
    _backgrounds(palette, [v for _, views in built for v in views])
    _showTabs(startup, built)
    note("OK", "%d views of %s at t = %s" % (len(built), case.label, _fmt(t)))


def _tilde(p):
    home = os.path.expanduser("~")
    return "~" + p[len(home):] if p == home or p.startswith(home + os.sep) else p


def writePngs(case, outDir, time=None, size=(1000, 750), palette=PNG_PALETTE, only=None):
    """Render every view at `time` (default: last mesh time) to outDir/*.png."""
    os.makedirs(outDir, exist_ok=True)
    _palette(palette)
    built, t = build(case, time, only)
    written = []
    for title, views in built:
        for v in views:
            v.ViewTime = t
        # A multi-pane tab is rendered whole at `size`.
        target = views[0] if len(views) == 1 else _paneLayout(title, views)
        path = os.path.join(outDir, re.sub(r"[^\w.-]+", "_", title) + ".png")
        pv.SaveScreenshot(path, target, ImageResolution=list(size), FontScaling="Do not scale fonts")
        written.append(path)
    note("OK", "wrote %d PNGs at t = %s to %s" % (len(written), _fmt(t), _tilde(outDir)))
    return written


# --------------------------------------------------------------------------
# Comparing two cases
# --------------------------------------------------------------------------

# Views that get a third pane, A - B, when both cases share a mesh.
DIFF_VIEWS = {"meshFields"}


def _sameMesh(a, b):
    n = [c.mesh().GetDataInformation().GetNumberOfCells() for c in (a, b)]
    return n[0] == n[1]


def _caption(view, text, name):
    rep = pv.Show(pv.Text(registrationName=name, Text=text), view)
    rep.WindowLocation = "Upper Left Corner"
    rep.FontSize = 14
    rep.Color = [0.1, 0.1, 0.1]


def _diffView(a, b, field, opts, time):
    """A - B of a cell field on A's mesh, on a colour map symmetric about 0."""
    name = field + " A-B"
    d = diffSource(a.mesh(), b.mesh(), field, name, time)
    arr = d.CellData[name]
    if arr.GetNumberOfComponents() > 1:  # vectors: magnitude of the difference
        rng = [0.0, arr.GetRange(-1)[1] or 1.0]
    else:
        m = max(abs(x) for x in arr.GetRange()) or 1.0
        rng = [-m, m]
    v = _renderView(name)
    shown = _sliced(a, opts, name + " slice", d)
    rep = pv.Show(shown, v)
    # Hidden representations, so the GUI's Apply doesn't show the helpers here (#290).
    for p in (d.Input, d):
        if p != shown:
            pv.Hide(p, v)
    _color(rep, v, "CELLS", name, {"ranges": {name: rng}})
    _unlit(rep)
    if opts.get("slice"):
        _outline(a, v)
    _camera(v, opts, _viewAxis(a, opts))
    return v


def diffSource(srcA, srcB, field, name, time):
    """Cell array `name` = A's `field` - B's, with no Python-expression proxy:
    the GUI's editor for one segfaults ParaView 5.13 (#290)."""
    both = pv.AppendAttributes(registrationName=name + " inputs", Input=[srcA, srcB])
    both.UpdatePipeline(time)
    other = field + "_input_1"  # AppendAttributes' name for B's copy
    if other not in both.CellData.keys():
        raise SystemExit("pgfView: no %r from case B for A - B" % other)
    d = pv.Calculator(registrationName=name, Input=both)
    d.AttributeType = "Cell Data"
    d.ResultArrayName = name
    d.Function = '"%s" - "%s"' % (field, other)
    d.UpdatePipeline(time)
    return d


def buildCompare(a, b, time=None, only=None):
    """[(title, [view A, view B, (A - B)])] for caseA's views, and the time.

    B may hold postProcessing only (a reference/): then only overTime is shown.
    """
    meshes = b.hasMesh()
    times = a.times()
    if meshes:  # the common times; the last of them by default
        times = [t for t in times if any(abs(t - u) <= 1e-9 * max(1.0, abs(t)) for u in b.times())] or times
    time = _setTime(times, time)
    diff = meshes and _sameMesh(a, b)
    out = []
    for name, opts in a.viewSpec(only):
        if name not in VIEWS:
            raise SystemExit("pgfView: unknown view %r (have: %s)" % (name, ", ".join(VIEWS)))
        if name in MULTI_PANE:
            note("WARN", "%s is not shown with --compare" % name)
            continue
        if name == "overTime":
            out += [(t, [v]) for t, v in overTimeCharts([a, b], opts)]
            continue
        if not meshes:
            continue
        viewsB = dict(VIEWS[name](b, dict(opts, _extend=True)))
        for title, va in VIEWS[name](a, opts):
            panes = [(va, "A: " + a.label)]
            if title in viewsB:
                panes.append((viewsB[title], "B: " + b.label))
                if diff and name in DIFF_VIEWS:
                    panes.append((_diffView(a, b, title, opts, time), "A - B"))
            for i, (v, text) in enumerate(panes):
                _caption(v, text, "%s label %s" % (title, ("A", "B", "A-B")[i]))
                if i:
                    pv.AddCameraLink(panes[0][0], v, "%s %s" % (title, i))
            out.append((title, [v for v, _ in panes]))
    if not out:
        raise SystemExit("pgfView: nothing to compare between %s and %s" % (a.path, b.path))
    return out, time


def _paneLayout(title, views):
    """A layout tab with the views side by side."""
    layout = pv.CreateLayout(title)
    cells, rest = [], 0
    for k in range(len(views) - 1):  # split off one equal pane at a time; children of c are 2c+1, 2c+2
        layout.SplitHorizontal(rest, 1.0 / (len(views) - k))
        cells.append(2 * rest + 1)
        rest = 2 * rest + 2
    cells.append(rest)
    for c, v in zip(cells, views):
        layout.AssignView(c, v)
    return layout


def showCompareGui(a, b, palette=None, time=None, only=None):
    startup = _startup()
    built, t = buildCompare(a, b, time, only)
    _backgrounds(palette, [v for _, views in built for v in views])
    _showTabs(startup, built)
    note("OK", "%d views of %s vs %s at t = %s" % (len(built), a.label, b.label, _fmt(t)))


def writeComparePngs(a, b, outDir, time=None, size=(1000, 750), palette=PNG_PALETTE, only=None):
    """One PNG per view, its panes side by side, each `size` large."""
    os.makedirs(outDir, exist_ok=True)
    _palette(palette)
    built, t = buildCompare(a, b, time, only)
    written = []
    for title, views in built:
        for v in views:
            v.ViewTime = t
        layout = _paneLayout(title, views)
        path = os.path.join(outDir, re.sub(r"[^\w.-]+", "_", title) + ".png")
        pv.SaveScreenshot(path, layout, ImageResolution=[size[0] * len(views), size[1]],
                          FontScaling="Do not scale fonts")
        written.append(path)
    note("OK", "wrote %d PNGs at t = %s to %s" % (len(written), _fmt(t), _tilde(outDir)))
    return written
