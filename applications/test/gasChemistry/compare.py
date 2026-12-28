#!/usr/bin/env python3
"""Compare the PGF cells with the references; see README.md.

compare.py SET... [--label NAME] [--plot]
"""
import argparse
import json
import os
import pathlib

import numpy as np

import gasSets as gs

OUT = pathlib.Path(os.environ.get("GASCHEM_OUT", "."))


def load(path):
    return np.load(path) if path.exists() else None


def heat_up(t, T, T0):
    """Time of half the final temperature change; None if it is under 20 K."""
    change = T[-1] - T0
    return None if abs(change) < 20 else float(t[np.argmax((T - T0)/change >= 0.5)])


def entry(t, T, T0):
    h = heat_up(t, T, T0)
    return f"{T[-1]:.0f} K, {h:.0e} s" if h else f"{T[-1]:.0f} K, -"


def table(name, label):
    cells = OUT / "cells" / label / name
    res = {(r["mix"], r["T0"]): r for r in json.loads((cells / "summary.json").read_text())}
    print(f"\n{name} ({label}): end temperature, time of half the temperature change")
    print("%-14s%20s%20s%20s%9s" % ("cell", "PGF", "same set", "detailed", "end dT"))
    worst = 0
    for (mix, T0), r in res.items():
        p = load(cells / f"{mix}_{T0}/hist.npz")
        s, d = (load(OUT / "refs" / f"{k}_{mix}_{T0}.npz") for k in (name, "detail"))
        pgf = entry(p["Time"], p["T"], T0) if r["rc"] == 0 else f"failed ({r['rc']})"
        diff = p["T"][-1] - s["T"][-1] if r["rc"] == 0 and s is not None else None
        worst = max(worst, abs(diff or 0))
        print("%-14s%20s%20s%20s%9s" % (
            f"{mix} {T0}", pgf, *("--" if x is None else entry(x["t"], x["T"], T0)
                                  for x in (s, d)),
            "--" if diff is None else f"{diff:+.2f}"))
    ok = [r for r in res.values() if r["rc"] == 0]
    print(f"failed {len(res) - len(ok)} of {len(res)}; largest end difference from the same "
          f"set {worst:.2f} K; largest C/H/O error "
          f"{max((abs(e) for r in ok for e in r['CHO']), default=0):.1e}")


TITLES = dict(CO_lean="CO + much O2", CO_rich="CO + little O2", H2_lean="H2 + much O2",
              H2_rich="H2 + little O2", CH4_rich="CH4 + little O2",
              tar_rich="tar + little O2", CH4_steam="CH4 + steam, no O2",
              tar_steam="tar + steam, no O2", shift="CO + steam, no O2",
              producer="producer gas + O2", pyro="pyrolysis gas with tar + O2")
NAMES = dict(present="old set", fitted="fitted set")  # as doc/gas-reaction-check.md calls them


def plot(sets, label, T0=1200):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 13, "axes.titlesize": 14})
    fig, axes = plt.subplots(4, 3, figsize=(11, 11.5), constrained_layout=True)
    colours = ("#2a78d6", "#eb6834", "#1baf7a", "#4a3aa7")
    for ax, mix in zip(axes.flat, gs.MIXTURES):
        d = load(OUT / "refs" / f"detail_{mix}_{T0}.npz")
        if d is not None:
            ax.plot(d["t"], d["T"], color="0.2", lw=2, label="detailed chemistry")
        for name, c in zip(sets, colours):
            shown = NAMES.get(name, name)
            s = load(OUT / "refs" / f"{name}_{mix}_{T0}.npz")
            p = load(OUT / "cells" / label / name / f"{mix}_{T0}/hist.npz")
            if s is not None:
                ax.plot(s["t"], s["T"], color=c, lw=1.6, label=f"{shown}, reference")
            if p is not None:
                k = np.unique(np.geomspace(1, len(p["T"]), 14).astype(int)) - 1
                ax.plot(p["Time"][k], p["T"][k], "o", ms=5, mfc="white", color=c,
                        label=f"{shown}, PGF")
        ax.set_xscale("log")
        ax.set_xlim(1e-6, 1)
        ax.set_xticks([10.0**n for n in range(-6, 1)],
                      ["1 µs", "", "", "1 ms", "", "", "1 s"])
        ax.minorticks_off()
        low, high = ax.get_ylim()
        if high - low < 100:              # do not magnify a change of a few K
            ax.set_ylim(T0 - 50, T0 + 50)
        ax.set_title(TITLES[mix])
        ax.grid(alpha=.25)
    fig.supxlabel("time in the simulation (log scale: each mark is ten times the one before)")
    fig.supylabel("gas temperature, K")
    handles, names = axes[0, 0].get_legend_handles_labels()
    for ax in axes.flat[len(gs.MIXTURES):]:
        ax.axis("off")
    axes[-1, -1].legend(handles, names, loc="center", frameon=False, fontsize=13)
    path = OUT / f"cells_{label}_{'_'.join(sets)}_{T0}K.png"
    fig.savefig(path, dpi=150)
    print("wrote", path)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sets", nargs="+", choices=list(gs.SETS), metavar="set")
    p.add_argument("--label", default="stock")
    p.add_argument("--plot", action="store_true")
    o = p.parse_args()
    for name in o.sets:
        table(name, o.label)
    if o.plot:
        plot(o.sets, o.label)


if __name__ == "__main__":
    main()
