#!/usr/bin/env python3
"""Outlet gas, temperatures and C/H/O balance of a rectangleGasifier run.

    python3 checkGas.py [--log LOG] [window]     window: s averaged at the end (default 2)

The balance compares, between the first written time and the last, the change
of what the domain holds with what crossed its boundary: O2 in at the ports,
wood in at the top, gas and solid out at the bottom. Its residual is relative
to the element that entered or that the solid released. The solid crosses the
top and bottom at the speeds columnSolidVelocity set: each column's face
speeds follow from its written cell Us (a cell's Us is the mean of its two
faces), up from the withdrawal speed at the bottom.

With --log (rectangleGasifierDEM: the spheres set Us, a solidFeed layer feeds
the bed and the outlet is a grate) no solid crosses either end; the wood fed is
read from the log's "solid feed:" run totals.
"""
import re
import sys
from pathlib import Path

import setupCase as case

R = 8314.47
W = dict(zip("CHO", (12.011, 1.008, 15.999)))
GASES = ("N2", "O2", "H2O", "CO", "CO2", "H2", "CH4", "tar")
MOLAR = dict(N2=28.0134, O2=31.9988, H2O=18.0153, CO=28.0106, CO2=44.01,
             H2=2.01594, CH4=16.0428, tar=78.1147)
SOLIDS = ("wood", "char", "moisture")


def table(name):
    """Rows of all parts of a restarted run, by time; a later part wins."""
    rows = {}
    for path in sorted(Path("postProcessing", name).glob("*/*"),
                       key=lambda p: float(p.parent.name)):
        part = [[float(v) for v in l.split()]
                for l in path.read_text().splitlines() if l and l[0] != "#"]
        start = float(path.parent.name)
        rows = {t: r for t, r in rows.items() if t <= start}
        rows.update((r[0], r) for r in part)
    return [rows[t] for t in sorted(rows)]


def field(time, name, n):
    txt = Path(time, name).read_text()
    body = txt[txt.index("internalField"):]
    if body.split()[1] == "uniform":
        return [float(body.split()[2].rstrip(";"))] * n
    return [float(v) for v in re.search(r"\(\s*([^()]*)\)", body).group(1).split()]


def vector_z(time, name, n):
    txt = Path(time, name).read_text()
    body = txt[txt.index("internalField"):txt.index("boundaryField")]
    if body.split()[1] == "uniform":
        return [float(re.search(r"\(\S+ \S+ (\S+)\)", body).group(1))] * n
    return [float(z) for z in re.findall(r"\(\S+ \S+ (\S+)\)", body)]


def withdrawal():
    txt = Path("constant/pyrolysisProperties").read_text()
    return float(re.search(r"withdrawalVelocity\s+([\d.e+-]+)", txt).group(1))


def top_speeds(t, nx, n, w):
    """Downward speed at each column's top face, from the cell Us."""
    Usz = vector_z(t, "Us", n)
    u = [w] * nx
    for c in range(n):
        u[c % nx] = -2 * Usz[c] - u[c % nx]
    return u


def elements():
    """C, H, O mass fractions of every gas and solid species."""
    e = {s: case.mass_fractions(s) for s in case.atoms}
    e.update(N2=[0, 0, 0], O2=[0, 0, 1], moisture=e["H2O"])
    rhs = re.search(r"^    wood = (.+)$",
                    Path("constant/chemistryProperties").read_text(), re.M).group(1)
    y = [t.split() for t in rhs.split(" + ")]
    e["wood"] = [sum(float(c) * e[s][i] for c, s in y) for i in range(3)]
    return e


def fed_totals(log):
    """[(time, kg fed so far)] from the solver log's "solid feed:" lines."""
    out, t, before = [(0.0, 0.0)], 0.0, 0.0
    for line in Path(log).read_text(errors="replace").splitlines():
        if line.startswith("Time = "):
            t = float(line.split()[2])
        elif line.startswith("solid feed:"):
            m = before + float(re.search(r"run totals (\S+) kg", line).group(1))
            if m < out[-1][1]:   # a resumed solver counts from zero again
                m, before = m - before + out[-1][1], out[-1][1]
            out.append((t, m))
    return out


def fed_between(log, t0, t1):
    rows = fed_totals(log)
    at = lambda t: max((m for tt, m in rows if tt <= t + 1e-9), default=0.0)
    return at(t1) - at(t0)


