"""Keep a moving sphere bed full from a parked pool, and remove the spheres the mesh flags (#490).

doc/theory-DEM.md ("The mesh and its scaffold", rule 5) puts the bed's
mechanical boundaries in the DEM. The grate is a wall only. A sphere leaves when
the mesh flags it (its cell stopped being connected, #493) or, with parkBelow,
once its radius is below that share of r0 (#557), and joins a pool of
spares parked out of the way, each in its own spot: not dynamic, colliding with
nothing, out of the coupling. Every period, columns whose top lies below the
fill level take spares from the pool at full size (lambda = 1), lowest column
first, so the scaffold top follows the mesh bed level. No body is inserted into
mpy's split scene. An empty pool while a column is still low stops every rank.

Usage in a coupled Yade script, after the spheres and fluidCoupling exist:

    import bedFeed
    spares = bedFeed.park_new(nSpares, sphere_radius, (0.0, 0.0, -1.0), "spheremat")
    feed = bedFeed.BedFeed(sphereIDs, spares, r0=sphere_radius, xRange=(-0.1, 0.1),
                           level=0.36, period=0.05,   # flagged: State.action == 1 (#493)
                           blockedDOFs="yXZ")
    O.engines = [...] + [feed.runner()]

A 3D bed gives `spots`, the (x, y) places a spare can drop onto (disc_spots() for
a round shaft or a sector of one), instead of xRange, and leaves blockedDOFs empty.

Each rank sends the coupled spheres it owns and the flagged ones among them;
every rank takes the same decision from the gathered lists and moves only its
own bodies. mpy reallocates a moved body to the subdomain it now lies in.
"""

import math
import sys

_FEED = None


class Sphere:
    """What the decisions need of one body: id, centre x, z and (3D beds) y, radius."""

    __slots__ = ("id", "x", "y", "z", "r")

    def __init__(self, id, x, z, r, y=0.0):
        self.id, self.x, self.y, self.z, self.r = id, x, y, z, r


