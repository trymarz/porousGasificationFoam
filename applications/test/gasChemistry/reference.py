#!/usr/bin/env python3
"""Reference histories for the one-cell tests; see README.md.

reference.py detail SET...   writes <out>/refs/<set>_<mixture>_<T0>.npz (t, T, X)
"""
import os
import pathlib
import re
import signal
import sys
import warnings
from multiprocessing import Pool

import cantera as ct
import numpy as np
from scipy.integrate import solve_ivp

import gasSets as gs

THERMO = (pathlib.Path(__file__).resolve().parents[3] / "tutorials/cases/canonical"
          / "flameEquilibrium/base/constant/thermo.compressibleGas")
TIMES = np.unique(np.concatenate([np.geomspace(1e-8, 1e-3, 120),
                                  np.arange(1, 1001)*1e-3]))
LIMIT = 40  # s per case
SP = gs.SPECIES


def foam_gas():
    """Cantera ideal gas with the JANAF coefficients of the case."""
    text = re.sub(r"//[^\n]*", "", THERMO.read_text())
    out = []
    for s in SP:
        block = re.search(r"(?ms)^" + s + r"\s*\{(.*?)^\}", text).group(1)

        def coeffs(key):
            return [float(c) for c in
                    re.search(key + r"\s*\(([^)]*)\)", block).group(1).split()]
        atoms = {e: n for e, n in zip("CHO", gs.CHO[s]) if n} or {"N": 2}
        sp = ct.Species(s, atoms)
        sp.thermo = ct.NasaPoly2(200, 6000, 1e5, [1000.0] + coeffs("highCpCoeffs")
                                 + coeffs("lowCpCoeffs"))
        out.append(sp)
    return ct.Solution(thermo="ideal-gas", species=out)


def side(text):
    out = []
    for term in text.split(" + "):
        n, s, order = re.fullmatch(r"([\d.]*)\s*([A-Za-z]\w*)(?:\^([\d.]+))?",
                                   term.strip()).groups()
        n = float(n) if n else 1.0
        out.append((SP.index(s), n, float(order) if order else n))
    return out


class GlobalSet:
    """dc/dt and dT/dt at constant volume, with OpenFOAM's kr = kf/Kc."""

    def __init__(self, name):
        self.gas = foam_gas()
        self.steps = [(*map(side, eq.split(" = ")), *rest)
                      for eq, *rest in gs.SETS[name]]
        self.nu = np.zeros((len(self.steps), len(SP)))
        for k, (lhs, rhs, *_) in enumerate(self.steps):
            for i, n, _ in lhs:
                self.nu[k, i] -= n
            for i, n, _ in rhs:
                self.nu[k, i] += n

    def rates(self, c, T):
        c = np.maximum(c, 0)
        self.gas.TP = T, 1e5
        g, c0 = self.gas.standard_gibbs_RT, 1e5/(ct.gas_constant*T)
        q = np.zeros(len(self.steps))
        for k, (lhs, rhs, reversible, A, beta, Ta) in enumerate(self.steps):
            kf = A*T**beta*np.exp(-Ta/T)
            q[k] = kf*np.prod([c[i]**o for i, _, o in lhs])
            if reversible:
                Kc = np.exp(-(self.nu[k] @ g))*c0**self.nu[k].sum()
                q[k] -= kf/Kc*np.prod([c[i]**o for i, _, o in rhs])
        return q @ self.nu

    def rhs(self, t, y):
        T = min(max(y[-1], 300), 6000)  # trial iterates only
        w = self.rates(y[:-1], T)
        self.gas.TP = T, 1e5
        R = ct.gas_constant
        u = (self.gas.standard_enthalpies_RT - 1)*R*T
        cv = (self.gas.standard_cp_R - 1)*R
        return np.append(w, -(u @ w)/(np.maximum(y[:-1], 0) @ cv))

    def solve(self, mix, T):
        x = np.array([gs.MIXTURES[mix].get(s, 0) for s in SP], float)
        y0 = np.append(x/x.sum()*gs.P0/(ct.gas_constant*T), T)

        def top(t, y):
            return 5990 - y[-1]
        top.terminal = True  # end of the JANAF range
        for method in ("Radau", "BDF"):
            r = solve_ivp(self.rhs, (0, TIMES[-1]), y0, method, rtol=1e-7, events=top,
                          atol=np.append(np.full(len(SP), 1e-13), 1e-5), t_eval=TIMES)
            X = r.y[:-1]/r.y[:-1].sum(0)
            if X.min() > -1e-5:       # Radau can drift below zero once O2 is gone
                return r.y[-1], X
        raise ArithmeticError("negative concentrations")


def detail(mix, T):
    if "tar" in gs.MIXTURES[mix]:
        g = ct.Solution("nDodecane_Reitz.yaml")
        g = ct.Solution(thermo="ideal-gas", kinetics="gas", species=g.species(),
                        reactions=g.reactions())
    else:
        g = ct.Solution("gri30.yaml")
    names = {n.upper(): n for n in g.species_names}
    ours = {s: names.get("A1" if s == "tar" else s) for s in SP}
    g.TPX = T, gs.P0, {ours[s]: n for s, n in gs.MIXTURES[mix].items()}
    reactor = ct.IdealGasReactor(g)
    net = ct.ReactorNet([reactor])
    net.rtol, net.atol = 1e-8, 1e-16
    hist, X = [], []
    for t in TIMES:
        net.advance(t)
        hist.append(reactor.T)
        mole = reactor.thermo.mole_fraction_dict()
        X.append([mole.get(ours[s], 0) for s in SP])
    return np.array(hist), np.array(X).T


def one(job):
    out, name, mix, T = job

    def stop(*_):
        raise TimeoutError
    signal.signal(signal.SIGALRM, stop)
    signal.alarm(LIMIT)
    try:
        hist, X = detail(mix, T) if name == "detail" else GlobalSet(name).solve(mix, T)
    except TimeoutError:
        return f"{name} {mix} {T}: skipped, not finished in {LIMIT} s"
    except ArithmeticError as e:
        return f"{name} {mix} {T}: skipped, {e}"
    finally:
        signal.alarm(0)
    np.savez(out / f"{name}_{mix}_{T}.npz", t=TIMES[:len(hist)], T=hist, X=X)
    return None


def main():
    if len(sys.argv) < 2 or "GASCHEM_OUT" not in os.environ:
        raise SystemExit(__doc__ + "\nSet GASCHEM_OUT to a directory outside the checkout.")
    warnings.filterwarnings("ignore")
    out = pathlib.Path(os.environ["GASCHEM_OUT"], "refs")
    out.mkdir(parents=True, exist_ok=True)
    jobs = [(out, s, m, T) for s in sys.argv[1:] for m in gs.MIXTURES for T in gs.T0]
    with Pool(4) as pool:
        for note in pool.imap_unordered(one, jobs, chunksize=1):
            if note:
                print(note)


if __name__ == "__main__":
    main()
