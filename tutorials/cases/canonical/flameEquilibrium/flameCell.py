#!/usr/bin/env python3
"""Set up and check one flameEquilibrium cell against reference.json.

  flameCell.py setup CELL        write the cell's initial Y, T and p into 0.orig
  flameCell.py check CELL MODE   check the last step (see check())

MODE is reversible, irreversible, fast, stiff or twoPasses, the gas set the cell ran with.
reference.json is written by
applications/test/regression/tools/flameEquilibriumReference.py.
"""

import glob
import json
import pathlib
import re
import sys

REF = json.loads((pathlib.Path(__file__).resolve().parent / "reference.json").read_text())
T_TOL = 0.1      # K
Y_TOL = 5e-5     # absolute, per species
OVERSHOOT = 0.9  # irreversible: share of the gap to complete conversion


def set_uniform(path, value):
    p = pathlib.Path(path)
    text, n = re.subn(r"internalField\s+uniform\s+[^;]+;",
                      f"internalField   uniform {value!r};", p.read_text())
    if n != 1:
        sys.exit(f"{path}: expected one uniform internalField, found {n}")
    p.write_text(text)


def setup(cell):
    for species, y in REF["cells"][cell]["Y0"].items():
        set_uniform(f"0.orig/{species}", y)
    for field in ("T", "Ts"):
        set_uniform(f"0.orig/{field}", REF["T0"])
    set_uniform("0.orig/p", REF["p0"])


def last_row():
    path, = glob.glob("postProcessing/regressionGasState/0/volFieldValue.dat")
    lines = open(path).read().splitlines()
    header = [l for l in lines if l.startswith("#")][-1].lstrip("#").split()
    names = [re.sub(r"volAverage\((\w+)\)", r"\1", h) for h in header]
    rows = [l.split() for l in lines if l and not l.startswith("#")]
    return dict(zip(names, map(float, rows[-1])))


def check(cell, mode):
    """reversible, fast, stiff, twoPasses: the end state is Cantera's equilibrium. irreversible: T has
    passed the equilibrium and covered OVERSHOOT of the way to complete
    conversion, whose third-order tail is too slow to finish in the run."""
    got = last_row()
    eq = REF["cells"][cell]["reversible"]
    if mode == "irreversible":
        full = REF["cells"][cell]["irreversible"]["T"]
        share = (got["T"] - eq["T"]) / (full - eq["T"])
        print(f"{cell} {mode}: t = {got['Time']:g} s, T = {got['T']:.2f} K, "
              f"{got['T'] - eq['T']:+.1f} K over the equilibrium {eq['T']:.2f} K; "
              f"complete conversion {full:.2f} K ({share:.3f} of the way)")
        ok = share >= OVERSHOOT
        print(f"{cell} {mode}: {'PASS' if ok else 'FAIL'} (share >= {OVERSHOOT})")
        return ok
    dT = got["T"] - eq["T"]
    dY = {s: got[s] - y for s, y in eq["Y"].items()}
    worst = max(dY, key=lambda s: abs(dY[s]))
    print(f"{cell} {mode}: t = {got['Time']:g} s, T = {got['T']:.3f} K, "
          f"equilibrium {eq['T']:.3f} K (T - equilibrium = {dT:+.3f} K); "
          f"largest |dY| {abs(dY[worst]):.2e} ({worst})")
    ok = abs(dT) <= T_TOL and abs(dY[worst]) <= Y_TOL
    print(f"{cell} {mode}: {'PASS' if ok else 'FAIL'} "
          f"(|dT| <= {T_TOL} K, |dY| <= {Y_TOL})")
    return ok


if __name__ == "__main__":
    if sys.argv[1:2] == ["setup"] and len(sys.argv) == 3:
        setup(sys.argv[2])
    elif sys.argv[1:2] == ["check"] and len(sys.argv) == 4:
        sys.exit(0 if check(sys.argv[2], sys.argv[3]) else 1)
    else:
        sys.exit(__doc__)
