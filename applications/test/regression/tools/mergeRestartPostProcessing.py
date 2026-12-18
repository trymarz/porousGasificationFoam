#!/usr/bin/env python3
"""Fold a restarted run's function-object output into its first run's files.

A restarted solver writes postProcessing/<name>/<restartTime>/<file>.dat next
to postProcessing/<name>/<firstTime>/. This appends each later directory's
rows after its restart time, then removes that directory; rows the first file
holds past the restart time (a run killed after its last write) are dropped,
so the case's postProcessing reads as one uninterrupted run and compares
against a baseline (compareScalars.py). Used by MicroTGA-DEM_resume (#322).

Usage: mergeRestartPostProcessing.py <postProcessing dir>
Exits 1 with a message when a later file has no first-run counterpart.
"""

import os
import shutil
import sys


def _rows(lines):
    return [l for l in lines if l.strip() and not l.lstrip().startswith("#")]


def _time(row):
    return float(row.split()[0])


def mergeOne(foDir):
    """Merge the time directories of one function object; returns the number of rows appended."""
    times = []
    for name in os.listdir(foDir):
        try:
            times.append((float(name), name))
        except ValueError:
            pass
    times.sort()
    if len(times) < 2:
        return 0
    first = os.path.join(foDir, times[0][1])
    added = 0
    for restart, name in times[1:]:
        later = os.path.join(foDir, name)
        for f in sorted(os.listdir(later)):
            target = os.path.join(first, f)
            if not os.path.isfile(target):
                raise SystemExit(f"{os.path.join(later, f)}: no {target} to merge into")
            with open(target) as t:
                kept = [l for l in t.readlines() if not _rows([l]) or _time(l) <= restart]
            with open(os.path.join(later, f)) as l:
                new = [r for r in _rows(l.readlines()) if _time(r) > restart]
            with open(target, "w") as t:
                t.writelines(r if r.endswith("\n") else r + "\n" for r in kept + new)
            added += len(new)
        shutil.rmtree(later)
    return added


def main(argv):
    if len(argv) != 2 or not os.path.isdir(argv[1]):
        raise SystemExit("usage: mergeRestartPostProcessing.py <postProcessing dir>")
    total = 0
    for name in sorted(os.listdir(argv[1])):
        d = os.path.join(argv[1], name)
        if os.path.isdir(d):
            total += mergeOne(d)
    print(f"mergeRestartPostProcessing: appended {total} restarted row(s)")


if __name__ == "__main__":
    main(sys.argv)
