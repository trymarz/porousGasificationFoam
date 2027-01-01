"""Gas species and sensible heat (h) balance of the pulsed tube, summed over the steps (#524, #586)."""
import sys
from pathlib import Path

LIMIT = 1e-4  # of what was fed


def rows(name):
    f, = Path("postProcessing", name).glob("*/*.dat")
    return [[float(v) for v in l.split()] for l in f.read_text().splitlines() if l and l[0] != "#"]


held, out, inn = rows("held"), rows("out"), rows("in")
if not len(held) == len(out) == len(inn) > 100:
    sys.exit("[TUBE] FAIL: %d, %d and %d rows" % (len(held), len(out), len(inn)))
worst = 0.0
for i, name in enumerate(("N2", "O2", "heat"), 1):
    steps = [(b[0] - a[0], n) for n, (a, b) in enumerate(zip(held, held[1:]), 1)]
    fed = -sum(dt * inn[n][i] for dt, n in steps)
    lost = held[0][i] - held[-1][i] + fed - sum(dt * out[n][i] for dt, n in steps)
    worst = max(worst, abs(lost / fed))
    print("%-5s lost/fed %+.2e" % (name, lost / fed))
print("[TUBE] %s: largest %.1e, limit %.0e" % ("OK" if worst < LIMIT else "FAIL", worst, LIMIT))
sys.exit(worst >= LIMIT)
