# /// script
# requires-python = ">=3.10"
# dependencies = ["cantera>=3.0"]
# ///
"""Flag gas cells hotter than the adiabatic equilibrium of their own state.

Report only: reads a case's written times and changes nothing (#500). For each
cell it builds the gas from the case's own JANAF data, keeps its enthalpy,
pressure and elements, and lets Cantera equilibrate it (HP, Gibbs minimum over
the case species). Only lean or stoichiometric gas (equivalence ratio <= 1)
is judged: there equilibrium releases the most heat, so T > T_eq means energy
and species out of step. Rich gas is skipped and counted, since reforming takes
heat and its T_eq can be below T (doc/case-guide.md -> "Hot spots and the
adiabatic limit"). Per time: judged and skipped cells, those above T_eq + margin,
the worst with cell and centre, and the largest |sum(Y) - 1|.

  uv run utilities/adiabaticCheck.py <caseDir> [--times all|latest|T1,T2...]
      [--margin K] [--top N] [--atoms NAME=FORMULA]...
  uv run utilities/adiabaticCheck.py --self-test

Species come from constant/reactions, their data from
constant/thermo.compressibleGas; each species' atoms from its name (formula
such as CH4) or --atoms (tar=C6H6 by default, as the tutorials' thermo
comment says), checked against its molWeight. Cell centres from <time>/C or
0/C when present (postProcess -func writeCellCentres).
Exit codes: 0 no cell above the margin, 1 cells above it, 2 cannot read.
"""

import argparse
import pathlib
import re
import sys

import cantera as ct

DEFAULT_ATOMS = {"tar": "C6H6"}
WEIGHT = {"C": 12.011, "H": 1.008, "O": 15.999, "N": 14.007, "Ar": 39.948}


def fail(msg):
    print("adiabaticCheck: " + msg, file=sys.stderr)
    sys.exit(2)


def strip(text):
    return re.sub(r"/\*.*?\*/", "", re.sub(r"//[^\n]*", "", text), flags=re.S)


def formula(text):
    atoms = {}
    for el, n in re.findall(r"([A-Z][a-z]?)(\d*)", text):
        atoms[el] = atoms.get(el, 0) + (int(n) if n else 1)
    if "".join(re.findall(r"[A-Z][a-z]?\d*", text)) != text or not atoms:
        return None
    return atoms


def case_species(case):
    m = re.search(r"species\s*\(([^)]*)\)", strip((case / "constant/reactions").read_text()))
    if not m:
        fail("no species list in constant/reactions")
    return m.group(1).split()


def make_gas(thermo_text, names, atoms_override):
    text = strip(thermo_text)
    out = []
    for name in names:
        m = re.search(r"(?ms)^" + re.escape(name) + r"\s*\{(.*?)^\}", text)
        if not m:
            fail("species %s not in the thermo file" % name)
        block = m.group(1)
        num = lambda k: float(re.search(k + r"\s+([^;]+);", block).group(1))
        coeffs = lambda k: [float(c) for c in
                            re.search(k + r"\s*\(([^)]*)\)", block).group(1).split()]
        src = atoms_override.get(name, name)
        atoms = formula(src)
        if atoms is None:
            fail("cannot tell the atoms of %s; pass --atoms %s=FORMULA" % (name, name))
        mw = sum(WEIGHT[e] * n for e, n in atoms.items())
        if abs(mw / num("molWeight") - 1) > 5e-3:
            fail("%s=%s weighs %.3f, but its molWeight is %g"
                 % (name, src, mw, num("molWeight")))
        sp = ct.Species(name, atoms)
        sp.thermo = ct.NasaPoly2(num("Tlow"), num("Thigh"), 1e5,  # OpenFOAM Pstd
                                 [num("Tcommon")] + coeffs("highCpCoeffs")
                                 + coeffs("lowCpCoeffs"))
        out.append(sp)
    return ct.Solution(thermo="ideal-gas", species=out)


def read_field(path, n):
    if not path.exists():
        return None
    txt = path.read_text()
    body = txt[txt.index("internalField"):]
    word = body.split()[1]
    if word == "uniform":
        v = body.split()[2].rstrip(";")
        if v.startswith("("):
            v = re.search(r"uniform\s*\(([^)]*)\)", body).group(1).split()
            return [tuple(float(x) for x in v)] * n
        return [float(v)] * n
    m = re.search(r"nonuniform\s+List<(\w+)>\s*(\d+)\s*\(", body)
    if not m:
        fail("cannot read %s (binary or unknown format)" % path)
    count = int(m.group(2))
    rest = body[m.end():]
    if m.group(1) == "vector":
        vals = [tuple(float(x) for x in t.split())
                for t in re.findall(r"\(([^()]*)\)", rest)[:count]]
    else:
        vals = [float(x) for x in rest[:rest.index(")")].split()]
    if n is not None and len(vals) != n:
        fail("%s has %d values, expected %d" % (path, len(vals), n))
    return vals


