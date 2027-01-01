#!/usr/bin/env python3
"""Set up and check gasInertiaModel interstitial in a 1-D column of N2 at 300 K.

  checkInertia.py list           the variants, one directory each
  checkInertia.py setup VARIANT  copy ../forchheimer and change it
  checkInertia.py check          judge all variants

The bed resists nothing here (Ergun with A = B = 0), so only the inertia of the
gas changes the pressure. v = U/voidage is the speed between the pieces.

  step   three zones of different voidage, steady flow. Isothermal ideal gas
         without loss: R T ln(p) + v^2/2 is the same in all zones.
  ramp   one voidage, inlet speed rising evenly: dp/dx = -rho/voidage dU/dt.

Each runs with the pressure equation of pEqn.H and, as "...Consistent", with
that of pcEqn.H; "...Graded" has cells of different length.
Three PIMPLE passes: with one, the energy equation takes dp/dt from the step
before, and the sound waves of the start hardly fade in a gas without friction.
"""
import math
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(os.environ.get("PGF_ROOT") or Path(__file__).resolve().parents[4])
BASE = ROOT / "tutorials/cases/canonical/forchheimer"
CELLS, LENGTH, P_OUT = 60, 0.05, 1e5
RT = 8.31446261815324 / 0.0280134 * 300
RHO, RHO_APPARENT = 1500.0, 650.0   # wood, skeletal and apparent, kg/m3
EMPTY = 1 - 1e-8
ZONES = {"step": (EMPTY, 0.4, 0.7), "ramp": (0.4, 0.4, 0.4)}
STEP_SPEED, RAMP_START, RAMP = 10.0, 1.0, 100.0     # m/s, m/s, m/s2
END = 0.05
RUNS = {"step": "step", "stepConsistent": "step", "stepGraded": "step",
        "ramp": "ramp", "rampConsistent": "ramp"}
LONGER = {"stepGraded": 0.1}        # its short cells take short steps: waves fade later
STOPS = {"noDensity": "has no rhoApparent", "bounded": "does not work with a bounded scheme"}
TOLERANCE = 0.01


def edit(path, pattern, text):
    new, n = re.subn(pattern, lambda _: text, path.read_text(), flags=re.M)
    if n != 1:
        sys.exit(f"{path}: expected one match for {pattern}, found {n}")
    path.write_text(new)


