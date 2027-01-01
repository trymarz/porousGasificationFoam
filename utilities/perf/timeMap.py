"""Time map of benchmark runs (#511): a table and a stacked bar per label.

Usage: timeMap.py <benchRoot> [label ...] [--svg out.svg]
For each label, takes the repeat with the median wall time and splits
time.run() into stage groups from its profileSummary.py output.
"""
import glob
import os
import statistics
import sys

GROUPS = [
    ("gas transport", ["pgf::UEqn", "pgf::EEqn", "pgf::pEqn", "pgf::rhoEqn",
                       "pgf::turbulence", "pgf::YEqn",
                       "pgf::speciesAtStepEnd", "pgf::energyAtStepEnd"]),
    ("gas chemistry", ["pgf::YEqn::reaction"]),
    ("radiation", ["pgf::radiation"]),
    ("solid step", ["pgf::solidStep"]),
    ("DEM coupling", ["pgf::DEM::updateLambdaDot", "pgf::DEM::exchange",
                      "pgf::DEM::updateParticleFields"]),
    ("write", ["pgf::write"]),
    ("time-step control", ["pgf::deltaT"]),
]


def read(path):
    meta, rows = {}, []
    for line in open(path):
        f = line.rstrip("\n").split("\t")
        if len(f) == 2:
            meta[f[0]] = f[1]
        elif len(f) == 6 and f[0].isdigit():
            rows.append(dict(depth=int(f[0]), desc=f[1], calls=int(f[2]),
                             total=float(f[3]), self=float(f[4])))
    return meta, rows


def split(rows):
    tot = {r["desc"]: r["total"] for r in rows}
    run = max((r["total"] for r in rows if r["desc"].startswith("time.run()")),
              default=0.0)
    out = {}
    for name, keys in GROUPS:
        out[name] = sum(tot.get(k, 0.0) for k in keys)
    # YEqn's total holds the chemistry; count it once.
    out["gas transport"] -= tot.get("pgf::YEqn::reaction", 0.0)
    out["other"] = run - sum(out.values())
    return run, out


def main():
    args = sys.argv[1:]
    svg = None
    if "--svg" in args:
        i = args.index("--svg"); svg = args[i + 1]; del args[i:i + 2]
    root, labels = args[0], args[1:]
    if not labels:
        labels = sorted(os.path.basename(d) for d in glob.glob(os.path.join(root, "B*")))
    table = []
    for lab in labels:
        reps = []
        for m in sorted(glob.glob(os.path.join(root, lab, "meta-r*.txt"))):
            kv = dict(l.rstrip("\n").split("=", 1) for l in open(m) if "=" in l)
            r = kv["repeat"]
            if kv.get("rc") == "0":
                reps.append((float(kv["wall"]), r))
        if not reps:
            continue
        walls = [w for w, _ in reps]
        w_med, r_med = sorted(reps)[len(reps) // 2]
        meta, rows = read(os.path.join(root, lab, f"summary-r{r_med}.tsv"))
        run, groups = split(rows)
        table.append((lab, walls, meta, run, groups))

    names = [g for g, _ in GROUPS] + ["other"]
    print("| case | wall [s] (median, range) | steps | mean Δt [s] | wall/step [ms] | "
          + " | ".join(names) + " |")
    print("|---|---|---|---|---|" + "---|" * len(names))
    for lab, walls, meta, run, groups in table:
        steps = int(meta.get("steps", 0) or 0)
        wm = statistics.median(walls)
        per = 1e3 * run / steps if steps else float("nan")
        shares = " | ".join(f"{100 * groups[n] / run:.0f}%" if run else "-" for n in names)
        print(f"| {lab} | {wm:.1f} ({min(walls):.1f}–{max(walls):.1f}) | {steps} | "
              f"{meta.get('meanDeltaT', '-')} | {per:.2f} | {shares} |")

    if svg:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        colors = ["#4C78A8", "#9ECAE9", "#F58518", "#54A24B", "#B279A2",
                  "#E45756", "#72B7B2", "#BAB0AC"]
        fig, ax = plt.subplots(figsize=(7, 0.6 * len(table) + 1.6))
        y = list(range(len(table)))[::-1]
        left = [0.0] * len(table)
        for n, c in zip(names, colors):
            vals = [100 * t[4][n] / t[3] if t[3] else 0 for t in table]
            ax.barh(y, vals, left=left, color=c, label=n, height=0.6)
            left = [l + v for l, v in zip(left, vals)]
        ax.set_yticks(y, [t[0] for t in table])
        ax.set_xlim(0, 100)
        ax.set_xlabel("share of solver wall time [%]")
        ax.legend(ncol=4, fontsize=8, loc="upper center",
                  bbox_to_anchor=(0.5, -0.25), frameon=False)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        fig.tight_layout()
        fig.savefig(svg)


main()
