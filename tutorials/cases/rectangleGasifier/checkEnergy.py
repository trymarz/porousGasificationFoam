#!/usr/bin/env python3
"""Energy balance of a rectangleGasifier run, one row per pair of written times.

    python3 checkEnergy.py [--log LOG] [--from S]     (--log as in checkGas.py)

All in W, enthalpies counted from the elements at 298.15 K: what the O2 and the
fresh wood bring, less what the gas and the solid take out, what the bed and the
gas gain, what the wall loses to the room, and the radiation each patch takes up
(Marshak patches; a zeroGradient G takes none). "left over" is what the solver
made (minus) or lost, also in % of the heat the blown-in O2 makes burning char
to CO. A patch's flux is the mean of the two written times, so write often.
Not counted: conduction in the solid through the top, and kinetic energy.
"""
import argparse
import re
from pathlib import Path

import checkGas as cg
import setupCase as case

SIGMA, T_STD, T_IN = 5.670374e-8, 298.15, 300.0
PATCHES = ("wall", "top", "outlet", "ports")


def gas_data():
    """{gas: (R/W, Tcommon, low, high, As, Ts)} from the case's JANAF file."""
    txt, out = Path("constant/thermo.compressibleGas").read_text(), {}
    for name, b in re.findall(r"^(\w+)[^\n]*\n\{(.*?)^\}", txt, re.M | re.S):
        num = lambda k: float(re.search(r"\b%s\s+([-\d.eE+]+)" % k, b).group(1))
        cf = lambda k: [float(v) for v in
                        re.search(k + r"\s*\(([^)]*)\)", b).group(1).split()]
        out[name] = (cg.R / num("molWeight"), num("Tcommon"), cf("lowCpCoeffs"),
                     cf("highCpCoeffs"), num("As"), num("Ts"))
    return out


GAS = gas_data()


def h_gas(s, T):
    """Absolute enthalpy, J/kg."""
    r, Tc, low, high = GAS[s][:4]
    a = low if T < Tc else high
    return r * (a[5] + sum(a[i] * T ** (i + 1) / (i + 1) for i in range(5)))


HF = {s: h_gas(s, T_STD) for s in cg.GASES}


def h_sensible(Y, T):
    return sum(y * (h_gas(s, T) - HF[s]) for s, y in Y.items() if y)


def transport(Y, T):
    """(mu, alpha = kappa/Cp) of the gas: Sutherland with OpenFOAM's Eucken kappa."""
    As, Ts = (sum(y * GAS[s][i] for s, y in Y.items()) for i in (4, 5))
    r = sum(y * GAS[s][0] for s, y in Y.items())
    mu = As * T ** 0.5 / (1 + Ts / T)
    cp = (h_sensible(Y, T + 1) - h_sensible(Y, T - 1)) / 2
    return mu, mu * (cp - r) * (1.32 + 1.77 * r / (cp - r)) / cp


def solid_data():
    txt = Path("constant/solidThermophysicalProperties").read_text()
    return {s: [float(re.search(r"\b%s\s+([-\d.eE+]+)" % k,
                                txt.split(s + "Coeffs")[1]).group(1))
                for k in ("Cp", "Hf")] for s in cg.SOLIDS}


SOLID = solid_data()


def h_solid(s, T):
    Cp, Hf = SOLID[s]
    return Hf + Cp * (T - T_STD)


def patch_cells():
    """{patch: the cell behind each of its faces}"""
    mesh = Path("constant/polyMesh")
    body = (mesh / "owner").read_text().split("}", 1)[1]
    owner = [int(v) for v in body[body.index("(") + 1:body.rindex(")")].split()]
    out, boundary = {}, (mesh / "boundary").read_text().split("}", 1)[1]
    for p in PATCHES:
        b = re.search(r"\b%s\s*\{([^}]*)\}" % p, boundary).group(1)
        n, start = (int(re.search(k + r"\s+(\d+);", b).group(1))
                    for k in ("nFaces", "startFace"))
        out[p] = owner[start:start + n]
    return out


