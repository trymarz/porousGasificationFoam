#!/usr/bin/env python3
"""Report rules 3 and 4 of the mesh-scaffold contract for a finished coupled run.

Report only: it reads a case's output and changes nothing (doc/theory-DEM.md ->
The mesh and its scaffold; #484). Per output time it prints:

  coverage    solid cells (porosityF below --solid-below) whose centre lies
              farther than --reach cell sizes from every body surface, their
              share of the solid volume, and the largest gap in cell sizes;
  kinematics  body volume (or area) in the mesh solid against chi0 times the
              mesh apparent volume sum_k Ym_k/rhoApparent_k, per zone along z;
              chi0 is taken at the first time. In total, the ratio of the
              losses since then, each with its feed added back (below for when
              1 is its target): above 1 the scaffold shrinks too fast, below 1
              too slowly. Per zone, the drift of the zone's own
              ratio chi_k(t)/chi_k(t0): solid carried by Us moves both sides
              together and cancels, so below 1 is too fast, above 1 too slow;
  solid       the highest solid fraction 1 - porosityF in each zone;
  removal     where demAction is written (lambdaDict removeDisconnected, #493):
              cells asking the DEM to remove their bodies, and bodies still
              in them (they should leave at the next exchange).

The total ratio is printed only for lambdaMode apparentVolume and bodies whose
radius changes; else the two losses and the reason. With radius = r0*lambda, 1
is then the target for --measure volume, as far as bodies and mesh solid burn in
the same proportion everywhere (chi0 is one mean). Area goes with volume^(2/3):
the ratio starts near 0.67 and nears 1 as the bodies are used up (#547).

The drift assumes bodies and mesh solid move together, which rule 2 makes
true up to the interpolation; solid leaving through a patch counts as loss.

Bodies whose centre lies more than a cell size from every cell centre are out
of the mesh (a parked pool, #490) and are left out of every check. Bodies a
feeder puts into the bed are a feed, not negative loss: bedFeed.log (written by
tutorials/cases/DEM_common/bedFeed.py) gives them, and the total ratio then
compares body loss plus feed. Without the log, a change in the parked count is
reported and the ratio is not corrected.

Solid that solidFeed (constant/pyrolysisProperties) puts into the mesh is a feed
too: --log gives the solver log, whose "solid feed:" run totals are joined over
restarts and turned into apparent volume with the feed's Y. Without --log the
mesh feed is unknown and no total ratio is printed.

Bodies come from spheres/spheres_<t>.vtp, spheres/spheres.pvd, or YADE
vtk-spheres_<iter>.pvtu frames timed iter*deltaT; each needs a radii (or
radius) point array. rhoApparent comes from foamDictionary -expand when it is
on PATH, else from --rho-app.

Run through uv run --project "$PGF_ROOT/utilities/py_utils" python, which has
vtk and foamlib. Exit codes: 0 reported, 2 cannot read the case.
"""

import argparse
import glob
import math
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

try:
    import numpy as np
    from vtkmodules.util.numpy_support import vtk_to_numpy
    from vtkmodules.vtkCommonDataModel import vtkPointLocator, vtkPolyData
    from vtkmodules.vtkCommonCore import vtkPoints
    from vtkmodules.vtkFiltersCore import vtkAppendFilter
    from vtkmodules.vtkFiltersVerdict import vtkCellSizeFilter
    from vtkmodules.vtkFiltersCore import vtkCellCenters
    from vtkmodules.vtkIOParallel import vtkPOpenFOAMReader
    from vtkmodules.vtkIOXML import vtkXMLGenericDataObjectReader
    from foamlib import FoamFile
except ImportError as exc:
    print(f"ERROR: {exc}; run contractCheck.py through "
          'uv run --project "$PGF_ROOT/utilities/py_utils" python', file=sys.stderr)
    sys.exit(2)


