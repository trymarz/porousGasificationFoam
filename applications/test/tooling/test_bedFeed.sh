#!/bin/bash
# DEM_common/bedFeed.py (#490) without Yade: flagged spheres join the pool;
# spares refill the lowest column below the fill level; an empty pool with a
# low column stops the run; parked bodies lie apart and a refilled one keeps the
# bed's blocked DOFs; parkBelow also parks spheres that shrank too far (#557).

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
worn = bed[:4] + [S(4, 0.0, 3 * r, 0.19 * r), S(5, 0.008, 3 * r, 0.21 * r)]
for share in (0.0, 0.2):
    k = bf.BedFeed(range(6), [10, 11], r, X, 0.008, 0.1, parkBelow=share)
    print("worn", share, k.step(worn, [3])[0], sorted(k.pool))
quarter = bf.disc_spots(0.05, r, lambda x, y, gap: x >= gap and y >= gap)
clear = min(min(x, y, 0.05 - (x * x + y * y) ** 0.5) for x, y in quarter) >= r
apart = min((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 for i, a in enumerate(quarter) for b in quarter[:i]) ** 0.5 >= 2 * r
print("disc", len(quarter), clear, apart)
floor3 = [S(i, x, r, r, y) for i, (x, y) in enumerate(quarter)]
f3 = bf.BedFeed(range(len(quarter)), range(100, 200), r, level=2 * r, period=0.1, spots=quarter)
gone, placed = f3.step(floor3[1:], [2])
print("3D", gone, sorted(p[:2] for p in placed.values()) == sorted([quarter[0], quarter[2]]), f3.step(floor3, [])[1])
try:
    bf.BedFeed([], [], r, level=0.1, period=0.1); print("no error")
except ValueError:
    print("needs xRange or spots")
at = (0.0, 0.0, -1.0)
spots = [bf.park_spot(k, at, r) for k in range(120)]
gap = min(max(abs(a[0] - b[0]), abs(a[2] - b[2])) for i, a in enumerate(spots) for b in spots[:i])
print("spots", gap > 3.9 * r, max(s[2] for s in spots) <= at[2])

class Vec(tuple):
    def __new__(cls, *a): return tuple.__new__(cls, a)
class State:
    pos = vel = angVel = Vec(0.0, 0.0, 0.3); blockedDOFs = "yXZ"; action = 1
class Shape: radius = 0.001
class Body:   # dynamic is stored in blockedDOFs, as in Yade's Body::setDynamic
    def __init__(self): self.state, self.shape, self.mask = State(), Shape(), 1
    dynamic = property(lambda b: b.state.blockedDOFs != "xyzXYZ",
                       lambda b, d: setattr(b.state, "blockedDOFs", "" if d else "xyzXYZ"))
h = bf.BedFeed(range(6), [10, 11], r, X, 0.016, 0.1, parkAt=at, blockedDOFs="yXZ")
a, b = Body(), Body()
h._park(a, 3); h._park(b, 4)
print("parked", a.dynamic, a.mask, a.state.pos != b.state.pos, a.state.pos[2] <= at[2])
h._place(a, 0.004, 0.02)
print("placed", a.dynamic, a.mask, a.state.blockedDOFs, tuple(a.state.pos), a.shape.radius, a.state.action)
PY
)"
echo "$out" | sed 's/^/    /'
check "a bed at the level takes no spares" grep -qx "full \[\] False" <<<"$out"
check "spares sit side by side on the top row, lowest column first" \
    grep -qx "low {10: (-0.008, 0.0202), 11: (0.008, 0.0202)} False" <<<"$out"
check "a pool too small for the gap reports short" grep -qx "short \[10\] True" <<<"$out"
check "flagged spheres are parked, two spares refill the row, unknown ids are ignored" \
    grep -qx "step \[3, 4, 5\] \[10, 11\] \[3, 4, 5\] \[0, 1, 2, 10, 11\]" <<<"$out"
check "without parkBelow only the flagged sphere is parked" grep -qx "worn 0.0 \[3\] \[3, 10, 11\]" <<<"$out"
check "parkBelow 0.2 also parks the sphere at 0.19 r0, not the one at 0.21" \
    grep -qx "worn 0.2 \[3, 4\] \[3, 4, 10, 11\]" <<<"$out"
check "an empty pool with a low column stops, by name" \
    grep -qx "pool pool of spare spheres empty with a column below the level 0.03 m" <<<"$out"
check "places on a quarter disc clear the wall and both cut planes, one sphere apart" grep -qx "disc [1-9][0-9]* True True" <<<"$out"
check "a 3D bed: the empty spot and the parked sphere's spot get a spare, a full bed none" grep -qx "3D \[2\] True {}" <<<"$out"
check "a feed with neither xRange nor spots is refused" grep -qx "needs xRange or spots" <<<"$out"
check "parked bodies lie apart, none above the parking point" grep -qx "spots True True" <<<"$out"
check "removed spheres are parked at rest, each in its own spot" grep -qx "parked False 0 True True" <<<"$out"
check "a refilled sphere keeps the bed's blocked DOFs, in the bed plane" \
    grep -qx "placed True 1 yXZ (0.004, 0.0, 0.02) 0.004 0" <<<"$out"
finish
