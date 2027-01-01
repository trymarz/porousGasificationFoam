#!/usr/bin/env python3
"""Set up and check the Ergun resistance in a 1-D column of N2 at 300 K.

  checkErgun.py list           the variants, one directory each
  checkErgun.py setup VARIANT  copy ../forchheimer and change it
  checkErgun.py check          judge all variants

Each pressure drop is compared with the isothermal ideal-gas integral of
porousResistanceStudy.py, fed with Ergun's two coefficients worked out here.
The gap is a mesh effect: up to 0.4 % with 100 cells, 0.1 % with 400.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ.get("PGF_ROOT") or Path(__file__).resolve().parents[4])
STUDY = ROOT / "applications/test/regression/tools/porousResistanceStudy.py"
BASE = ROOT / "tutorials/cases/canonical/forchheimer"
A, B, CELLS = 150.0, 1.75, 100
SOLIDS = {                  # skeletal and apparent density kg/m3, piece size m
    "wood": (1500.0, 650.0, 8e-3),
    "ash": (2500.0, 1000.0, 1e-3),
}
# voidage, share of ash in the volume of the pieces, inlet velocity m/s
COLUMNS = {
    "slow": (0.4, 0.0, 0.02),       # mostly friction
    "fast": (0.4, 0.0, 1.0),        # mostly swirls
    "loose": (0.7, 0.0, 1.0),
    "sparse": (0.95, 0.0, 1.0),
    "mixed": (0.4, 0.1, 0.3),       # a tenth of fine ash
}
TRACE = {"trace": (1 - 1e-8, 0.0, 1.0)}
STOPS = {
    "full": ((-0.01, 0.0, 0.1), "The pieces leave no space for the gas in cell"),
    "noSize": ((0.4, 0.1, 0.1), "Entry 'ash' not found in dictionary"),
}
TOLERANCE, TRACE_SHARE = 0.005, 1e-5


def edit(path, pattern, text):
    new, n = re.subn(pattern, lambda _: text, path.read_text(), flags=re.M)
    if n != 1:
        sys.exit(f"{path}: expected one match for {pattern}, found {n}")
    path.write_text(new)


def pieces(voidage, ash):
    """{solid: volume of its pieces per volume of the cell}"""
    return {"wood": (1 - voidage) * (1 - ash), "ash": (1 - voidage) * ash}


def setup(name):
    voidage, ash, velocity = {**COLUMNS, **TRACE, **{k: v[0] for k, v in STOPS.items()}}[name]
    case = Path(name)
    if case.exists():
        sys.exit(f"{case} exists; run Allclean first")
    for d in ("0.orig", "constant", "system"):
        shutil.copytree(BASE / d, case / d)
    (case / "0.orig/Df").unlink()       # Ergun must not need it

    mass = {s: v * SOLIDS[s][1] for s, v in pieces(voidage, ash).items()}
    skeleton = sum(m / SOLIDS[s][0] for s, m in mass.items())
    (case / "0.orig/Yash").write_text((case / "0.orig/Ywood").read_text().replace("Ywood", "Yash"))
    values = {f"Y{s}": m / sum(mass.values()) for s, m in mass.items()}
    values.update(porosityF=1 - skeleton, porosityF0=1 - skeleton)
    for field, value in values.items():
        edit(case / "0.orig" / field, r"^internalField .*;", f"internalField   uniform {value:.16g};")
    edit(case / "0.orig/U", r"^internalField .*;", f"internalField   uniform ({velocity} 0 0);")
    edit(case / "0.orig/U", r"value +uniform \(0\.1 0 0\);", f"value           uniform ({velocity} 0 0);")

    sizes = {s: p[2] for s, p in SOLIDS.items() if (name, s) != ("noSize", "ash")}
    edit(case / "constant/porosityProperties", r"^forchheimerCoeff .*;",
         "resistanceModel Ergun;\n\nErgunCoeffs\n{\n    pieceSize { %s }\n}"
         % " ".join(f"{s} {d:g};" for s, d in sizes.items()))
    thermo = case / "constant/solidThermophysicalProperties"
    edit(thermo, r"^solidComponents .*;", "solidComponents ( wood ash );")
    wood = re.search(r"^woodCoeffs\n\{.*?^\}\n", thermo.read_text(), re.M | re.S).group(0)
    blocks = [re.sub(r"rho +1000;", f"rho     {rho:g};\n        rhoApparent {apparent:g};",
                     wood.replace("woodCoeffs", f"{s}Coeffs"))
              for s, (rho, apparent, _) in SOLIDS.items()]
    thermo.write_text(thermo.read_text().replace(wood, "\n".join(blocks)))
    edit(case / "system/blockMeshDict", r"\(25 1 1\)", f"({CELLS} 1 1)")


def solver_log(name):
    return next(Path(name).glob("log.porousGasificationFoam")).read_text()


def drops(name, voidage, ash, _velocity):
    """(measured, expected) pressure drop [Pa]"""
    if not re.search(r"^End$", solver_log(name), re.M):
        sys.exit(f"{name}: the solver did not finish")
    surface = sum(v / SOLIDS[s][2] for s, v in pieces(voidage, ash).items())
    done = subprocess.run(
        [sys.executable, STUDY, "--expect", name,
         "--df", repr(A * surface**2 / voidage**3), "--forchheimer", repr(B * surface / voidage**3)],
        capture_output=True, text=True, check=False)
    if done.returncode:
        sys.exit(f"{name}: {done.stderr}")
    row = Path(done.stdout.strip()).read_text().splitlines()[-1].split()
    return float(row[1]), float(row[2])


def check():
    ok = True
    for name, spec in COLUMNS.items():
        measured, expected = drops(name, *spec)
        good = abs(measured / expected - 1) <= TOLERANCE
        ok &= good
        print(f"{name}: {measured:.5g} Pa, expected {expected:.5g} Pa, "
              f"{100 * (measured / expected - 1):+.2f} % {'ok' if good else 'WRONG'}")
    share = abs(drops("trace", *TRACE["trace"])[0]) / drops("fast", *COLUMNS["fast"])[0]
    good = share <= TRACE_SHARE
    ok &= good
    print(f"trace: {share:.1e} of the packed column's pressure drop {'ok' if good else 'WRONG'}")
    for name, (_, message) in STOPS.items():
        good = message in re.sub(r"\s+", " ", solver_log(name))
        ok &= good
        print(f"{name}: {'stopped as it must' if good else 'WRONG, no message: ' + message}")
    print(f"ergun: {'PASS' if ok else 'FAIL'} (pressure drop within {100 * TOLERANCE:g} %)")
    return ok


if __name__ == "__main__":
    if sys.argv[1:] == ["list"]:
        print(*COLUMNS, *TRACE, *STOPS)
    elif sys.argv[1:2] == ["setup"] and len(sys.argv) == 3:
        setup(sys.argv[2])
    elif sys.argv[1:] == ["check"]:
        sys.exit(0 if check() else 1)
    else:
        sys.exit(__doc__)
