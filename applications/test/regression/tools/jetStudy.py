#!/usr/bin/env python3
"""How far a jet reaches into a bed, per gas inertia model and mesh (#589).

  jetStudy.py run OUTDIR [--voidage V] [--jobs N]   run all cases, then report
  jetStudy.py report OUTDIR                         report runs already there

A study, not a registered case: 2-D, cold N2, no chemistry, the Ergun
resistance. A nozzle of 2 mm half width blows 30 m/s through 10 mm of free gas
into a bed of 8 mm pieces, 50 mm deep, with voidage V (default 0.4). The
outlet carries 1.5 m/s on average, so the axis never falls far below that. Run it inside
`pgf shell`; the cases are copies of canonical/forchheimer.
"""
import argparse
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE = Path(__file__).resolve().parents[4] / "tutorials/cases/canonical/forchheimer"
LENGTH, HEIGHT, GAP, NOZZLE = 60, 40, 10, 2     # mm
SPEED = 30
LIMITS = (10, 5, 3)      # m/s
RHO, RHO_APPARENT = 1500, 650
CELLS_PER_MM = (0.5, 1, 2)
MODELS = ("superficial", "interstitial")
TIMES = ("0.015", "0.02")

MESH = f"""vertices
(
    (0 0 0) ({LENGTH} 0 0) ({LENGTH} {NOZZLE} 0) (0 {NOZZLE} 0) ({LENGTH} {HEIGHT} 0) (0 {HEIGHT} 0)
    (0 0 1) ({LENGTH} 0 1) ({LENGTH} {NOZZLE} 1) (0 {NOZZLE} 1) ({LENGTH} {HEIGHT} 1) (0 {HEIGHT} 1)
);
blocks
(
    hex (0 1 2 3 6 7 8 9) (%d %d 1) simpleGrading (1 1 1)
    hex (3 2 4 5 9 8 10 11) (%d %d 1) simpleGrading (1 1 1)
);
edges ();
boundary
(
    inlet  {{ type patch; faces ((0 6 9 3)); }}
    outlet {{ type patch; faces ((1 2 8 7) (2 4 10 8)); }}
    walls  {{ type patch; faces ((3 9 11 5) (5 11 10 4)); }}
    axis   {{ type symmetryPlane; faces ((0 1 7 6)); }}
    yEmpty {{ type empty; faces (); }}
    zEmpty {{ type empty; faces ((0 3 2 1) (3 5 4 2) (6 7 8 9) (9 8 10 11)); }}
);
mergePatchPairs ();
"""


def edit(path, pattern, text):
    new, n = re.subn(pattern, lambda _: text, path.read_text(), flags=re.M | re.S)
    if n != 1:
        sys.exit(f"{path}: expected one match for {pattern}, found {n}")
    path.write_text(new)


def cases(out):
    return [(Path(out) / f"{model}_{n:g}", model, n) for model in MODELS for n in CELLS_PER_MM]


def setup(case, model, n, voidage):
    for d in ("0.orig", "constant", "system"):
        shutil.copytree(BASE / d, case / d)
    (case / "0.orig/Df").unlink()
    nx, ny, nozzle = int(LENGTH * n), int(HEIGHT * n), int(NOZZLE * n)
    edit(case / "system/blockMeshDict", r"^vertices.*", MESH % (nx, nozzle, nx, ny - nozzle))

    share = [(1e-8 if (i + 0.5) / n < GAP else 1 - voidage) for i in range(nx)]
    values = "\n".join(f"{1 - s * RHO_APPARENT / RHO:.12g}" for _ in range(ny) for s in share)
    for field in (case / "0.orig").iterdir():
        wall = "fixedValue; value uniform (0 0 0)" if field.name == "U" else "zeroGradient"
        edit(field, r"yEmpty \{ type empty; \}",
             f"walls {{ type {wall}; }}\n    axis {{ type symmetryPlane; }}\n    yEmpty {{ type empty; }}")
        if field.name.startswith("porosityF"):
            edit(field, r"^internalField .*?;",
                 f"internalField nonuniform List<scalar> {nx * ny} (\n{values}\n);")
    edit(case / "0.orig/U", r"^internalField .*?;", "internalField uniform (0 0 0);")
    edit(case / "0.orig/U", r"value +uniform \(0\.1 0 0\);", f"value uniform ({SPEED} 0 0);")
    edit(case / "constant/porosityProperties", r"^forchheimerCoeff .*?;",
         f"resistanceModel Ergun;\ngasInertiaModel {model};\nErgunCoeffs {{ pieceSize {{ wood 8e-3; }} }}")
    edit(case / "constant/solidThermophysicalProperties", r"rho +1000;",
         f"rho {RHO}; rhoApparent {RHO_APPARENT};")
    edit(case / "system/fvSolution", r"nOuterCorrectors +1;", "nOuterCorrectors 2;")
    settings = {"endTime": TIMES[-1], "deltaT": 1e-6, "writeInterval": 0.005, "maxCo": 0.3}
    for key, value in settings.items():
        edit(case / "system/controlDict", rf"^{key} [^\n]*;", f"{key} {value};")
    shutil.copytree(case / "0.orig", case / "0")


def run(case):
    for tool in ("blockMesh", "porousGasificationFoam"):
        with open(case / f"log.{tool}", "w") as log:
            if subprocess.run([tool], cwd=case, stdout=log, stderr=log, check=False).returncode:
                return


def reach(speeds, limit, n):
    """Depth in the bed [mm] where the speed on the axis falls below limit"""
    first = int(GAP * n)
    for i in range(first, len(speeds)):
        if speeds[i] < limit:
            a, b = speeds[i - 1], speeds[i]
            return f"{(i - 0.5 + (a - limit) / (a - b)) / n - GAP:.2f}"
    return "beyond"


def report(out):
    print("case  time  max axis speed  depth [mm] where the axis speed falls below",
          ", ".join(map(str, LIMITS)), "m/s")
    for case, _, n in cases(out):
        log = case / "log.porousGasificationFoam"
        if not log.exists() or not re.search(r"^End$", log.read_text(), re.M):
            print(f"{case.name}  did not finish")
            continue
        for time in TIMES:
            rows = re.findall(r"^\(([-\d.e+]+) [-\d.e+]+ [-\d.e+]+\)$", (case / time / "U").read_text(), re.M)
            axis = [float(x) for x in rows[:int(LENGTH * n)]]
            print(case.name, time, f"{max(axis):.1f}", *(reach(axis, limit, n) for limit in LIMITS))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("run", "report"))
    parser.add_argument("outdir")
    parser.add_argument("--jobs", type=int, default=2, help="cases side by side (default 2)")
    parser.add_argument("--voidage", type=float, default=0.4)
    args = parser.parse_args()
    if args.action == "run":
        for spec in cases(args.outdir):
            setup(*spec, args.voidage)
        with ThreadPoolExecutor(args.jobs) as pool:
            list(pool.map(run, [case for case, _, _ in cases(args.outdir)]))
    report(args.outdir)
