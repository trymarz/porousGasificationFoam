#!/usr/bin/env python3
"""Checks every written time: the solid fraction 1 - porosityF never passes
the cap, and some cell reaches it.

    python3 checkSkeletal.py CAP
"""
import re
import sys
from pathlib import Path


def values(path):
    body = Path(path).read_text().split("internalField", 1)[1]
    m = re.match(r"\s+uniform\s+([^;]+);", body)
    if m:
        return [float(m.group(1))]
    return [float(v) for v in body.split("(", 1)[1].split(")", 1)[0].split()]


cap = float(sys.argv[1])
times = sorted((d for d in Path(".").iterdir()
                if re.fullmatch(r"[0-9.eE+-]+", d.name) and float(d.name) > 0),
               key=lambda d: float(d.name))
if not times:
    sys.exit("[PACKING] FAIL: no written times")
peaks = []
for d in times:
    peaks.append(1.0 - min(values(d / "porosityF")))
    print("t = %s  max solid fraction = %.10g" % (d.name, peaks[-1]))
ok = max(peaks) <= cap + 1e-8 and max(peaks) >= cap - 1e-6
print("[PACKING] OK" if ok else "[PACKING] FAILED: cap %g, peak %.10g" % (cap, max(peaks)))
sys.exit(0 if ok else 1)
