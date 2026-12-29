#!/usr/bin/env python3
"""Set up and check the tarCracking cell.

  checkTarCracking.py setup    add freshTar to the copied base case, set the start
  checkTarCracking.py check    compare the history with a separate integration

The reference integrates only the cracking step, at constant volume and internal
energy, with the case's JANAF data. The rest of the gas set runs in the solver
too; at these temperatures and without O2 it is too slow to matter.
"""
import math
import re
import sys
from pathlib import Path

R = 8314.462618          # J/kmol/K
T0, P0, END = 1100.0, 1e5, 0.5
START = dict(freshTar=0.2, H2O=0.2, N2=0.6)     # mass fractions
SPECIES = ("N2", "H2O", "CO", "O2", "H2", "CO2", "CH4", "tar", "freshTar")
ATOMS = dict(H2O=(0, 2, 1), CO=(1, 0, 1), O2=(0, 0, 2), H2=(0, 2, 0),
             CO2=(1, 0, 2), CH4=(1, 4, 0), tar=(6, 6, 0), N2=(0, 0, 0))
T_TOL, Y_TOL, E_TOL = 0.1, 1e-4, 1e-6   # K; mass fraction; share of the element


def edit(path, pattern, text):
    new, n = re.subn(pattern, lambda _: text, Path(path).read_text(), flags=re.M)
    if n != 1:
        sys.exit(f"{path}: expected one match for {pattern}, found {n}")
    Path(path).write_text(new)


def setup():
    with open("constant/thermo.compressibleGas", "a") as f:
        f.write("\n" + Path("freshTar.thermo").read_text())
    edit("constant/reactions", r"CH4 tar$", "CH4 tar freshTar")
    text = Path("constant/reactions").read_text().rstrip()
    Path("constant/reactions").write_text(
        text[:-1] + "\n" + Path("freshTar.reaction").read_text() + "}\n")
    co = Path("0.orig/CO").read_text()
    for s in SPECIES:
        p = Path("0.orig", s)
        if not p.exists():
            p.write_text(re.sub(r"object\s+CO;", f"object      {s};", co))
        edit(p, r"internalField\s+uniform [^;]+;", f"internalField   uniform {START.get(s, 0)};")
    for f, v in (("T", T0), ("Ts", T0), ("p", P0)):
        edit(f"0.orig/{f}", r"internalField\s+uniform [^;]+;", f"internalField   uniform {v};")
    edit("system/controlDict", r"^endTime .*", f"endTime         {END};")
    edit("system/controlDict", r"^writeInterval .*", f"writeInterval   {END};")
    edit("system/regressionFunctions", r"^ +fields .*",
         "    fields          (%s T e rho p);" % " ".join(SPECIES))


def reaction():
    text = Path("freshTar.reaction").read_text()
    right = re.search(r'"freshTar = ([^"]+)"', text).group(1)
    nu = {s: float(n) for n, s in (t.split() for t in right.split(" + "))}
    A, Ta = (float(re.search(rf"\b{k}\s+([\d.e+-]+);", text).group(1)) for k in ("A", "Ta"))
    return nu, A, Ta


def thermo():
    """{species: (W, low coefficients, high coefficients)}"""
    text = Path("constant/thermo.compressibleGas").read_text()
    out = {}
    for s in SPECIES:
        b = re.search(rf"^{s}\b.*?^\}}", text, re.M | re.S).group(0)
        a = [[float(v) for v in re.search(k + r"\s*\(([^)]*)\)", b).group(1).split()]
             for k in ("lowCpCoeffs", "highCpCoeffs")]
        out[s] = (float(re.search(r"molWeight\s+([\d.]+)", b).group(1)), *a)
    return out


def u(species, T):
    """Internal energy, J/kmol."""
    a = species[1 if T < 1000 else 2]
    return R * (sum(a[i] * T ** (i + 1) / (i + 1) for i in range(5)) + a[5] - T)


def temperature(Y, energy, data, T):
    """T at which the mixture holds `energy`, J/kg."""
    e = lambda T: sum(y / data[s][0] * u(data[s], T) for s, y in Y.items())
    for _ in range(50):
        dT = (energy - e(T)) / (e(T + 0.5) - e(T - 0.5))
        T += dT
        if abs(dT) < 1e-9:
            return T
    sys.exit("reference: temperature not found")


def reference(times, nu, A, Ta, data):
    """[(T, Y)] at the times: midpoint steps of 0.1 ms."""
    W = data["freshTar"][0]

    def mix(left):
        Y = dict(START, freshTar=left)
        for s, n in nu.items():
            Y[s] = Y.get(s, 0) + (START["freshTar"] - left) / W * n * data[s][0]
        return Y
    energy = sum(y / data[s][0] * u(data[s], T0) for s, y in START.items())
    t, y, T, dt, out = 0.0, START["freshTar"], T0, 1e-4, []
    for end in times:
        while t < end - 1e-9:
            half = y * math.exp(-A * math.exp(-Ta / T) * dt / 2)
            y *= math.exp(-A * math.exp(-Ta / temperature(mix(half), energy, data, T)) * dt)
            T = temperature(mix(y), energy, data, T)
            t += dt
        out.append((T, mix(y)))
    return out


def history():
    lines = next(Path("postProcessing/regressionGasState").glob("*/volFieldValue.dat")
                 ).read_text().splitlines()
    head = [l for l in lines if l.startswith("#")][-1].lstrip("#").split()
    names = [re.sub(r"volAverage\((\w+)\)", r"\1", h) for h in head]
    return [dict(zip(names, map(float, l.split()))) for l in lines if l and l[0] != "#"]


def check():
    nu, A, Ta = reaction()
    data, rows = thermo(), history()
    ref = reference([r["Time"] for r in rows], nu, A, Ta, data)
    dT = max(abs(r["T"] - T) for r, (T, _) in zip(rows, ref))
    dY = max(abs(r[s] - Y.get(s, 0)) for r, (_, Y) in zip(rows, ref) for s in SPECIES)
    atoms = dict(ATOMS, freshTar=[sum(n * ATOMS[s][i] for s, n in nu.items()) for i in range(3)])
    element = lambda Y, i: sum(Y.get(s, 0) / data[s][0] * atoms[s][i] for s in SPECIES)
    drift = [element(rows[-1], i) / element(START, i) - 1 for i in range(3)]
    end = rows[-1]
    print(f"t = {end['Time']:g} s: {100 * (1 - end['freshTar'] / START['freshTar']):.2f} % of the "
          f"fresh tar cracked, T = {end['T']:.2f} K, reference {ref[-1][0]:.2f} K")
    print(f"largest difference over the run: T {dT:.3f} K, mass fraction {dY:.1e}")
    print("change of C, H, O: " + " ".join(f"{d:+.1e}" for d in drift))
    ok = dT <= T_TOL and dY <= Y_TOL and max(map(abs, drift)) <= E_TOL
    print(f"tarCracking: {'PASS' if ok else 'FAIL'} (dT <= {T_TOL} K, dY <= {Y_TOL}, elements <= {E_TOL})")
    return ok


if __name__ == "__main__":
    if sys.argv[1:] == ["setup"]:
        setup()
    elif sys.argv[1:] == ["check"]:
        sys.exit(0 if check() else 1)
    else:
        sys.exit(__doc__)
