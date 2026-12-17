#!/usr/bin/env python3
"""Fit A and Ta of the `fitted` set to the detailed mechanism; see README.md.

Needs `reference.py detail` first. Each step is fitted to the time of half the
temperature change of its own mixtures, with whole orders and no PGF run.
"""
import os
import pathlib
import signal
from multiprocessing import Pool

import numpy as np
from scipy.optimize import least_squares

import gasSets as gs
import reference

REFS = pathlib.Path(os.environ["GASCHEM_OUT"], "refs")


def half_time(t, T, T0):
    change = T[-1] - T0
    if abs(change) < 20:              # slower than the 1 s window
        return 20/max(abs(change), 1)
    f = (T - T0)/change
    k = int(np.argmax(f >= .5))
    return t[0] if k == 0 else float(np.exp(np.interp(.5, f[k-1:k+1], np.log(t[k-1:k+1]))))


def detailed(mix, T):
    r = np.load(REFS / f"detail_{mix}_{T}.npz")
    return half_time(r["t"], r["T"], T)


def stop(*_):
    raise TimeoutError


def model(job):
    steps, mix, T = job
    gs.SETS["trial"] = steps
    signal.signal(signal.SIGALRM, stop)
    signal.alarm(30)
    try:
        h, _ = reference.GlobalSet("trial").solve(mix, T)
        return half_time(reference.TIMES[:len(h)], h, T)
    except (TimeoutError, RuntimeError, ValueError, FloatingPointError):
        return np.nan                 # counted as a factor 1000 off
    finally:
        signal.alarm(0)


def fit(pool, equation, reversible, start, mixes, temps=gs.T0, others=()):
    cells = [(m, T) for m in mixes for T in temps]
    target = np.array([detailed(*c) for c in cells])

    def step(x):
        return (equation, reversible, 10**x[0], 0, x[1]*1e4)

    def miss(x):
        got = pool.map(model, [([step(x), *others], *c) for c in cells])
        return np.nan_to_num(np.log10(np.array(got)/target), nan=3)

    x = least_squares(miss, start, diff_step=1e-2, loss="soft_l1", max_nfev=25).x
    print(f"{equation}: A {10**x[0]:.3g}  Ta {x[1]*1e4:.0f}; time over detailed time:",
          "  ".join(f"{m} {T} {10**v:.2g}" for (m, T), v in zip(cells, miss(x))), flush=True)
    return step(x)


if __name__ == "__main__":
    with Pool(3) as pool:
        h2 = fit(pool, "2 H2 + O2 = 2 H2O", True, [12, 1.3], ["H2_lean", "H2_rich"])
        co = fit(pool, "2 CO + O2 = 2 CO2", True, [12, 1.5], ["CO_lean", "CO_rich"])
        sh = fit(pool, "CO + H2O = CO2 + H2", True, [9, 3], ["shift"], (1200, 1500, 2000))
        fit(pool, "CH4 + 0.5 O2^1 = CO + 2 H2", False, [11, 2.4], ["CH4_rich"],
            others=(h2, co, sh, gs.SMR))