def patch_entry(path, patch):
    txt = path.read_text()
    return re.search(r"\n\s*%s\s*\{(.*?)\n\s*\}" % patch,
                     txt[txt.index("boundaryField"):], re.S).group(1)


def patch_values(path, patch, n):
    """A patch's own face values; None where it has none (zeroGradient)."""
    m = re.search(r"\bvalue\s+(?:uniform\s+([-\d.eE+]+)|nonuniform[^(]*\(([^)]*)\))",
                  patch_entry(path, patch))
    if re.search(r"\btype\s+zeroGradient", patch_entry(path, patch)):
        return None
    return [float(m.group(1))] * n if m.group(1) else [float(v) for v in m.group(2).split()]


def wall_to_room(t):
    """(U, Ta) of the wall's insulation and outside air, W/m2/K and K."""
    b = patch_entry(Path(t, "T"), "wall")
    num = lambda k: float(re.search(k + r"[^;]*?([\d.eE+-]+)\)?\s*;", b).group(1))
    return 1 / (1 / num(r"\bh\s") + num("thicknessLayers") / num("kappaLayers")), num(r"\bTa\s")


class Run:
    def __init__(self, log):
        mesh = Path("system/blockMeshDict").read_text()
        blocks = [list(map(int, b)) for b in re.findall(r"\) \((\d+) 1 (\d+)\)", mesh)]
        self.nx, self.n = blocks[0][0], sum(a * b for a, b in blocks)
        self.dx = case.width / self.nx
        self.face = self.dx * case.depth          # every face of a patch: square cells
        self.cells = patch_cells()
        self.log, self.w = log, 0.0 if log else cg.withdrawal()
        self.o2 = float(re.search(r"massFlowRate\s+constant\s+([\d.e+-]+)",
                                  Path("0/U").read_text()).group(1))

    def state(self, t):
        """Stored J of bed and gas, and every flux at this time in W."""
        Y = {s: cg.field(t, s, self.n) for s in cg.GASES}
        T, Ts, p, por = (cg.field(t, f, self.n) for f in ("T", "Ts", "p", "porosityF"))
        S = {s: cg.field(t, "Y" + s, self.n) for s in cg.SOLIDS}
        of = lambda c: {s: Y[s][c] for s in cg.GASES}
        bed = gas = solid_out = 0.0
        for c in range(self.n):
            rho = p[c] / (T[c] * sum(Y[s][c] * GAS[s][0] for s in cg.GASES))
            h = sum(Y[s][c] * h_gas(s, T[c]) for s in cg.GASES)
            gas += self.dx * self.face * por[c] * (rho * h - p[c])
            spec = sum(S[s][c] / case.rho[s] for s in cg.SOLIDS)
            held = (1 - por[c]) / spec * sum(S[s][c] * h_solid(s, Ts[c])
                                             for s in cg.SOLIDS) if spec > 0 else 0.0
            bed += self.dx * self.face * held
            if c < self.nx:
                solid_out += self.face * self.w * held

        def conducted(Yf, Yc, Tc):
            """Into the domain from a face at T_IN: sensible heat, and the
            formation enthalpy of the species that diffuse."""
            mu, alpha = transport(Yf, T_IN)
            return self.face / (self.dx / 2) * (
                alpha * (h_sensible(Yf, T_IN) - h_sensible(Yc, Tc))
                + mu * sum((Yf[s] - Yc[s]) * HF[s] for s in cg.GASES))

        o2_only = {s: float(s == "O2") for s in cg.GASES}
        ports = self.o2 * h_gas("O2", T_IN) + sum(
            conducted(o2_only, of(c), T[c]) for c in self.cells["ports"])
        top = sum(conducted(of(c), of(c), T[c]) for c in self.cells["top"])
        U, Ta = wall_to_room(t)
        radiation = {}
        for patch, cells in self.cells.items():
            Tf = patch_values(Path(t, "T"), patch, len(cells)) or [T[c] for c in cells]
            if patch == "wall":
                wall = sum(U * self.face * (x - Ta) for x in Tf)
            G = patch_values(Path(t, "G"), patch, len(cells))
            radiation[patch] = 0.0 if G is None else sum(
                0.5 * self.face * (g - 4 * SIGMA * x ** 4) for g, x in zip(G, Tf))
        speed = 0.0 if self.log else sum(cg.top_speeds(t, self.nx, self.n, self.w))
        return dict(bed=bed, gas=gas, flux=dict(
            ports=ports, top=top, solid=solid_out, wall=wall,
            feed=speed * self.face, **{"rad_" + k: v for k, v in radiation.items()}))


