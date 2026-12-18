#!/bin/bash
# DEM_common/bedFeed.py (#490) without Yade: the grate takes spheres resting on
# it, lowest first, within its quota; spent spheres return to the lowest column
# on top; a bed whose top falls below the level stops the run.

. "$(dirname "${BASH_SOURCE[0]}")/toolingLib.sh"

out="$(python3 -I -B - "$PGF_ROOT/tutorials/cases/DEM_common" <<'PY' 2>&1
import math, sys
sys.path.insert(0, sys.argv[1])
import bedFeed as bf
S, r = bf.Sphere, 0.004
# Two rows of three spheres on a grate at z = 0, x in [-0.012, 0.012].
bed = [S(i, -0.008 + 0.008 * (i % 3), r + 2 * r * (i // 3), r) for i in range(6)]
v = bf.size(r, "volume")
ids, used = bf.discharge(bed, 0.0, r, 2.5 * v, "volume")
print("discharge", ids, round(used / v, 6))
print("offGrate", bf.discharge(bed, 0.0, r, 10 * v, "volume")[0])
print("area", round(bf.size(r, "area") / (math.pi * r * r), 6))
where = bf.placements(bed[:5], 2, (-0.012, 0.012), r)
print("place", [(round(x, 4), round(z, 4)) for x, z in where])
f = bf.BedFeed(range(6), r, (-0.012, 0.012), 0.0, v / 0.1, 0.0, 0.1)
bed[4].r = 5e-5                         # burnt below rMin
moves = f.step(bed)
print("step", sorted(moves), f.returned, round(f.owed / v, 6))
g = bf.BedFeed(range(6), r, (-0.012, 0.012), 0.0, 0.0, 1.0, 0.1)
try:
    g.step(bed); print("level no error")
except RuntimeError as e:
    print("level", str(e).split(":")[0])
try:
    bf.BedFeed([], r, (0, 1), 0, 0, 0, 1, measure="mass"); print("measure no error")
except ValueError as e:
    print("measure", e)
PY
)"
echo "$out" | sed 's/^/    /'
check "grate takes the two lowest on it within 2.5 bodies' quota" grep -qx "discharge \[0, 1\] 2.0" <<<"$out"
check "spheres above the grate's reach stay" grep -qx "offGrate \[0, 1, 2\]" <<<"$out"
check "area measure is pi r^2" grep -qx "area 1.0" <<<"$out"
check "two returns sit side by side on the top row, clear of the walls" \
    grep -qx "place \[(-0.008, 0.0202), (0.008, 0.0202)\]" <<<"$out"
check "one grate body and the burnt body return; no quota left" grep -qx "step \[0, 4\] 2 0.0" <<<"$out"
check "a top below the level stops, by name" grep -qx "level scaffold top 0.016 m fell below the level 1 m" <<<"$out"
check "an unknown measure is refused at construction" grep -q "^measure measure 'mass'" <<<"$out"
finish
