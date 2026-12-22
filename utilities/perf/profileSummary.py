"""Summarise a profiled PGF run (#511): steps, mean deltaT, and the stage tree.

Usage: profileSummary.py <caseDir>
Reads the latest <time>/uniform/profiling (processor0 in a parallel run) and
postProcessing/benchTimeInfo. Prints TSV: key/value lines, then one row per
profiling trigger: depth, description, calls, total [s], self [s], share of run.
"""
import glob
import os
import re
import sys

case = sys.argv[1]


def as_time(path):
    try:
        return float(os.path.basename(path))
    except ValueError:
        return None


def latest_profiling(base):
    times = [d for d in glob.glob(os.path.join(base, "*"))
             if as_time(d) is not None
             and os.path.isfile(os.path.join(d, "uniform", "profiling"))]
    if not times:
        return None
    return os.path.join(max(times, key=as_time), "uniform", "profiling")


prof = latest_profiling(case)
for proc in sorted(glob.glob(os.path.join(case, "processor*"))):
    prof = prof or latest_profiling(proc)
    if prof:
        break

# timeInfo: one row per step (time, cpu, clock, cpu/step, clock/step)
rows = []
for f in sorted(glob.glob(os.path.join(case, "postProcessing", "benchTimeInfo",
                                       "*", "timeInfo.dat"))):
    for line in open(f):
        if line.startswith("#") or not line.strip():
            continue
        rows.append([float(x) for x in line.split()])
if rows:
    n = len(rows)
    span = rows[-1][0] - rows[0][0]
    print(f"steps\t{n}")
    print(f"simTime\t{rows[0][0]:g}..{rows[-1][0]:g}")
    print(f"meanDeltaT\t{span / max(n - 1, 1):.6g}")
    print(f"clockTotal\t{rows[-1][2]:.4g}")
    print(f"clockPerStepMean\t{rows[-1][2] / n:.6g}")
    # clockTime has 1 s resolution; cpu/step (column 4) is the per-step one.
    per = sorted(r[3] for r in rows[1:]) if len(rows[0]) > 3 else []
    if per:
        print(f"cpuPerStepMedian\t{per[len(per) // 2]:.6g}")

if not prof:
    print("profiling\tnone")
    sys.exit(0)
print(f"profiling\t{prof}")

text = open(prof).read()
trig = {}
for m in re.finditer(r"trigger\d+\s*\{([^}]*)\}", text):
    body = m.group(1)

    def get(key, conv=str, default=None):
        k = re.search(rf"\b{key}\s+([^;]+);", body)
        return conv(k.group(1).strip().strip('"')) if k else default

    tid = get("id", int)
    trig[tid] = dict(
        parent=get("parentId", int, tid),
        desc=get("description"),
        calls=get("calls", int, 0),
        total=get("totalTime", float, 0.0),
        child=get("childTime", float, 0.0),
    )

run_total = max((t["total"] for t in trig.values()
                 if t["desc"].startswith("time.run()")), default=0.0)


def depth(tid):
    d = 0
    while trig[tid]["parent"] != tid:
        tid = trig[tid]["parent"]
        d += 1
    return d


print("depth\tdescription\tcalls\ttotal_s\tself_s\tshare")
for tid in sorted(trig):
    t = trig[tid]
    share = t["total"] / run_total if run_total else 0.0
    print(f"{depth(tid)}\t{t['desc']}\t{t['calls']}\t{t['total']:.4g}"
          f"\t{t['total'] - t['child']:.4g}\t{share:.3f}")