def char_to_CO():
    """Heat of char + O2 -> CO at 298.15 K, J per kg O2, from the case's own data."""
    o2 = cg.MOLAR["O2"] / 2 / cg.MOLAR["CO"]      # kg O2 per kg CO
    return ((1 - o2) * h_solid("char", T_STD) - HF["CO"]) / o2


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--log")
    p.add_argument("--from", dest="start", type=float, default=0.0)
    a = p.parse_args()
    times = sorted((d.name for d in Path(".").iterdir()
                    if re.fullmatch(r"\d+(\.\d+)?", d.name) and (d / "G").exists()
                    and float(d.name) > 0 and float(d.name) >= a.start), key=float)
    if len(times) < 2:
        print("checkEnergy: needs two written times after 0")
        return
    run = Run(a.log)
    rows = [(r[0], r[len(cg.GASES) + 1] + sum(f * HF[s] for f, s in zip(r[1:], cg.GASES)))
            for r in cg.table("outletGas")]
    wood, water = case.fresh_bulk()
    h_feed = wood * h_solid("wood", T_IN) + water * h_solid("moisture", T_IN)   # J/m3
    heat = run.o2 * char_to_CO()
    print("All in W. The O2 makes %.0f W burning char to CO." % heat)
    print("%15s %9s %9s %9s %9s %9s %9s %7s %25s %9s %7s" % (
        "s", "O2 in", "wood in", "gas out", "solid out", "bed gain", "gas gain", "wall",
        "radiation " + "/".join(PATCHES), "left over", "%"))
    states = {t: run.state(t) for t in times}
    for t0, t1 in list(zip(times, times[1:])) + [(times[0], times[-1])] * (len(times) > 2):
        dt = float(t1) - float(t0)
        span = [t for t in times if float(t0) <= float(t) <= float(t1)]
        mean = {k: sum(0.5 * (states[u]["flux"][k] + states[v]["flux"][k])
                       * (float(v) - float(u)) for u, v in zip(span, span[1:])) / dt
                for k in states[t0]["flux"]}
        sel = [r for r in rows if float(t0) - 1e-9 <= r[0] <= float(t1) + 1e-9]
        if len(sel) < 2:
            raise SystemExit("checkEnergy: no outlet record from %s to %s s" % (t0, t1))
        gas_out = (sum(0.5 * (u[1] + v[1]) * (v[0] - u[0]) for u, v in zip(sel, sel[1:]))
                   / (sel[-1][0] - sel[0][0]))
        feed = mean["feed"] * h_feed
        if a.log:
            feed = cg.fed_between(a.log, float(t0), float(t1)) / dt * h_feed / (wood + water)
        bed, gas = ((states[t1][k] - states[t0][k]) / dt for k in ("bed", "gas"))
        rad = [mean["rad_" + k] for k in PATCHES]
        o2 = mean["ports"] + mean["top"]
        rest = o2 + feed - gas_out - mean["solid"] - bed - gas - mean["wall"] - sum(rad)
        print("%15s %9.1f %9.1f %9.1f %9.1f %9.1f %9.1f %7.1f %25s %9.1f %7.2f" % (
            t0 + "-" + t1, o2, feed, gas_out, mean["solid"], bed, gas, mean["wall"],
            "/".join("%.1f" % r for r in rad), rest, 100 * rest / heat))


if __name__ == "__main__":
    main()
