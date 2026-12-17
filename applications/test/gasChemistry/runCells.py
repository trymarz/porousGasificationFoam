#!/usr/bin/env python3
"""Run the one-cell tests in porousGasificationFoam; see README.md.

Run inside `pgf shell --`. Writes <out>/cells/<label>/<set>/<mixture>_<T0>/
(history in hist.npz) and <out>/cells/<label>/<set>/summary.json.
"""
import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import time
from multiprocessing import Pool

import numpy as np

import gasSets as gs

BASE = (pathlib.Path(__file__).resolve().parents[3]
        / "tutorials/cases/canonical/flameEquilibrium/base")


def edit(path, pattern, text):
    new, n = re.subn(pattern, lambda _: text, path.read_text())
    if not n:
        raise SystemExit(f"{path}: no match for {pattern}")
    path.write_text(new)


def uniform(path, value):
    edit(path, r"internalField\s+uniform [^;]+;", f"internalField   uniform {value!r};")


def build(d, o, name, mix, T):
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(BASE, d)
    (d / "0.orig").rename(d / "0")
    mass = {s: n*gs.W[s] for s, n in gs.MIXTURES[mix].items()}
    total = sum(mass.values())
    for s in gs.SPECIES:
        f = d / "0" / s
        if not f.exists():
            f.write_text(re.sub(r"object\s+CO;", f"object      {s};",
                                (d / "0/CO").read_text()))
        uniform(f, mass.get(s, 0)/total)
    uniform(d / "0/T", float(T))
    uniform(d / "0/Ts", float(T))
    uniform(d / "0/p", gs.P0)
    for key, value in (("endTime", o.end), ("deltaT", o.dt), ("writeInterval", o.end)):
        edit(d / "system/controlDict", rf"\n{key} .*", f"\n{key}  {value};")
    edit(d / "system/regressionFunctions", r"fields .*",
         "fields (%s T rho p);" % " ".join(gs.SPECIES))
    chem = d / "constant/chemistryProperties"
    edit(chem, r"odeCoeffs\s*\{\s*solver\s+seulex;",
         f"odeCoeffs\n{{\n    solver      {o.ode};\n    relTol      {o.rel};\n"
         f"    absTol      {o.abs};")
    edit(chem, r"initialChemicalTimeStep.*", "initialChemicalTimeStep 1e-7;")
    if o.euler:
        edit(chem, r"solver\s+ode;", "solver            EulerImplicit;")
        with chem.open("a") as f:
            f.write("EulerImplicitCoeffs { cTauChem 0.05; equilibriumRateLimiter off; }\n")
    if o.method:
        edit(chem, r"chemistryType\s*\{", f"chemistryType\n{{\n    method            {o.method};")
    (d / "constant/reactions").write_text(gs.foam_reactions(name))


def history(d):
    lines = (d / "postProcessing/regressionGasState/0/volFieldValue.dat"
             ).read_text().splitlines()
    head = [l for l in lines if l[:1] == "#"][-1].lstrip("#").split()
    head = [re.sub(r"volAverage\((\w+)\)", r"\1", h) for h in head]
    rows = [l.split() for l in lines if l[:1] != "#"]
    data = np.array([[float(v) for v in r] for r in rows if len(r) == len(head)])
    if not data.size:
        raise ValueError("crashed in the first step")
    return dict(zip(head, data.T))


def run(job):
    o, name, mix, T = job
    d = pathlib.Path(o.out, "cells", o.label, name, f"{mix}_{T}")
    build(d, o, name, mix, T)
    env = dict(os.environ)
    if o.lib:
        env["LD_LIBRARY_PATH"] = o.lib + ":" + env["LD_LIBRARY_PATH"]
    with (d / "log").open("w") as log:
        rc = subprocess.run(["blockMesh"], cwd=d, env=env, stdout=log).returncode
        start = time.time()
        if rc == 0:
            try:
                rc = subprocess.run(["porousGasificationFoam"], cwd=d, env=env, stdout=log,
                                    stderr=subprocess.STDOUT, timeout=o.timeout).returncode
            except subprocess.TimeoutExpired:
                rc = "stalled"
    tail = (d / "log").read_bytes()[-50000:]   # a full log is 5 to 30 MB
    (d / "log").write_bytes(tail)
    r = dict(mix=mix, T0=T, rc=rc, wall=round(time.time() - start, 1))
    try:
        h = history(d)
    except (OSError, ValueError, IndexError):
        return r
    np.savez(d / "hist.npz", **h)
    el = [sum(h[s][[0, -1]]/gs.W[s]*gs.CHO[s][i] for s in gs.SPECIES) for i in range(3)]
    first = {s: n*1.0 for s, n in gs.MIXTURES[mix].items()}
    M = sum(n*gs.W[s] for s, n in first.items())
    fed = [sum(n*gs.CHO[s][i] for s, n in first.items())/M for i in range(3)]
    r.update(t=h["Time"][-1], T=h["T"][-1], Tmax=h["T"].max(),
             CHO=[float(e[1]/f - 1) if f else 0 for e, f in zip(el, fed)])
    return r


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sets", nargs="+", choices=list(gs.SETS), metavar="set")
    p.add_argument("--out", required=True, help="directory outside the checkout")
    p.add_argument("--label", default="stock", help="name of this variant")
    p.add_argument("--lib", help="directory put first on LD_LIBRARY_PATH")
    p.add_argument("--dt", type=float, default=1e-3)
    p.add_argument("--end", type=float, default=1)
    p.add_argument("--ode", default="seulex")
    p.add_argument("--euler", action="store_true", help="EulerImplicit, not an ODE solver")
    p.add_argument("--method", help="chemistryType method, e.g. fullJacobian (issue 470)")
    p.add_argument("--rel", type=float, default=1e-4)
    p.add_argument("--abs", type=float, default=1e-10)
    p.add_argument("--timeout", type=float, default=90)
    p.add_argument("-j", type=int, default=4)
    o = p.parse_args()
    for name in o.sets:
        jobs = [(o, name, m, T) for m in gs.MIXTURES for T in gs.T0]
        with Pool(o.j) as pool:
            res = pool.map(run, jobs, chunksize=1)
        pathlib.Path(o.out, "cells", o.label, name, "summary.json").write_text(
            json.dumps(res, indent=1) + "\n")
        bad = [f"{r['mix']}_{r['T0']}" for r in res if r["rc"] != 0]
        print(f"{o.label} {name}: {len(bad)} of {len(res)} failed", *bad)


if __name__ == "__main__":
    main()