def main():
    args = sys.argv[1:]
    log = None
    if args[:1] == ["--log"]:
        log, args = args[1], args[2:]
    window = float(args[0]) if args else 2.0
    rows = table("outletGas")
    end = rows[-1][0]
    last = [r for r in rows if r[0] > end - window]
    flow = [sum(r[i + 1] for r in last) / len(last) for i in range(len(GASES))]
    mol = {s: f / MOLAR[s] for s, f in zip(GASES, flow)}
    dry = sum(v for s, v in mol.items() if s not in ("H2O", "tar"))
    print("time %g s, mean of the last %g s" % (end, window))
    print("dry gas, mol %: " + "  ".join(
        "%s %.2f" % (s, 100 * mol[s] / dry) for s in GASES if s not in ("H2O", "tar")))
    wet = sum(mol.values())
    print("of the wet gas, mol %%: H2O %.2f  tar %.2f"
          % (100 * mol["H2O"] / wet, 100 * mol["tar"] / wet))

    times = sorted((p for p in Path(".").iterdir()
                    if re.fullmatch(r"\d+(\.\d+)?", p.name) and float(p.name) > 0),
                   key=lambda p: float(p.name))
    if len(times) < 2:
        return
    mesh = Path("system/blockMeshDict").read_text()
    blocks = [list(map(int, b)) for b in re.findall(r"\) \((\d+) 1 (\d+)\)", mesh)]
    nx, n = blocks[0][0], sum(a * b for a, b in blocks)
    dx = case.width / nx
    vol = dx * dx * case.depth
    el = elements()
    w = 0.0 if log else withdrawal()   # the grate holds the solid

    def held(t):
        Y = {s: field(t, s, n) for s in GASES}
        T, Ts, p, por = (field(t, f, n) for f in ("T", "Ts", "p", "porosityF"))
        S = {s: field(t, "Y" + s, n) for s in SOLIDS}
        gas, solid, out = [0.0] * 3, [0.0] * 3, [0.0] * 3
        for c in range(n):
            rho = p[c] / (R * T[c] * sum(Y[s][c] / MOLAR[s] for s in GASES))
            spec = sum(S[s][c] / case.rho[s] for s in SOLIDS)
            bulk = (1 - por[c]) / spec if spec > 0 else 0.0
            for i in range(3):
                gas[i] += vol * por[c] * rho * sum(Y[s][c] * el[s][i] for s in GASES)
                m = bulk * sum(S[s][c] * el[s][i] for s in SOLIDS)
                solid[i] += vol * m
                if c < nx:
                    out[i] += dx * case.depth * w * m
        top = sum(top_speeds(t, nx, n, w)) * dx * case.depth
        return gas, solid, out, max(T), max(Ts), top

    t0, t1 = float(times[0].name), float(times[-1].name)
    t = [float(p.name) for p in times]
    state = [held(p) for p in times]
    a, b = state[0], state[-1]
    # Solid out of the bottom: trapezoids between the written times.
    solid_out = [sum(0.5 * (u[2][i] + v[2][i]) * (tv - tu) for u, v, tu, tv
                     in zip(state, state[1:], t, t[1:])) for i in range(3)]
    sel = [r for r in rows if t0 - 1e-9 < r[0] <= t1 + 1e-9]
    out = [sum(v[i + 1] * (v[0] - u[0]) for u, v in zip(sel, sel[1:]))
           for i in range(len(GASES))]
    o2 = float(re.search(r"massFlowRate\s+constant\s+([\d.e+-]+)",
                         Path("0/U").read_text()).group(1)) * (t1 - t0)
    # Fresh solid in at the top: trapezoids of the top-face volume flow.
    top_in = sum(0.5 * (u[5] + v[5]) * (tv - tu)
                 for u, v, tu, tv in zip(state, state[1:], t, t[1:]))
    wood, water = (m * top_in for m in case.fresh_bulk())
    if log:   # solidFeed: wet wood at the fresh bed's composition (setupCase)
        fed = fed_between(log, t0, t1)
        w0, m0 = case.fresh_bulk()
        wood, water = fed * w0 / (w0 + m0), fed * m0 / (w0 + m0)
    print("max T %.0f -> %.0f K, max Ts %.0f -> %.0f K (%g -> %g s)"
          % (a[3], b[3], a[4], b[4], t0, t1))
    for i, e in enumerate("CHO"):
        fed = wood * el["wood"][i] + water * el["moisture"][i]
        left = solid_out[i]
        gas_out = sum(f * el[s][i] for f, s in zip(out, GASES))
        oxidant = o2 if e == "O" else 0.0
        res = fed + oxidant - left - gas_out - (b[0][i] - a[0][i]) - (b[1][i] - a[1][i])
        released = fed - left - (b[1][i] - a[1][i])
        print("%s residual %.2e of released + inflow (%.3e kg)"
              % (e, res / (released + oxidant), released + oxidant))


if __name__ == "__main__":
    main()
