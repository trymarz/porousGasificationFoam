#!/usr/bin/env python3
"""Close the solid mass and enthalpy balances of the mesh feed (#465).

Per step: held in the domain = fed - left through the outlet. The outlet
flow in step n carries the face values the step started from, which the
function object wrote at step n-1. At the end the bed must be steady: every
cell at the feed's porosity and temperature, fed at the rate it leaves.
"""
import glob
import os
import re
import sys

CASE = os.path.dirname(os.path.abspath(__file__))
REL_TOL = 1e-9
SPECIES = ("Yrubberwoodm", "Ycharm", "Yashm")


def read_dat(name):
    path = sorted(glob.glob(os.path.join(CASE, "postProcessing", name, "*", "*.dat")))[-1]
    rows, header = [], None
    for line in open(path):
        if line.startswith("#"):
            header = line[1:].split()
            continue
        rows.append([float(x) for x in line.split()])
    return header, rows


def column_sums(header, rows, prefix):
    mass = [i for i, h in enumerate(header) if h.startswith(prefix) and any(s in h for s in SPECIES)]
    enth = [i for i, h in enumerate(header) if h == prefix + "(solidH)"]
    return {r[0]: (sum(r[i] for i in mass), r[enth[0]]) for r in rows}


def fed_totals():
    totals, t = {}, None
    for line in open(os.path.join(CASE, "log.porousGasificationFoam")):
        m = re.match(r"^Time = (\S+)", line)
        if m:
            t = float(m.group(1))
        m = re.search(r"run totals (\S+) kg, (\S+) J", line)
        if m and t is not None:
            totals[t] = (float(m.group(1)), float(m.group(2)))
    return totals


def internal_values(time, field):
    text = open(os.path.join(CASE, time, field)).read()
    body = text.split("internalField", 1)[1]
    m = re.search(r"uniform\s+(\S+);", body.split(";", 1)[0] + ";")
    if m:
        return [float(m.group(1))]
    inner = body.split("(", 1)[1].split(")", 1)[0]
    return [float(x) for x in inner.split()]


def main():
    inv = column_sums(*read_dat("solidInventory"), "volIntegrate")
    out = column_sums(*read_dat("solidOutflow"), "weightedSum")
    fed = fed_totals()
    times = sorted(inv)
    worst = [0.0, 0.0]
    outM = outH = 0.0
    fedM = fedH = 0.0
    prev = None
    for t in times:
        if prev is not None:
            dt = t - prev
            outM += dt * out[prev][0]
            outH += dt * out[prev][1]
        fedM, fedH = fed.get(t, (fedM, fedH))
        for k, (held, f, o) in enumerate(((inv[t][0], fedM, outM), (inv[t][1], fedH, outH))):
            if f > 0:
                worst[k] = max(worst[k], abs(held - f + o) / f)
        prev = t

    ok = True
    for name, w in zip(("mass", "enthalpy"), worst):
        good = w <= REL_TOL
        ok &= good
        print("[%s] %s balance: worst |held - fed + out| / fed = %.3g (limit %g)"
              % ("OK" if good else "FAIL", name, w, REL_TOL))

    last = "%g" % times[-1]
    por = internal_values(last, "porosityF")
    Ts = internal_values(last, "Ts")
    steady = max(abs(p - 0.6) for p in por) <= 1e-4 and max(abs(T - 400) for T in Ts) <= 1e-6
    ok &= steady
    print("[%s] steady bed at t = %s: porosity %.6g..%.6g (feed 0.6), Ts %.9g..%.9g K (feed 400)"
          % ("OK" if steady else "FAIL", last, min(por), max(por), min(Ts), max(Ts)))

    rate_in = (fed[times[-1]][0] - fed[times[-2]][0]) / (times[-1] - times[-2])
    rate_out = out[times[-2]][0]
    # The front's tail still leaves the outlet cell 6e-6 below the feed fraction.
    match = abs(rate_in - rate_out) <= 1e-4 * rate_out
    ok &= match
    print("[%s] feed rate %.9g kg/s, outflow %.9g kg/s"
          % ("OK" if match else "FAIL", rate_in, rate_out))

    print("[MESHFEED] %s" % ("OK" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
