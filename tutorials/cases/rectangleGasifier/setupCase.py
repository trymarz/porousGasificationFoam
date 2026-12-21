#!/usr/bin/env python3
"""Mesh, pyrolysis yields and starting bed of rectangleGasifier.

    python3 setupCase.py [--dx 0.02] [--ch4 0.04]

Writes system/blockMeshDict and 0/ (from 0.orig/), and sets two lines in
constant/: the "wood =" reaction in chemistryProperties and the wood's Hf in
solidThermophysicalProperties. Every operating value below is provisional.
"""
import argparse
import re
import shutil
from math import exp
from pathlib import Path

CASE = Path(__file__).resolve().parent

# Geometry (m): x across, z up, one cell of `depth` in y.
width, height, depth = 0.2, 0.8, 0.016
port = (0.40, 0.44)          # side ports, both walls, z range

# Operation.
v_solid = 2.0e-4             # m/s, descent of the bed
ER = 0.25                    # O2 blown over the O2 for complete combustion
o2_stoich = 1.386            # kg O2/kg dry wood, C/H/O 50/6.2/43.8 wt %
moisture = 0.10              # of the wet wood
packing = 0.6                # particle volume of the fresh bed = maxApparentVolumeFraction

# Starting bed: hot char up to z_hot, then a linear ramp down to T_cold.
T_hot, T_cold, T_ignite = 900.0, 300.0, 1200.0   # K
z_hot, ramp = 0.50, 0.20     # m
r_ignite = 0.03              # m, char this close to a port starts at T_ignite

# Kinetics of drying and pyrolysis: as in constant/chemistryProperties.
A_dry, Ta_dry = 5.13e10, 10585.0
A_pyr, Ta_pyr = 1.38e10, 1.9e4
rho = dict(wood=1050.0, char=1050.0, moisture=1000.0)
# Particle (envelope) densities, as rhoApparent in solidThermophysicalProperties.
rho_app = dict(wood=630.0, char=229.0, moisture=1e5)

# Pyrolysis yields, kg per kg dry wood, at the reference CH4 yield.
reference = dict(char=0.2, CO=0.105, CO2=0.2146, H2=0.01, H2O=0.25,
                 CH4=0.04, tar=0.1804)
heat_pyr = 3.85e5            # J/kg dry wood at 298 K, endothermic
Hf_char = -2.12e4            # J/kg, as in solidThermophysicalProperties
atoms = dict(char=(1, 0, 0), CO=(1, 0, 1), CO2=(1, 0, 2), H2=(0, 2, 0),
             H2O=(0, 2, 1), CH4=(1, 4, 0), tar=(6, 6, 0))   # C, H, O
solved = ("tar", "CO", "H2O")   # these close C, H and O; the rest are fixed


def mass_fractions(sp):
    m = [n * w for n, w in zip(atoms[sp], (12.011, 1.008, 15.999))]
    return [v / sum(m) for v in m]