def columns(xRange, r0):
    """Centres of the columns a spare can drop into: one sphere wide, clear of the walls."""
    x0, x1 = xRange[0] + 1.01 * r0, xRange[1] - 1.01 * r0
    n = max(1, int((x1 - x0) // (2.02 * r0)) + 1)
    return [x0 + i * (x1 - x0) / max(1, n - 1) for i in range(n)]


def column_tops(spheres, xs, r0, floor):
    """Highest sphere top over each column; floor where the column is empty."""
    tops = [floor] * len(xs)
    for s in spheres:
        for i, x in enumerate(xs):
            if abs(s.x - x) < s.r + r0:
                tops[i] = max(tops[i], s.z + s.r)
    return tops


def refill(spheres, pool, xRange, r0, level, floor):
    """(placed {id: (x, z)}, short): spares into the lowest column below level until none is, or the pool runs out."""
    xs = columns(xRange, r0)
    tops = column_tops(spheres, xs, r0, floor)
    pool, placed = list(pool), {}
    while True:
        i = min(range(len(xs)), key=lambda k: (tops[k], k))
        if tops[i] >= level:
            return placed, False
        if not pool:
            return placed, True
        z = tops[i] + 1.05 * r0
        placed[pool.pop(0)] = (xs[i], z)
        for k, x in enumerate(xs):   # a neighbour column now sits on this sphere
            if abs(x - xs[i]) < 2.0 * r0:
                tops[k] = max(tops[k], z + r0)


def disc_spots(radius, r0, inside=lambda x, y, gap: True):
    """(x, y) places one sphere apart on a disc about the z axis, clear of its wall.
    inside(x, y, gap): whether a place is at least gap from the cut planes of a sector."""
    gap, step = 1.01 * r0, 2.02 * r0
    rise = step * math.sqrt(3.0) / 2.0
    n, spots = int(radius / rise) + 1, []
    for j in range(-n, n + 1):
        for i in range(-n - 1, n + 2):
            x, y = (i + 0.5 * (j % 2)) * step + gap, j * rise + gap   # the first place touches two planes x = 0, y = 0
            if math.hypot(x, y) <= radius - gap and inside(x, y, gap):
                spots.append((x, y))
    return spots


def refill_spots(spheres, pool, spots, r0, level, floor):
    """refill() for a 3D bed: (placed {id: (x, y, z)}, short), spares onto the lowest spot first."""
    size, grid = 2.0 * r0, {}   # no sphere is larger than r0, so all spots it covers lie in the 9 squares around it
    for k, (x, y) in enumerate(spots):
        grid.setdefault((math.floor(x / size), math.floor(y / size)), []).append(k)

    def raise_tops(x, y, reach, top):
        i, j = math.floor(x / size), math.floor(y / size)
        for square in ((i + di, j + dj) for di in (-1, 0, 1) for dj in (-1, 0, 1)):
            for k in grid.get(square, ()):
                if tops[k] < top and (spots[k][0] - x) ** 2 + (spots[k][1] - y) ** 2 < reach * reach:
                    tops[k] = top

    tops = [floor] * len(spots)
    for s in spheres:
        raise_tops(s.x, s.y, s.r + r0, s.z + s.r)
    pool, placed = list(pool), {}
    while True:
        i = min(range(len(spots)), key=lambda k: (tops[k], k))
        if tops[i] >= level:
            return placed, False
        if not pool:
            return placed, True
        (x, y), z = spots[i], tops[i] + 1.05 * r0
        placed[pool.pop(0)] = (x, y, z)
        raise_tops(x, y, 2.0 * r0, z + r0)


def park_spot(k, at, r0):
    """Spot k of the parking block, growing in +x and -z from `at`. Yade makes no contact
    between two bodies whose bounds already overlapped while parked, so spots are 4 r0 apart."""
    return (at[0] + 4.0 * r0 * (k % 50), at[1], at[2] - 4.0 * r0 * (k // 50))


class BedFeed:
    """Every period: park the flagged and the too small spheres, then refill low columns from the pool."""

    def __init__(self, ids, spares, r0, xRange=None, level=None, period=None, floor=0.0,
                 flagged=None, setRadius=None, parkAt=None, blockedDOFs="", parkBelow=0.0, spots=None):
        if level is None or period is None or (xRange is None) == (spots is None):
            raise ValueError("bedFeed: give level, period and one of xRange (a bed one sphere thick) or spots (3D)")
        if not 0.0 <= parkBelow < 1.0:
            raise ValueError(f"bedFeed: parkBelow {parkBelow} is not in [0, 1)")
        flagged = flagged or mesh_says_remove
        self.active = list(ids)
        self.pool = list(spares)
        self.r0, self.level, self.period, self.floor = r0, level, period, floor
        self.xRange = None if xRange is None else tuple(xRange)
        self.spots = None if spots is None else list(spots)
        self.flagged = flagged            # flagged(body) -> bool; default: the mesh's flag
        self.setRadius = setRadius        # setRadius(body, r); default: body.shape.radius = r
        self.parkAt = parkAt              # first parking spot, in the bed plane; default: the first spare's
        self.blockedDOFs = blockedDOFs    # of a sphere in the bed, e.g. "yXZ" for one layer
        self.parkBelow = parkBelow        # also park spheres smaller than this share of r0; 0: never
        self.spot = {i: k for k, i in enumerate(self.pool + self.active)}
        self.removed = 0
        self.refilled = 0

    def step(self, spheres, flaggedIds):
        """(parked ids, placed {id: (x, z)}, or (x, y, z) in 3D): the decision every rank takes alike."""
        small = {s.id for s in spheres if s.r < self.parkBelow * self.r0}
        gone = sorted(set(flaggedIds) & {s.id for s in spheres} | small)
        keep = [s for s in spheres if s.id not in set(gone)]
        self.active = [i for i in self.active if i not in set(gone)]
        self.pool += gone
        if self.spots is None:
            placed, short = refill(keep, self.pool, self.xRange, self.r0, self.level, self.floor)
        else:
            placed, short = refill_spots(keep, self.pool, self.spots, self.r0, self.level, self.floor)
        if short:
            raise RuntimeError(f"pool of spare spheres empty with a column below the level "
                               f"{self.level:.4g} m: declare more spares")
        self.pool = [i for i in self.pool if i not in placed]
        self.active += list(placed)
        self.removed += len(gone)
        self.refilled += len(placed)
        return gone, placed

    def saved(self):
        """What a resumed run needs beside Yade's scene, for demState's scriptState (#322)."""
        return {k: getattr(self, k) for k in ("active", "pool", "spot", "removed", "refilled")}

    def restore(self, saved):
        """Go on from what saved() returned."""
        for k in self.saved():
            setattr(self, k, saved[k])

    # Yade side ---------------------------------------------------------------
    def runner(self):
        """The PyRunner that calls apply() every period, counted in DEM steps (O.dt set first).

        apply() is collective: steps, unlike virtual time, fire on the same iteration on every rank."""
        global _FEED
        _FEED = self
        from yade.wrapper import PyRunner
        from yade.system import O
        if self.parkAt is None:
            if not self.pool:
                raise ValueError("bedFeed: no spares to park beside; give parkAt")
            self.parkAt = tuple(O.bodies[self.pool[0]].state.pos)
        return PyRunner(command="sys.modules['bedFeed']._FEED.apply()",
                        iterPeriod=max(1, round(self.period / O.dt)), label="bedFeed")

    def apply(self):
        from yade import mpy as mp
        from yade.system import O
        parallel = bool(mp.numThreads and mp.numThreads > 1)
        mine, flags = [], []
        for i in self.active:
            b = O.bodies[i] if i < len(O.bodies) else None
            if b is None or (parallel and b.subdomain != mp.rank):
                continue
            mine.append((i, b.state.pos[0], b.state.pos[2], b.shape.radius, b.state.pos[1]))
            if self.flagged(b):
                flags.append(i)
        parts = mp.comm.allgather((mine, flags)) if parallel else [(mine, flags)]
        spheres = [Sphere(*t) for m, _ in parts for t in m]
        try:
            gone, placed = self.step(spheres, [i for _, f in parts for i in f])
        except RuntimeError as e:
            _abort(str(e))
        coupling = mp.fluidCouplingEngine() if parallel else None
        for i in gone:
            if _owned(O.bodies[i], parallel, mp.rank):
                self._park(O.bodies[i], i)
            if coupling:
                coupling.eraseId(i)
        for i, at in placed.items():
            if _owned(O.bodies[i], parallel, mp.rank):
                self._place(O.bodies[i], at[0], at[-1], at[1] if len(at) == 3 else None)
            if coupling:
                coupling.insertBodyId(i)
        if gone or placed:
            if not parallel or mp.rank == 0:
                print(f"[bedFeed] t={O.time:.6g} removed {len(gone)} refilled {len(placed)} "
                      f"pool {len(self.pool)}", flush=True)
                with open("bedFeed.log", "a") as f:   # read by pgf contract (#497)
                    f.write(f"t {O.time:.10g} refill {len(placed)} {self.r0:.10g} remove {len(gone)}\n")

    def _park(self, b, i):
        V = type(b.state.pos)   # Yade's own Vector3 (minieigen or minieigenHP)
        b.state.vel, b.state.angVel = V(0, 0, 0), V(0, 0, 0)
        b.state.pos = V(*park_spot(self.spot[i], self.parkAt, self.r0))
        b.dynamic, b.mask = False, 0

    def _place(self, b, x, z, y=None):
        V = type(b.state.pos)
        b.state.pos = V(x, self.parkAt[1] if y is None else y, z)
        b.state.vel, b.state.angVel = V(0, 0, 0), V(0, 0, 0)
        b.state.lambda_ = 1.0
        if hasattr(b.state, "action"):   # yade-pgf with #493: a fresh body is kept
            b.state.action = 0
        if self.setRadius:
            self.setRadius(b, self.r0)
        else:
            b.shape.radius = self.r0
        b.dynamic, b.mask = True, 1
        b.state.blockedDOFs = self.blockedDOFs   # setting dynamic cleared them


def mesh_says_remove(b):
    """The mesh's per-body flag (#493): PgfCoupling sets State.action to 1 to remove the body."""
    return b.state.action == 1


def park_new(n, r0, at, material):
    """Append n spare spheres, parked from `at` on: not dynamic and colliding with nothing. Their ids."""
    from yade import utils
    from yade.system import O
    ids = []
    for k in range(n):
        b = utils.sphere(park_spot(k, at, r0), r0, material=material, dynamic=False)
        b.mask = 0
        ids.append(O.bodies.append(b))
    return ids


def _owned(b, parallel, rank):
    return b is not None and (not parallel or b.subdomain == rank)


def _abort(msg):
    """Stop every rank of both programs, as demState does."""
    print(f"bedFeed: {msg}", file=sys.stderr, flush=True)
    from mpi4py import MPI
    MPI.COMM_WORLD.Abort(1)