def die(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(2)


def solid_species(case):
    d = FoamFile(os.path.join(case, "constant", "solidThermophysicalProperties"))
    try:
        return [str(s) for s in d["solidComponents"]]
    except Exception as exc:
        die(f"no solidComponents in constant/solidThermophysicalProperties: {exc}")


def rho_apparent(case, species, given):
    """rhoApparent per specie: --rho-app first, then foamDictionary -expand."""
    rho = dict(given)
    missing = [s for s in species if s not in rho]
    if missing and shutil.which("foamDictionary"):
        out = subprocess.run(
            ["foamDictionary", "-expand",
             os.path.join(case, "constant", "solidThermophysicalProperties")],
            capture_output=True, text=True, cwd=case).stdout
        for s in missing:
            m = re.search(rf"^\s*{re.escape(s)}Coeffs\b.*?\brhoApparent\s+([-+0-9.eE]+)\s*;",
                          out, re.M | re.S)
            if m:
                rho[s] = float(m.group(1))
    missing = [s for s in species if s not in rho]
    if missing:
        die(f"no rhoApparent for {', '.join(missing)}; pass --rho-app NAME=VALUE "
            "or put foamDictionary on PATH (pgf shell)")
    return rho


def control(case, key):
    return float(FoamFile(os.path.join(case, "system", "controlDict"))[key])


def body_frames(case):
    """{time: path} of the body frames the case wrote."""
    frames = {}
    for f in glob.glob(os.path.join(case, "spheres", "spheres_*.vtp")):
        m = re.search(r"spheres_([0-9.eE+-]+)\.vtp$", f)
        if m:
            frames[float(m.group(1))] = f
    pvd = os.path.join(case, "spheres", "spheres.pvd")
    if not frames and os.path.isfile(pvd):
        for ds in ET.parse(pvd).getroot().iter("DataSet"):
            frames[float(ds.get("timestep"))] = os.path.join(case, "spheres", ds.get("file"))
    if not frames:
        files = glob.glob(os.path.join(case, "**", "vtk-spheres_*.pvtu"), recursive=True)
        dt = control(case, "deltaT") if files else 1.0
        for f in files:
            m = re.search(r"_(\d+)\.pvtu$", f)
            if m:
                frames[round(int(m.group(1)) * dt, 12)] = f
    return frames


def read_bodies(path):
    r = vtkXMLGenericDataObjectReader()
    r.SetFileName(path)
    r.Update()
    data = r.GetOutput()
    pd = data.GetPointData()
    arr = pd.GetArray("radii") or pd.GetArray("radius")
    if arr is None or data.GetNumberOfPoints() == 0:
        die(f"{path}: no points with a radii or radius array")
    return vtk_to_numpy(data.GetPoints().GetData()).astype(float), vtk_to_numpy(arr).astype(float)


class Mesh:
    """Internal cells of the case: centres, volumes and fields per time."""

    def __init__(self, case, decomposed):
        foam = os.path.join(case, "case.foam")
        if not os.path.exists(foam):
            open(foam, "w").close()
        self.reader = vtkPOpenFOAMReader()
        self.reader.SetFileName(foam)
        self.reader.SetCaseType(0 if decomposed else 1)
        self.reader.CreateCellToPointOff()
        self.reader.DisableAllPatchArrays()
        self.reader.SetPatchArrayStatus("internalMesh", 1)
        self.reader.UpdateInformation()
        tv = self.reader.GetTimeValues()
        self.times = [tv.GetValue(i) for i in range(tv.GetNumberOfTuples())] if tv else []
        self.geometry = None

    def read(self, t, fields):
        self.reader.UpdateTimeStep(t)
        self.reader.Update()
        mb = self.reader.GetOutput()
        app = vtkAppendFilter()
        it = mb.NewIterator()
        it.InitTraversal()
        while not it.IsDoneWithTraversal():
            app.AddInputData(it.GetCurrentDataObject())
            it.GoToNextItem()
        app.Update()
        grid = app.GetOutput()
        if self.geometry is None:
            size = vtkCellSizeFilter()
            size.SetInputData(grid)
            size.ComputeVolumeOn()
            size.Update()
            vol = vtk_to_numpy(size.GetOutput().GetCellData().GetArray("Volume")).astype(float)
            cc = vtkCellCenters()
            cc.SetInputData(grid)
            cc.Update()
            centres = vtk_to_numpy(cc.GetOutput().GetPoints().GetData()).astype(float)
            self.geometry = (centres, np.abs(vol))
        cd = grid.GetCellData()
        out = {}
        for f in fields:
            a = cd.GetArray(f)
            if a is None:
                return None
            out[f] = vtk_to_numpy(a).astype(float)
        return out


def feed_log(case):
    """[(time, [refilled radii])] from bedFeed.log lines "t <time> refill <n> <r0> ..."; [] without it."""
    path = os.path.join(case, "bedFeed.log")
    if not os.path.isfile(path):
        return []
    out = []
    for line in open(path):
        w = line.split()
        if len(w) >= 5 and w[0] == "t" and w[2] == "refill":
            out.append((float(w[1]), [float(w[4])] * int(w[3])))
    return out


def fed(log, t0, t, measure):
    """Body measure fed into the bed in (t0, t]."""
    return sum(measure(r) for tt, rs in log if t0 < tt <= t + 1e-12 for r in rs)


def lambda_mode(case):
    try:
        return str(FoamFile(os.path.join(case, "constant", "lambdaDict")).get("lambdaMode", "constant"))
    except Exception as exc:
        die(f"cannot read lambdaMode in constant/lambdaDict: {exc}")


def mesh_feed(case, rho):
    """Apparent volume of 1 kg of the solidFeed [m3/kg]; None without a solidFeed."""
    d = FoamFile(os.path.join(case, "constant", "pyrolysisProperties"))
    try:
        if "solidFeed" not in d["pyrolysisCoeffs"]:
            return None
        Y = d["pyrolysisCoeffs", "solidFeed", "Y"]
        return sum(float(Y[f"Y{s}"]) / rho[s] for s in rho)
    except Exception as exc:
        die(f"cannot read solidFeed in constant/pyrolysisProperties: {exc!r}")


def mesh_feed_log(path):
    """[(time, kg fed so far)] from the solver log's "solid feed:" run totals.

    A resumed solver counts from zero again: its totals go on from the total at
    its start time, and what an interrupted run fed after that time is dropped.
    """
    rows, t, before, last, start = [(-math.inf, 0.0)], 0.0, 0.0, 0.0, None
    with open(path, errors="replace") as f:
        for line in f:
            if m := re.match(r"Create mesh for time = ([-+0-9.eE]+)", line):
                start = float(m.group(1))
            elif m := re.match(r"Time = ([-+0-9.eE]+)", line):
                t = float(m.group(1))
            elif m := re.match(r"solid feed:.*run totals ([-+0-9.eE]+) kg", line):
                kg = float(m.group(1))
                if start is not None or kg < last:
                    t0 = t if start is None else start
                    rows = [r for r in rows if r[0] <= t0 + 1e-9]
                    before, start = rows[-1][1], None
                last = kg
                rows.append((t, before + kg))
    return rows


def mesh_fed(rows, t0, t):
    """Mass [kg] fed into the mesh in (t0, t]."""
    def at(x):
        return max((r for r in rows if r[0] <= x + 1e-9), key=lambda r: r[0])[1]
    return at(t) - at(t0)


def resized(radii, known):
    """Whether any radius is not among the known ones (sorted)."""
    i = np.clip(np.searchsorted(known, radii), 1, max(len(known) - 1, 1))
    near = np.minimum(np.abs(known[np.minimum(i, len(known) - 1)] - radii),
                      np.abs(known[i - 1] - radii))
    return bool((near > 1e-5 * radii).any())


def no_ratio_reason(mode, changed, meshFeedUnknown):
    """Why the total ratio has no target of 1 here; "" where it has one."""
    if mode != "apparentVolume":
        return f"lambdaMode {mode} does not tie body size to the mesh apparent volume"
    if not changed:
        return "no body radius has changed, so the check cannot see the shrinkage"
    if meshFeedUnknown:
        return "solidFeed is set and its feed is unknown, give the solver log with --log"
    return ""


def total_line(bodyLost, bodyFed, meshLost, meshFed, reason, measure):
    """The total of rule 4; meshLost and meshFed times chi0, meshFed None without a feed."""
    out = f"  kinematics total: body lost {bodyLost:.4g}, fed {bodyFed:.4g}, chi0 x mesh lost {meshLost:.4g}"
    if meshFed is not None:
        out += f", chi0 x mesh fed {meshFed:.4g}"
    if reason:
        return f"{out}, no ratio: {reason}"
    lost = meshLost + (meshFed or 0.0)
    out += f", ratio {(bodyLost + bodyFed) / lost if lost else float('nan'):.3g}"
    return out + (" (area: about 0.67 to 1 while bodies are partly burnt)" if measure == "area" else "")


def nearest_gap(centres, pos, radii):
    """Distance from each cell centre to the nearest body surface (0 inside)."""
    pts = vtkPoints()
    for p in pos:
        pts.InsertNextPoint(*p)
    poly = vtkPolyData()
    poly.SetPoints(pts)
    loc = vtkPointLocator()
    loc.SetDataSet(poly)
    loc.BuildLocator()
    # the nearest centre is not always the nearest surface: take the best of a few
    rmax = float(radii.max())
    gap = np.empty(len(centres))
    from vtkmodules.vtkCommonCore import vtkIdList
    ids = vtkIdList()
    for i, c in enumerate(centres):
        j = loc.FindClosestPoint(c)
        d = float(np.linalg.norm(pos[j] - c)) - radii[j]
        loc.FindPointsWithinRadius(d + rmax, c, ids)
        for k in range(ids.GetNumberOfIds()):
            jj = ids.GetId(k)
            d = min(d, float(np.linalg.norm(pos[jj] - c)) - radii[jj])
        gap[i] = max(d, 0.0)
    return gap


def body_cells(centres, pos):
    """Index of the cell whose centre is nearest each body centre."""
    pts = vtkPoints()
    for c in centres:
        pts.InsertNextPoint(*c)
    poly = vtkPolyData()
    poly.SetPoints(pts)
    loc = vtkPointLocator()
    loc.SetDataSet(poly)
    loc.BuildLocator()
    return np.array([loc.FindClosestPoint(p) for p in pos], dtype=int)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("case")
    ap.add_argument("--solid-below", type=float, default=0.9999,
                    help="porosityF below which a cell is solid (default 0.9999)")
    ap.add_argument("--reach", type=float, default=2.0,
                    help="largest allowed gap to a body, in local cell sizes (default 2)")
    ap.add_argument("--zones", type=int, default=4, help="bands along z (default 4)")
    ap.add_argument("--measure", choices=("volume", "area"), default="volume",
                    help="body volume, or area for a scaffold one body thick")
    ap.add_argument("--rho-app", action="append", default=[], metavar="NAME=VALUE")
    ap.add_argument("--log", metavar="FILE",
                    help="solver log with the solid feed: lines, for a case with a solidFeed")
    ap.add_argument("--decomposed", action="store_true",
                    help="read processor* directories instead of the reconstructed case")
    a = ap.parse_args()

    case = os.path.abspath(a.case)
    species = solid_species(case)
    rho = rho_apparent(case, species,
                       [(kv.split("=")[0], float(kv.split("=")[1])) for kv in a.rho_app])
    mode = lambda_mode(case)
    feedVolume = mesh_feed(case, rho)
    if a.log and not os.path.isfile(a.log):
        die(f"no log {a.log}")
    feedRows = mesh_feed_log(a.log) if a.log and feedVolume is not None else None
    if feedRows is not None and len(feedRows) == 1:
        die(f"{a.log}: no 'solid feed:' line, though the case has a solidFeed")
    frames = body_frames(case)
    if not frames:
        die("no body frames (spheres/spheres_<t>.vtp, spheres.pvd or vtk-spheres_*.pvtu)")
    mesh = Mesh(case, a.decomposed)
    times = [t for t in mesh.times
             if any(abs(t - f) < 1e-9 * max(1.0, t) for f in frames)]
    if not times:
        die("no time written by both the mesh and the bodies")

    fields = ["porosityF"] + [f"Y{s}m" for s in species]
    print(f"case {case}")
    print(f"species {' '.join(f'{s}(rhoApparent {rho[s]:g})' for s in species)}; "
          f"measure {a.measure}; solid below porosityF {a.solid_below:g}; "
          f"reach {a.reach:g} cells; {a.zones} zones along z; lambdaMode {mode}")
    if feedRows is not None:
        print(f"mesh feed from {a.log}: {feedVolume:.4g} m3 apparent volume per kg, "
              f"last read at t {feedRows[-1][0]:g}")

    def body_measure(r):
        return math.pi * r**2 if a.measure == "area" else 4.0 / 3.0 * math.pi * r**3

    chi0 = None
    ref = None
    log = feed_log(case)
    for t in times:
        f = mesh.read(t, fields)
        if f is None:
            print(f"t {t:g}: skipped, not every field of {' '.join(fields)} is written")
            continue
        centres, vol = mesh.geometry
        pos, radii = read_bodies(frames[min(frames, key=lambda x: abs(x - t))])
        bc = body_cells(centres, pos)
        inMesh = np.linalg.norm(pos - centres[bc], axis=1) <= np.cbrt(vol)[bc]
        nOut = int((~inMesh).sum())
        pos, radii, bc = pos[inMesh], radii[inMesh], bc[inMesh]
        solid = f["porosityF"] < a.solid_below
        vapp = vol * sum(f[f"Y{s}m"] / rho[s] for s in species)
        z = centres[:, 2]
        if ref is None:
            edges = np.linspace(z[solid].min(), z[solid].max(), a.zones + 1)
            edges[-1] += 1e-12
        zone = np.clip(np.searchsorted(edges, z, side="right") - 1, 0, a.zones - 1)

        # rule 3
        h = np.cbrt(vol)
        gap = nearest_gap(centres[solid], pos, radii) / h[solid]
        bare = gap > a.reach
        share = vol[solid][bare].sum() / max(vol[solid].sum(), 1e-300)

        # rule 4: bodies whose cell is solid
        inside = solid[bc]
        bmeas = np.array([body_measure(r) for r in radii])
        bz = np.zeros(a.zones)
        np.add.at(bz, zone[bc][inside], bmeas[inside])
        mz = np.zeros(a.zones)
        np.add.at(mz, zone[solid], vapp[solid])
        if chi0 is None:
            chi0 = bz.sum() / max(mz.sum(), 1e-300)
            ref = (bz.copy(), mz.copy())
            t0, nOut0 = t, nOut
            knownRadii = np.unique(np.concatenate([radii] + [rs for _, rs in log if rs]))
            changed = False
            print(f"chi0 {chi0:.4g} at t {t:g} ({bz.sum():.4g} body {a.measure} / "
                  f"{mz.sum():.4g} m3 apparent volume)")

        sf = np.zeros(a.zones)
        for k in range(a.zones):
            m = zone == k
            sf[k] = (1.0 - f["porosityF"][m]).max() if m.any() else 0.0

        act = mesh.read(t, ["demAction"])
        removal = ""
        if act is not None:
            flagged = act["demAction"] > 0.5
            removal = (f"; removal {flagged.sum()} cells flagged, "
                       f"{int(flagged[bc].sum())} bodies in them")
        print(f"t {t:g}: coverage {bare.sum()}/{solid.sum()} solid cells beyond reach "
              f"({100 * share:.3g} % of solid volume), largest gap {gap.max() if gap.size else 0:.3g} cells; "
              f"bodies {len(radii)}, {inside.sum()} in the solid, {nOut} out of the mesh{removal}")
        feed = fed(log, t0, t, body_measure)
        note = "" if log or nOut == nOut0 else \
            f" (parked count changed {nOut0} -> {nOut} with no bedFeed.log: feed not counted)"
        changed = changed or resized(radii, knownRadii)
        meshFed = None if feedRows is None else \
            chi0 * feedVolume * mesh_fed(feedRows, t0, t)
        reason = no_ratio_reason(mode, changed, feedVolume is not None and feedRows is None)
        meshLost = chi0 * (ref[1].sum() - mz.sum())
        if abs(meshLost) <= 1e-12 * ref[0].sum():   # round-off, not a loss
            meshLost = 0.0
        print(total_line(ref[0].sum() - bz.sum(), feed, meshLost,
                         meshFed, reason, a.measure) + note)
        for k in range(a.zones):
            drift = (bz[k] / mz[k]) / (ref[0][k] / ref[1][k]) \
                if mz[k] > 0 and ref[0][k] > 0 and ref[1][k] > 0 else float("nan")
            print(f"  zone {k} z {edges[k]:.4g}..{edges[k + 1]:.4g}: drift {drift:.4g}, "
                  f"body {bz[k]:.4g}, mesh {mz[k]:.4g} m3, max solid fraction {sf[k]:.3g}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