def times(case, which):
    found = sorted((d for d in case.iterdir()
                    if d.is_dir() and re.fullmatch(r"[-+0-9.eE]+", d.name)
                    and (d / "T").exists()), key=lambda d: float(d.name))
    if which == "all":
        return found
    if which == "latest":
        return found[-1:]
    want = [float(t) for t in which.split(",")]
    return [d for d in found if any(abs(float(d.name) - w) < 1e-12 for w in want)]


def check_cell(gas, T, p, Y):
    gas.TPY = T, p, Y
    phi = gas.equivalence_ratio()
    gas.equilibrate("HP")
    return gas.T, phi


def check_time(case, tdir, gas, names, margin, top):
    T = read_field(tdir / "T", None)
    n = len(T)
    p = read_field(tdir / "p", n)
    Ys = []
    for s in names:
        y = read_field(tdir / s, n)
        if y is None:
            fail("%s/%s missing" % (tdir.name, s))
        Ys.append(y)
    C = read_field(tdir / "C", n) or read_field(case / "0" / "C", n)
    worst, above, rich, sumdev = [], 0, 0, 0.0
    for c in range(n):
        Y = [y[c] for y in Ys]
        sumdev = max(sumdev, abs(sum(Y) - 1))
        Teq, phi = check_cell(gas, T[c], p[c], Y)
        if phi > 1:
            rich += 1
            continue
        ex = T[c] - Teq
        if ex > margin:
            above += 1
        worst.append((ex, c, T[c], Teq))
    worst.sort(reverse=True)
    print("time %s: %d cells, %d rich (skipped), %d above T_eq + %g K,"
          " max |sum(Y)-1| %.2e" % (tdir.name, n, rich, above, margin, sumdev))
    for ex, c, Tc, Teq in worst[:top]:
        where = (" at (%.4g %.4g %.4g)" % C[c]) if C else ""
        print("  cell %d%s: T %.1f K, T_eq %.1f K, T - T_eq %+.1f K"
              % (c, where, Tc, Teq, ex))
    return above


def self_test():
    """Lean equilibrium cell not flagged; under-dissociated hotter gas is."""
    names = ["N2", "H2O", "CO", "O2", "H2", "CO2", "CH4"]
    thermo = (pathlib.Path(__file__).resolve().parents[1]
              / "tutorials/cases/rectangleGasifier/constant/thermo.compressibleGas")
    gas = make_gas(thermo.read_text(), names, {})
    gas.TPX = 1500, 1e5, "CO:2, O2:1, N2:4"
    gas.equilibrate("HP")
    Teq, Yeq = gas.T, list(gas.Y)
    assert abs(check_cell(gas, Teq, 1e5, Yeq)[0] - Teq) < 1.0
    gas.TPX = Teq + 150, 1e5, "CO2:2, N2:4"   # same atoms, fully burnt, hotter
    Teq2, phi = check_cell(gas, Teq + 150, 1e5, list(gas.Y))
    assert phi <= 1 and Teq + 150 - Teq2 > 10, (Teq, Teq2, phi)
    gas.TPX = 1300, 1e5, "CH4:1, H2O:1, N2:2"  # rich: reforming cools
    Teq3, phi = check_cell(gas, 1300, 1e5, list(gas.Y))
    assert phi > 1 and Teq3 < 1300, (Teq3, phi)
    assert formula("C6H6") == {"C": 6, "H": 6} and formula("tar") is None
    print("self-test passed: T_eq %.1f K" % Teq)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("case", nargs="?")
    ap.add_argument("--times", default="latest")
    ap.add_argument("--margin", type=float, default=10.0)
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--atoms", action="append", default=[], metavar="NAME=FORMULA")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.case:
        ap.error("caseDir is required")
    case = pathlib.Path(a.case)
    atoms = dict(DEFAULT_ATOMS)
    atoms.update(kv.split("=", 1) for kv in a.atoms)
    names = case_species(case)
    gas = make_gas((case / "constant/thermo.compressibleGas").read_text(), names, atoms)
    dirs = times(case, a.times)
    if not dirs:
        fail("no written time with T in " + str(case))
    above = sum(check_time(case, d, gas, names, a.margin, a.top) for d in dirs)
    sys.exit(1 if above else 0)


if __name__ == "__main__":
    main()
