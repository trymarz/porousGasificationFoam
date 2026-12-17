#!/usr/bin/env python3
"""Fit A and Ta of the `fitted` set to the detailed mechanism; see README.md.

Each step is fitted to the time of half the temperature change of its own
mixtures, with whole orders and no PGF run. `producer` and `pyro` are not used.
"""
import signal
import warnings
from multiprocessing import Pool

import numpy as np
from scipy.optimize import least_squares

import gasSets as gs
import reference


def half_time(t, T, T0):
    """Time of half the temperature change; infinite if it stays below 20 K."""
    change = T[-1] - T0
    if abs(change) < 20:
        return np.inf
    f = (T - T0)/change
    k = int(np.argmax(f >= .5))
    return t[0] if k == 0 else float(np.exp(np.interp(.5, f[k-1:k+1], np.log(t[k-1:k+1]))))


def detailed(cell):
    mix, T = cell
    return half_time(reference.TIMES, reference.detail(mix, T)[0], T)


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
    except (TimeoutError, RuntimeError, ValueError, ArithmeticError):
        return np.nan                 # counted as a factor 1000 off
    finally:
        signal.alarm(0)


def fit(pool, equation, reversible, mixes, temps=gs.T0, others=()):
    cells = [(m, T) for m in mixes for T in temps]
    target = np.array(pool.map(detailed, cells))
    burns = np.isfinite(target)       # the rest must only stay unreacted

    def step(x):                      # x: log10 of the rate constant at 1500 K, Ta/1e4
        return (equation, reversible, 10**x[0]*np.exp(x[1]*1e4/1500), 0, x[1]*1e4)

    def ratio(x):
        return np.array(pool.map(model, [([step(x), *others], *c) for c in cells]))/target

    def miss(x):
        return np.nan_to_num(np.log10(ratio(x)[burns]), nan=3, posinf=3, neginf=-3)

    starts = []
    for Ta in np.arange(1, 10):       # the best of nine Ta, A matched to each
        x = [4, Ta]
        for _ in range(3):
            x[0] += np.median(miss(x))
        starts.append((np.abs(miss(x)).sum(), x))
    ends = [least_squares(miss, x, diff_step=1e-2, loss="soft_l1", max_nfev=15)
            for _, x in sorted(starts)[:2]]
    x = min(ends, key=lambda e: e.cost).x
    got = ratio(x)
    print(f"{equation}: A {step(x)[2]:.3g}  Ta {x[1]*1e4:.0f}; time over detailed time:",
          "  ".join(f"{m} {T} " + (f"{v:.2g}" if b else "unreacted" if np.isnan(v)
                                   else "REACTS TOO FAST")
                    for (m, T), v, b in zip(cells, got, burns)), flush=True)
    return step(x)


if __name__ == "__main__":
    warnings.filterwarnings("ignore")
    with Pool(3) as pool:
        h2 = fit(pool, "2 H2 + O2 = 2 H2O", True, ["H2_lean", "H2_rich"])
        co = fit(pool, "2 CO + O2 = 2 CO2", True, ["CO_lean", "CO_rich"])
        sh = fit(pool, "CO + H2O = CO2 + H2", True, ["shift"], (1200, 1500, 2000))
        oxygen = [h2, co, sh]
        oxygen.append(fit(pool, "CH4 + 0.5 O2^1 = CO + 2 H2", False,
                          ["CH4_rich"], others=(*oxygen, gs.SMR)))
        oxygen.append(fit(pool, "tar + 3 O2^1 = 6 CO + 3 H2", False,
                          ["tar_rich"], others=(*oxygen, gs.SMR)))
        hot = (1200, 1500, 1800, 2000, 2500)
        smr = fit(pool, "CH4 + H2O = CO + 3 H2", False, ["CH4_steam"], hot, oxygen)
        fit(pool, "tar + 6 H2O^1 = 6 CO + 9 H2", False, ["tar_steam"], hot,
            (*oxygen, smr))
