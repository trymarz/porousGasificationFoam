#!/usr/bin/env python3
"""Check columnSolidVelocity (#494) on one column with no chemistry.

The bed starts loose (porosity 0.95) and is fed at the inlet at porosity 0.8,
whose fraction is the packing target, 0.99 of the cap: particle volume and
maxApparentVolumeFraction with limitApparentVolume on, skeletal volume and
maxSkeletalVolumeFraction with off (../columnSolidVelocitySkeletal). Per step, the change of what the domain holds must equal what crossed the inlet
and the outlet. At the end the column must be packed, withdrawn at
withdrawalVelocity A bulk, and fed as fast as it is withdrawn. The solid flux
limiter must never have acted.
"""
import glob
import os
import re
import sys

CASE = os.path.dirname(os.path.abspath(__file__))
REL_TOL = 1e-9
SPECIES = ("Yrubberwoodm", "Ycharm", "Yashm")
RHO = dict(char=1050.0, ash=3000.0)
RHO_APP = dict(char=409.5, ash=3000.0)
Y_FEED = dict(char=0.9, ash=0.1)
POR_FEED = 0.8
TARGET_OF_CAP = 0.99             # packingTargetFractionOfCap, left at its default
W, AREA = 0.01, 0.01 * 0.001     # withdrawalVelocity [m/s], face area [m2]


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


def internal_values(time, field):
    body = open(os.path.join(CASE, time, field)).read().split("internalField", 1)[1]
    m = re.search(r"uniform\s+(\S+);", body.split(";", 1)[0] + ";")
    if m:
        return [float(m.group(1))]
    return [float(x) for x in body.split("(", 1)[1].split(")", 1)[0].split()]


def main():
    inv = column_sums(*read_dat("solidInventory"), "volIntegrate")
    out = column_sums(*read_dat("solidOutflow"), "weightedSum")
    inn = column_sums(*read_dat("solidInflow"), "weightedSum")
    times = sorted(inv)
    t0 = times[0]
    crossed = [0.0, 0.0]
    worst = [0.0, 0.0]
    for prev, t in zip(times, times[1:]):
        for k in range(2):
            # Step n's inlet flow: its own flux with the fixed inlet values,
            # as written at step n. Its outlet flow: the constant withdrawal
            # flux with the cell values the step started from, written at n-1.
            crossed[k] += (t - prev) * (inn[t][k] + out[prev][k])
            scale = max(abs(inv[t][k]), abs(inv[t0][k]))
            worst[k] = max(worst[k], abs(inv[t][k] - inv[t0][k] + crossed[k]) / scale)

    ok = True
    for name, w in zip(("mass", "enthalpy"), worst):
        good = w <= REL_TOL
        ok &= good
        print("[%s] %s balance: worst |held - held0 + net out| / held = %.3g (limit %g)"
              % ("OK" if good else "FAIL", name, w, REL_TOL))

    rho_mix = 1.0 / sum(Y_FEED[s] / RHO[s] for s in Y_FEED)
    bulk = (1.0 - POR_FEED) * rho_mix
    props = open(os.path.join(CASE, "constant", "pyrolysisProperties")).read()
    get = lambda key: re.search(r"^\s*%s\s+([^;\s]+);" % key, props, re.M).group(1)
    apparent = get("limitApparentVolume") == "on"
    key = "maxApparentVolumeFraction" if apparent else "maxSkeletalVolumeFraction"
    cap = float(get(key))
    pack = sum(bulk * Y_FEED[s] / (RHO_APP if apparent else RHO)[s] for s in Y_FEED)
    good = abs(TARGET_OF_CAP * cap - pack) <= 1e-5 * pack
    ok &= good
    print("[%s] feed: bulk %.9g kg/m3, volume fraction %.6g; target %.6g = %g * %s"
          % ("OK" if good else "FAIL", bulk, pack, TARGET_OF_CAP * cap, TARGET_OF_CAP, key))

    last = "%g" % times[-1]
    por = internal_values(last, "porosityF")
    packed = max(abs(p - POR_FEED) for p in por) <= 1e-4
    ok &= packed
    print("[%s] packed at t = %s: porosity %.6g..%.6g (feed %g)"
          % ("OK" if packed else "FAIL", last, min(por), max(por), POR_FEED))

    expect = W * AREA * bulk
    rate_out, rate_in = out[times[-2]][0], -inn[times[-2]][0]
    good = abs(rate_out - expect) <= 1e-4 * expect and abs(rate_in - expect) <= 1e-4 * expect
    ok &= good
    print("[%s] withdrawn %.9g kg/s, fed %.9g kg/s, expected w A bulk = %.9g kg/s"
          % ("OK" if good else "FAIL", rate_out, rate_in, expect))

    log = open(os.path.join(CASE, "log.porousGasificationFoam")).read()
    limited = log.count("solid flux limiter: faces limited")
    ok &= limited == 0
    print("[%s] solid flux limiter acted in %d steps (expected 0)"
          % ("OK" if limited == 0 else "FAIL", limited))

    print("[COLUMNUS] %s" % ("OK" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