def setup(name):
    kind = RUNS.get(name, "step")
    case = Path(name)
    if case.exists():
        sys.exit(f"{case} exists; run Allclean first")
    for d in ("0.orig", "constant", "system"):
        shutil.copytree(BASE / d, case / d)
    (case / "0.orig/Df").unlink()

    porosity = [1 - (1 - voidage) * RHO_APPARENT / RHO
                for voidage in ZONES[kind] for _ in range(CELLS // 3)]
    values = "\n".join(f"{x:.16g}" for x in porosity)
    for field in ("porosityF", "porosityF0"):
        edit(case / "0.orig" / field, r"^internalField .*;",
             f"internalField   nonuniform List<scalar>\n{CELLS}\n(\n{values}\n);")
    speed = STEP_SPEED if kind == "step" else RAMP_START
    edit(case / "0.orig/U", r"^internalField .*;", f"internalField   uniform ({speed} 0 0);")
    edit(case / "0.orig/U", r"type +fixedValue;\n +value +uniform \(0\.1 0 0\);",
         f"type uniformFixedValue;\n        uniformValue table ((0 ({speed} 0 0)) "
         f"({END} ({speed + (RAMP * END if kind == 'ramp' else 0)} 0 0)));\n"
         f"        value uniform ({speed} 0 0);")

    edit(case / "constant/porosityProperties", r"^forchheimerCoeff .*;",
         "gasInertiaModel interstitial;\nresistanceModel Ergun;\n"
         "ErgunCoeffs { A 0; B 0; pieceSize { wood 8e-3; } }"
         if name != "noDensity" else "gasInertiaModel interstitial;")
    if name == "noDensity":
        shutil.copy(BASE / "0.orig/Df", case / "0.orig/Df")
    else:
        edit(case / "constant/solidThermophysicalProperties", r"rho +1000;",
             f"rho {RHO}; rhoApparent {RHO_APPARENT};")
    if name == "bounded":
        edit(case / "system/fvSchemes", r"div\(phi,U\) .*;", "div(phi,U) bounded Gauss upwind;")
    edit(case / "system/fvSolution", r"nOuterCorrectors +1;", "nOuterCorrectors 3;")
    if name.endswith("Consistent"):
        edit(case / "system/fvSolution", r"^ +momentumPredictor yes;",
             "    momentumPredictor yes;\n    consistent yes;")
    edit(case / "system/blockMeshDict", r"\(25 1 1\)", f"({CELLS} 1 1)")
    if name.endswith("Graded"):     # the last cell 4 times as long as the first
        edit(case / "system/blockMeshDict", r"simpleGrading \(1 1 1\)", "simpleGrading (4 1 1)")
    edit(case / "system/controlDict", r"^endTime .*;", f"endTime {LONGER.get(name, END)};")
    edit(case / "system/controlDict", r"^deltaT .*;", "deltaT 1e-5;")


def solver_log(name):
    return (Path(name) / "log.porousGasificationFoam").read_text()


def pressures(name):
    """Pressure [Pa] in the middle of each of the three zones at the end"""
    if not re.search(r"^End$", solver_log(name), re.M):
        sys.exit(f"{name}: the solver did not finish")
    text = (Path(name) / f"{LONGER.get(name, END):g}" / "p").read_text()
    cells = [float(x) for x in
             re.search(r"internalField +nonuniform List<scalar>\s*\d+\s*\(([^)]*)\)", text).group(1).split()]
    if len(cells) != CELLS:
        sys.exit(f"{name}: {len(cells)} pressures for {CELLS} cells")
    zone = CELLS // 3
    return [(cells[i * zone + zone // 2 - 1] + cells[i * zone + zone // 2]) / 2 for i in range(3)]


def step_drops():
    """Expected pressure of zones 1 and 2 above zone 3 [Pa]"""
    p = [P_OUT] * 3
    for _ in range(50):
        # the same mass flux p U in every zone; the inlet fixes U of the first
        v = [STEP_SPEED * p[0] / (p[i] * ZONES["step"][i]) for i in range(3)]
        p = [P_OUT * math.exp((v[2] ** 2 - v[i] ** 2) / (2 * RT)) for i in range(3)]
    return p[0] - p[2], p[1] - p[2]


def check():
    ok = True

    def judge(text, good):
        nonlocal ok
        ok &= good
        print(f"{text} {'ok' if good else 'WRONG'}")

    for name, kind in RUNS.items():
        p = pressures(name)
        measured = (p[0] - p[2], p[1] - p[2])
        if kind == "step":
            expected = step_drops()
        else:
            slope = P_OUT / RT * RAMP / ZONES["ramp"][0]
            expected = (slope * LENGTH * 2 / 3, slope * LENGTH / 3)
        for zone, m, e in zip(("1", "2"), measured, expected):
            judge(f"{name}: zone {zone} above zone 3 by {m:.5g} Pa, expected {e:.5g} Pa,"
                  f" {100 * (m / e - 1):+.2f} %", abs(m / e - 1) <= TOLERANCE)
    for name, message in STOPS.items():
        found = message in re.sub(r"\s+", " ", solver_log(name))
        judge(f"{name}: {'stopped' if found else 'no message: ' + message}", found)
    print(f"gasInertia: {'PASS' if ok else 'FAIL'} (within {100 * TOLERANCE:g} %)")
    return ok


if __name__ == "__main__":
    if sys.argv[1:] == ["list"]:
        print(*RUNS, *STOPS)
    elif sys.argv[1:2] == ["setup"] and len(sys.argv) == 3:
        setup(sys.argv[2])
    elif sys.argv[1:] == ["check"]:
        sys.exit(0 if check() else 1)
    else:
        sys.exit(__doc__)
