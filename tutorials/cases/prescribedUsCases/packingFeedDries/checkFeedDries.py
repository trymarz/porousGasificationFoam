#!/usr/bin/env python3
"""#537: the mesh feed fills a drying layer to the apparent cap, not past it.

Judged on the written times. The bed is at rest and char is inert, so char
changes only by the feed: held = initial + 0.9 * fed, with fed from the log.
"""
import re
import sys
from pathlib import Path

CAP = 0.6
FEED_SOLID_FRACTION = 1 - 0.7526
FEED_CHAR = 0.9
N_CELLS = 400
CELL_VOLUME = 1e-9    # 1 mm cubes


def values(path):
    txt = Path(path).read_text()
    m = re.search(r"internalField\s+nonuniform\s+List<scalar>\s*\d+\s*\((.*?)\)\s*;", txt, re.S)
    if m:
        return [float(v) for v in m.group(1).split()]
    return [float(re.search(r"internalField\s+uniform\s+([^;]+);", txt).group(1))] * N_CELLS


def fed_mass(log):
    """Total fed so far [kg], by time."""
    fed, total, t = {}, 0.0, None
    for line in log.read_text().splitlines():
        m = re.match(r"Time = ([0-9.eE+-]+)", line)
        if m:
            t = float(m.group(1))
        m = re.search(r"run totals (\S+) kg", line)
        if m:
            total = float(m.group(1))
        if t is not None:
            fed[t] = total
    return fed


def report(good, text):
    print("[%s] %s" % ("OK" if good else "FAIL", text))
    return good


times = sorted((d for d in Path(".").iterdir()
                if re.fullmatch(r"[0-9.eE+-]+", d.name) and (d / "alphaApparent").exists()
                and float(d.name) > 0), key=lambda d: float(d.name))
if not times:
    sys.exit("[PACKING] FAIL: no written alphaApparent")

fed = fed_mass(Path("log.porousGasificationFoam"))
rho_mix = 1 / (0.9 / 1050 + 0.1 / 1000)
char0 = FEED_SOLID_FRACTION * rho_mix * FEED_CHAR * CELL_VOLUME * N_CELLS

ok = True
peak = worst = 0.0
for d in times:
    a = max(values(d / "alphaApparent"))
    peak = max(peak, a)
    held = sum(values(d / "Ycharm")) * CELL_VOLUME
    supply = char0 + FEED_CHAR * fed[float(d.name)]
    worst = max(worst, abs(held / supply - 1))
    print("t = %s  max alphaApparent = %.10g  fed = %.6g kg" % (d.name, a, fed[float(d.name)]))

last = times[-1]
apparent = values(last / "alphaApparent")
feed_cells = [i for i, a in enumerate(apparent) if a > CAP - 1e-6]
skeletal = [1 - values(last / "porosityF")[i] for i in feed_cells]

ok &= report(peak <= CAP + 1e-8, "cap %g never passed, peak %.10g" % (CAP, peak))
ok &= report(len(feed_cells) == 20, "%d cells at the cap at the end (20 in the feed layer)" % len(feed_cells))
ok &= report(bool(skeletal) and max(skeletal) < FEED_SOLID_FRACTION - 1e-4,
             "their solid fraction is below the feed's %.4f: the apparent cap stopped the feed"
             % FEED_SOLID_FRACTION)
ok &= report(fed[float(last.name)] > 0 and worst <= 1e-5,
             "char balance: worst |held/(initial + fed) - 1| = %.3g" % worst)
print("[PACKING] OK" if ok else "[PACKING] FAILED")
sys.exit(0 if ok else 1)
