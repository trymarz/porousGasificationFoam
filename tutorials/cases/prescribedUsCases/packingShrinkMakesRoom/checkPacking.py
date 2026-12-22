#!/usr/bin/env python3
"""#520 checks on the written times: alphaApparent never above the cap, and
optionally the cap reached (--reach) or the char mass grown (--grow).

    python3 checkPacking.py CAP [--reach] [--grow]
"""
import re
import sys
from pathlib import Path


def values(path):
    txt = Path(path).read_text()
    m = re.search(r"internalField\s+nonuniform\s+List<scalar>\s*(\d+)\s*\((.*?)\)\s*;", txt, re.S)
    if m:
        return [float(v) for v in m.group(2).split()]
    m = re.search(r"internalField\s+uniform\s+([^;]+);", txt)
    return [float(m.group(1))]


cap = float(sys.argv[1])
times = sorted((d for d in Path(".").iterdir()
                if d.is_dir() and re.fullmatch(r"[0-9.eE+-]+", d.name)
                and float(d.name) > 0 and (d / "alphaApparent").exists()),
               key=lambda d: float(d.name))
if not times:
    sys.exit("[PACKING] FAIL: no written alphaApparent")
ok = True
peak = 0.0
for d in times:
    a = max(values(d / "alphaApparent"))
    peak = max(peak, a)
    print("t = %s  max alphaApparent = %.10g" % (d.name, a))
    if a > cap + 1e-8:
        print("[PACKING] FAIL: above maxApparentVolumeFraction %g at t = %s" % (cap, d.name))
        ok = False
if "--reach" in sys.argv and peak < cap - 1e-6:
    print("[PACKING] FAIL: cap %g never reached (peak %.10g)" % (cap, peak))
    ok = False
if "--grow" in sys.argv:
    first = sum(values(times[0] / "Ycharm"))
    last = sum(values(times[-1] / "Ycharm"))
    print("char mass sum: first write %.6g, last %.6g" % (first, last))
    if not last > first * (1 + 1e-3):
        print("[PACKING] FAIL: no solid entered the packed column")
        ok = False
print("[PACKING] OK" if ok else "[PACKING] FAILED")
sys.exit(0 if ok else 1)
