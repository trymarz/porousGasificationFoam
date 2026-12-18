#!/bin/bash
# DEM_common/bedFeed.py (#490) without Yade: flagged spheres join the pool;
# spares refill the lowest column below the fill level; an empty pool with a
# low column stops the run.

. "$(dirname "${BASH_SOURCE[0]}")/toolingLib.sh"

out="$(python3 -I -B - "$PGF_ROOT/tutorials/cases/DEM_common" <<'PY' 2>&1
import sys
sys.path.insert(0, sys.argv[1])
import bedFeed as bf
S, r, X = bf.Sphere, 0.004, (-0.012, 0.012)
# Two rows of three spheres on a floor at z = 0, x in [-0.012, 0.012]; top 0.016.
bed = [S(i, -0.008 + 0.008 * (i % 3), r + 2 * r * (i // 3), r) for i in range(6)]
p, short = bf.refill(bed, [10, 11, 12], X, r, 0.016, 0.0)
print("full", sorted(p), short)
p, short = bf.refill(bed, [10, 11, 12], X, r, 0.02, 0.0)
print("low", {k: (round(x, 4), round(z, 4)) for k, (x, z) in p.items()}, short)
p, short = bf.refill(bed, [10], X, r, 0.03, 0.0)
print("short", sorted(p), short)
f = bf.BedFeed(range(6), [10, 11], r, X, 0.016, 0.1)
gone, placed = f.step(bed, [3, 4, 5, 99])   # the whole top row
print("step", gone, sorted(placed), sorted(f.pool), sorted(f.active))
g = bf.BedFeed(range(6), [], r, X, 0.03, 0.1)
try:
    g.step(bed, []); print("pool no error")
except RuntimeError as e:
    print("pool", str(e).split(":")[0])
PY
)"
echo "$out" | sed 's/^/    /'
check "a bed at the level takes no spares" grep -qx "full \[\] False" <<<"$out"
check "spares sit side by side on the top row, lowest column first" \
    grep -qx "low {10: (-0.008, 0.0202), 11: (0.008, 0.0202)} False" <<<"$out"
check "a pool too small for the gap reports short" grep -qx "short \[10\] True" <<<"$out"
check "flagged spheres are parked, two spares refill the row, unknown ids are ignored" \
    grep -qx "step \[3, 4, 5\] \[10, 11\] \[3, 4, 5\] \[0, 1, 2, 10, 11\]" <<<"$out"
check "an empty pool with a low column stops, by name" \
    grep -qx "pool pool of spare spheres empty with a column below the level 0.03 m" <<<"$out"
finish
