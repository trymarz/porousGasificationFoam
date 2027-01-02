#!/usr/bin/env python3
"""Set up and check the charSample cells: measured char rates on measured chips.

  charSample.py list          the samples, one folder each
  charSample.py setup NAME    copy flameEquilibrium/base and set up one sample
  charSample.py check         time to 50 % conversion, PGF against the measurement

The rates come from one source (powder of birch char), the conversion times from
another (chips of pine char), so nothing here is fitted to what it is checked on.
PGF has no diffusion inside the piece and no slowing by CO or H2.
"""
import os
import re
import shutil
import sys
from pathlib import Path

# Barrio 2002, NTNU thesis, birch char powder: CO2 3.1e6 1/s/bar^0.38, 215 kJ/mol
# (750-950 C); steam 2.62e8 1/s/bar^0.57, 237 kJ/mol (750-900 C). A is for mass
# fractions at 1 bar and a mean molar mass of 24: A = k0 (24/W)^n.
# The heat is 0: the chemistry step would cool so little char away from its fixed T.
REACTIONS = dict(
    CO2="char + 3.66406 CO2 = 4.66406 CO\n    (2.46e6 25859 300 0 1 0.38)",
    H2O="char + 1.49988 H2O = 2.33203 CO + 0.16785 H2\n    (3.09e8 28505 300 0 1 0.57)")

# Tagutchou 2008, Perpignan thesis, chips 5.5 x 5.5 x 10.5 mm of 402.5 kg/m3, in N2:
# gas, C, mole fraction, s to 50 % conversion read from Figs 37-40 (within about 5 %).
SAMPLES = {f"{gas}_{T}C_{100 * x:.0f}": (gas, T + 273.15, x, t50) for gas, T, x, t50 in (
    ("CO2", 900, 0.1, 3150), ("CO2", 900, 0.2, 1950), ("CO2", 900, 0.4, 1130),
    ("CO2", 1000, 0.2, 800), ("CO2", 1050, 0.2, 370),
    ("H2O", 800, 0.2, 2380), ("H2O", 900, 0.1, 1200), ("H2O", 900, 0.2, 870),
    ("H2O", 900, 0.4, 465), ("H2O", 1000, 0.2, 290))}

W = dict(CO2=44.01, H2O=18.015, N2=28.014)
# Outer area of the chip per m3 of solid char (1050 kg/m3 in the base case).
SAV = (4 / 5.5e-3 + 2 / 10.5e-3) * 1050 / 402.5
SOLID = 1e-6        # solid volume fraction, so small that the gas hardly changes
FACTOR = 3          # allowed between PGF and the measured time, either way


def edit(path, *changes):
    text = path.read_text()
    for pattern, new in changes:
        text, n = re.subn(pattern, lambda _: new, text, flags=re.M | re.S)
        if n != 1:
            sys.exit(f"{path}: expected one match for {pattern}, found {n}")
    path.write_text(text)


def setup(name):
    gas, T, x, t50 = SAMPLES[name]
    root = Path(os.environ.get("PGF_ROOT", "../../../.."))
    case = Path(name)
    for part in ("0.orig", "constant", "system"):
        shutil.copytree(root / "tutorials/cases/canonical/flameEquilibrium/base" / part, case / part)

    y = x * W[gas] / (x * W[gas] + (1 - x) * W["N2"])
    start = dict.fromkeys(("CO", "O2", "H2", "CO2", "H2O"), 0)
    start.update({gas: y, "N2": 1 - y, "T": T, "Ts": T,
                  "porosityF": 1 - SOLID, "porosityF0": 1 - SOLID})
    for field, value in start.items():
        edit(case / "0.orig" / field, (r"internalField[^;]*;", f"internalField   uniform {value};"))

    edit(case / "constant/chemistryProperties",
         (r"char \+.*?\(.*?\)", REACTIONS[gas]), (r"// Tcrit.*?$", "// charSample.py"))
    edit(case / "constant/specieTransferProperties", (r"h +0.01;", "h   0.1;"),
         (r"SAV +100;", f"SAV {SAV};"))
    edit(case / "constant/pyrolysisProperties",
         (r"subintegrateHeatTransfer", "frozenTemperature true;\n    subintegrateHeatTransfer"),
         (r"dispersedAboveSolidFraction +1e-8", "dispersedAboveSolidFraction 1e-10"),
         (r"connectedAboveSolidFraction +0.0001", "connectedAboveSolidFraction 1e-9"))
    end = FACTOR * t50
    edit(case / "system/controlDict", (r"^endTime .*?;", f"endTime {end};"),
         (r"^writeInterval .*?;", f"writeInterval {end};"), (r"^deltaT .*?;", f"deltaT {t50 / 100};"))
    edit(case / "system/regressionFunctions", (r"fields +\(.*?\)", "fields (T Ts porosityF)"))


def half_time(name):
    """Time at which half the char is gone, and the largest change of T and Ts."""
    data = next(Path(name).glob("postProcessing/regressionGasState/*/volFieldValue.dat"))
    rows = [[float(v) for v in line.split()] for line in data.read_text().splitlines()
            if not line.startswith("#")]
    T = SAMPLES[name][1]
    drift = max(abs(v - T) for r in rows for v in r[1:3])
    t0, X0 = 0.0, 0.0
    for t, *_, porosity in rows:
        X = 1 - (1 - porosity) / SOLID
        if X >= 0.5:
            return t0 + (0.5 - X0) / (X - X0) * (t - t0), drift
        t0, X0 = t, X
    return float("inf"), drift


def check():
    ok = True
    print("gas  T, C  mole %   t50 measured, s   t50 PGF, s   PGF/measured")
    for name, (gas, T, x, t50) in SAMPLES.items():
        t, drift = half_time(name)
        ok &= 1 / FACTOR <= t / t50 <= FACTOR and drift < 0.1
        print(f"{gas}  {T - 273.15:4.0f}  {100 * x:6.0f}  {t50:16.0f}  {t:11.0f}  {t / t50:13.2f}"
              + (f"   T moved {drift:.2g} K" if drift >= 0.1 else ""))
    print(f"charSample: {'PASS' if ok else 'FAIL'} (each time within a factor {FACTOR})")
    return ok


if __name__ == "__main__":
    if sys.argv[1:] == ["list"]:
        print(*SAMPLES)
    elif sys.argv[1:2] == ["setup"] and len(sys.argv) == 3 and sys.argv[2] in SAMPLES:
        setup(sys.argv[2])
    elif sys.argv[1:] == ["check"]:
        sys.exit(0 if check() else 1)
    else:
        sys.exit(__doc__)