def solve3(a, b):
    """Gaussian elimination with pivoting, 3x3."""
    m = [row[:] + [v] for row, v in zip(a, b)]
    for i in range(3):
        p = max(range(i, 3), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        for r in range(3):
            if r != i:
                f = m[r][i] / m[i][i]
                m[r] = [u - f * v for u, v in zip(m[r], m[i])]
    return [m[i][3] / m[i][i] for i in range(3)]


def yields(ch4):
    """Yields at this CH4 yield with the reference C, H and O."""
    y = dict(reference, CH4=ch4)
    rhs = [sum(reference[s] * mass_fractions(s)[e] for s in reference)
           - sum(y[s] * mass_fractions(s)[e] for s in y if s not in solved)
           for e in range(3)]
    a = [[mass_fractions(s)[e] for s in solved] for e in range(3)]
    y.update(zip(solved, solve3(a, rhs)))
    if min(y.values()) < 0:
        raise SystemExit("CH4 yield %g needs a negative yield: %r" % (ch4, y))
    return y


def hf_gas(sp, T=298.15):
    """Enthalpy of formation (J/kg) from the case's JANAF coefficients."""
    txt = (CASE / "constant/thermo.compressibleGas").read_text()
    block = re.search(r"^%s\b.*?(?=^\}|\Z)" % sp, txt, re.M | re.S).group(0)
    W = float(re.search(r"molWeight\s+([\d.]+)", block).group(1))
    a = [float(v) for v in
         re.search(r"lowCpCoeffs\s*\(([^)]*)\)", block).group(1).split()]
    return 8314.47 / W * (a[5] + sum(a[i] * T ** (i + 1) / (i + 1)
                                     for i in range(5)))


def hf_wood(y):
    return sum(v * (Hf_char if s == "char" else hf_gas(s))
               for s, v in y.items()) - heat_pyr


def set_line(path, pattern, new):
    txt = path.read_text()
    out, n = re.subn(pattern, lambda m: new, txt, flags=re.M)
    if n != 1:
        raise SystemExit("%s: expected one line matching %r, found %d"
                         % (path, pattern, n))
    if out != txt:
        path.write_text(out)


def write_mesh(dx):
    """Three stacked blocks, so the ports are their own side faces."""
    zs = [0.0, port[0], port[1], height]
    cells = [round((b - a) / dx) for a, b in zip(zs, zs[1:])]
    nx = round(width / dx)
    for n, l in zip(cells + [nx], [b - a for a, b in zip(zs, zs[1:])] + [width]):
        if n < 1 or abs(n * dx - l) > 1e-9:
            raise SystemExit("dx %g does not divide the length %g" % (dx, l))
    v = [(x, y, z) for z in zs for x, y in
         ((-width / 2, -depth / 2), (width / 2, -depth / 2),
          (width / 2, depth / 2), (-width / 2, depth / 2))]
    quad = lambda *i: "            (%d %d %d %d)" % i
    left = lambda k: quad(4 * k, 4 * k + 4, 4 * k + 7, 4 * k + 3)
    right = lambda k: quad(4 * k + 1, 4 * k + 2, 4 * k + 6, 4 * k + 5)
    patches = [
        ("ports", "patch", [left(1), right(1)]),
        ("top", "patch", [quad(12, 13, 14, 15)]),
        ("outlet", "patch", [quad(0, 3, 2, 1)]),
        ("wall", "wall", [left(0), right(0), left(2), right(2)]),
        ("frontAndBack", "empty",
         [quad(4 * k, 4 * k + 1, 4 * k + 5, 4 * k + 4) for k in range(3)]
         + [quad(4 * k + 3, 4 * k + 7, 4 * k + 6, 4 * k + 2) for k in range(3)])]
    out = ["FoamFile", "{", "    version     2.0;", "    format      ascii;",
           "    class       dictionary;", "    object      blockMeshDict;", "}",
           "", "// Written by setupCase.py; edit that, not this.", "",
           "vertices", "("]
    out += ["    (%g %g %g)" % p for p in v] + [");", "", "blocks", "("]
    out += ["    hex (%s) (%d 1 %d) simpleGrading (1 1 1)"
            % (" ".join(str(4 * k + i) for i in range(8)), nx, n)
            for k, n in enumerate(cells)]
    out += [");", "", "boundary", "("]
    for name, kind, faces in patches:
        out += ["    " + name, "    {", "        type %s;" % kind,
                "        faces", "        ("] + faces + ["        );", "    }"]
    (CASE / "system/blockMeshDict").write_text("\n".join(out + [");", ""]))
    # Cell centres (x, z) in blockMesh's order: x fastest, then z.
    return [(-width / 2 + (i + 0.5) * dx, (k + 0.5) * dx)
            for k in range(sum(cells)) for i in range(nx)]


def T_bed(z):
    s = min(1.0, max(0.0, (z - z_hot) / ramp))
    return T_hot + s * (T_cold - T_hot)


def bed_profile(dz=1e-4):
    """[(M, X)] from z = 0 up: moisture left and wood converted, of the fresh
    amounts, after a steady descent through T_bed from the top."""
    M, X, rows = 1.0, 0.0, []
    for i in range(round(height / dz), -1, -1):
        T, dt = T_bed(i * dz), dz / v_solid
        M *= exp(-A_dry * exp(-Ta_dry / T) * dt)
        X = 1.0 - (1.0 - X) * exp(-A_pyr * exp(-Ta_pyr / T) * dt)
        rows.append((M, X))
    return rows[::-1]


def fresh_bulk():
    """kg of dry wood and of moisture per m3 of fresh bed, its particles
    filling `packing` of it (#520)."""
    wet = moisture / (1.0 - moisture)
    wood = packing / (1.0 / rho_app["wood"] + wet / rho_app["moisture"])
    return wood, wet * wood


def write_fields(centres, y_char):
    shutil.rmtree(CASE / "0", ignore_errors=True)
    shutil.copytree(CASE / "0.orig", CASE / "0")
    wood0, water0 = fresh_bulk()
    rows = bed_profile()
    f = {k: [] for k in ("Ywood", "Ychar", "Ymoisture", "porosityF", "Ts", "T")}
    for x, z in centres:
        M, X = rows[round(z / 1e-4)]
        m = dict(wood=wood0 * (1 - X), char=y_char * wood0 * X, moisture=water0 * M)
        # Slumped as columnSolidVelocity packs it: the fresh particle fraction.
        pack = sum(m0 / rho_app[s] for s, m0 in (("wood", wood0), ("moisture", water0)))
        scale = pack / sum(m[s] / rho_app[s] for s in m)
        m = {s: v * scale for s, v in m.items()}
        total = sum(m.values())
        near = min((x - s * width / 2) ** 2 + (z - sum(port) / 2) ** 2
                   for s in (-1, 1)) <= r_ignite ** 2
        for s in m:
            f["Y" + s].append(m[s] / total)
        f["porosityF"].append(1.0 - sum(m[s] / rho[s] for s in m))
        f["Ts"].append(T_ignite if near else T_bed(z))
        f["T"].append(f["Ts"][-1])
    f["porosityF0"] = f["porosityF"]
    for name, vals in f.items():
        set_line(CASE / "0" / name, r"^internalField[^;]*;",
                 "internalField   nonuniform List<scalar>\n%d\n(\n%s\n);"
                 % (len(vals), "\n".join("%.10g" % v for v in vals)))
    fresh = 1.0 - (wood0 / rho["wood"] + water0 / rho["moisture"])
    set_line(CASE / "0/porosityF",  # the top patch, the only fixedValue
             r"(?<=fixedValue;\n        value           )uniform [^;]*;",
             "uniform %.10g;" % fresh)
    area = width * depth
    feed = wood0 * v_solid * area
    o2 = ER * o2_stoich * feed
    set_line(CASE / "0/U", r"massFlowRate\s+constant\s[^;]*;",
             "massFlowRate    constant %.6g;" % o2)
    set_line(CASE / "0/Us", r"^internalField[^;]*;",
             "internalField   uniform (0 0 %.6g);" % -v_solid)
    set_line(CASE / "0/Us", r"value\s+uniform \(0 0 -[^;]*;",
             "value           uniform (0 0 %.6g);" % -v_solid)
    return feed, o2


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--dx", type=float, default=0.02, help="cell size, m")
    p.add_argument("--ch4", type=float, default=reference["CH4"],
                   help="CH4 yield, kg/kg dry wood")
    a = p.parse_args()
    y = yields(a.ch4)
    set_line(CASE / "constant/chemistryProperties", r"^    wood = .*$",
             "    wood = " + " + ".join("%.5g %s" % (y[s], s) for s in reference))
    set_line(CASE / "constant/solidThermophysicalProperties",
             r"^        Hf +\S+; *// pyrolysis$",
             "        Hf          %.5g;  // pyrolysis" % hf_wood(y))
    centres = write_mesh(a.dx)
    feed, o2 = write_fields(centres, y["char"])
    print("cells %d  dry feed %.4g kg/s  O2 %.4g kg/s  wood Hf %.5g J/kg"
          % (len(centres), feed, o2, hf_wood(y)))
    print("yields " + "  ".join("%s %.4f" % kv for kv in y.items()))


if __name__ == "__main__":
    main()
