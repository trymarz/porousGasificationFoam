#!/usr/bin/env python3
"""Fields for a packed box with a random solid velocity and traces of moisture,
some of them negative by round-off, as chemistry leaves them.

    python3 writeFields.py SEED
"""
import random
import re
import sys
from pathlib import Path

NX, NY, CAP = 20, 20, 0.7           # maxApparentVolumeFraction 0.7, rhoApparent = rho
rnd = random.Random(int(sys.argv[1]))
n = NX*NY
alpha = [CAP*rnd.choice([1, 1, 1, 0.999, 0.98]) for _ in range(n)]
trace = [rnd.choice([0, 0, 1e-6, 1e-20, 1e-64, -1e-20, -1e-18, -1e-22]) for _ in range(n)]
speed = [(rnd.uniform(-0.06, 0.06), rnd.uniform(-0.2, 0)) for _ in range(n)]


def write(name, kind, values):
    path = Path("0")/name
    text = path.read_text()
    field = "internalField nonuniform List<%s>\n%d\n(\n%s\n);" % (kind, n, "\n".join(values))
    path.write_text(re.sub(r"internalField[^;]*;", lambda m: field, text, count=1))


porosity = [repr(1 - a) for a in alpha]
write("porosityF", "scalar", porosity)
write("porosityF0", "scalar", porosity)
write("Ymoisture", "scalar", ["%.17g" % t for t in trace])
write("Us", "vector", ["(%.17g %.17g 0)" % s for s in speed])
