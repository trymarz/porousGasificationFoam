"""Mechanical boundaries of a moving sphere bed: a grate and a feeder that keeps it full (#490).

doc/theory-DEM.md ("The mesh and its scaffold", rule 5) puts these in the DEM.
The grate discharges spheres resting on it at a declared rate, lowest first, so
the grate sets the bed's descent. A sphere that leaves, through the grate or
burnt below a size, goes back on top of the bed at full size (lambda = 1): the
body count stays constant and no body is inserted into mpy's split scene. If
the scaffold's top still falls below the declared level, every rank stops.

Usage in a coupled Yade script, after the spheres and fluidCoupling exist:

    import bedFeed
    feed = bedFeed.BedFeed(sphereIDs, r0=sphere_radius, xRange=(-0.1, 0.1),
                           grateZ=0.0, rate=2e-7, level=0.36, period=0.05)
    O.engines = [...] + [feed.runner()]

Each rank sends the coupled spheres it owns; every rank takes the same decision
from the gathered list and moves only its own bodies. mpy reallocates a moved
body to the subdomain it now lies in at its next reallocation.
"""

import math
import sys

_FEED = None


class Sphere:
    """What the decisions need of one body: id, centre x and z, radius."""

    __slots__ = ("id", "x", "z", "r")

    def __init__(self, id, x, z, r):
        self.id, self.x, self.z, self.r = id, x, z, r


def size(r, measure):
    """A sphere's volume, or its plane area for a one-body-thick bed."""
    if measure == "volume":
        return 4.0 / 3.0 * math.pi * r ** 3
    if measure == "area":
        return math.pi * r ** 2
    raise ValueError(f"measure '{measure}': expected volume or area")


def on_grate(spheres, grateZ, r0):
    """Spheres whose lowest point is within 0.1 r0 of the grate, lowest first."""
    hit = [s for s in spheres if s.z - s.r <= grateZ + 0.1 * r0]
    return sorted(hit, key=lambda s: (s.z - s.r, s.id))


def discharge(spheres, grateZ, r0, quota, measure):
    """(ids, size used): spheres on the grate, lowest first, while their size fits the quota."""
    ids, used = [], 0.0
    for s in on_grate(spheres, grateZ, r0):
        v = size(s.r, measure)
        if used + v > quota:
            break
        ids.append(s.id)
        used += v
    return ids, used


def columns(xRange, r0):
    """Centres of the columns a returning sphere can drop into: one sphere wide, clear of the walls."""
    x0, x1 = xRange[0] + 1.01 * r0, xRange[1] - 1.01 * r0
    n = max(1, int((x1 - x0) // (2.02 * r0)) + 1)
    return [x0 + i * (x1 - x0) / max(1, n - 1) for i in range(n)]


def column_tops(spheres, xs, r0):
    """Highest sphere top over each column (bed bottom -inf where the column is empty)."""
    tops = [-math.inf] * len(xs)
    for s in spheres:
        for i, x in enumerate(xs):
            if abs(s.x - x) < s.r + r0:
                tops[i] = max(tops[i], s.z + s.r)
    return tops


def placements(spheres, n, xRange, r0):
    """n centres (x, z) on top of the bed, each into the lowest column so far."""
    xs = columns(xRange, r0)
    tops = column_tops(spheres, xs, r0)
    floor = min((s.z - s.r for s in spheres), default=0.0)
    tops = [t if t > -math.inf else floor for t in tops]
    out = []
    for _ in range(n):
        i = min(range(len(xs)), key=lambda k: (tops[k], k))
        z = tops[i] + 1.05 * r0
        out.append((xs[i], z))
        for k, x in enumerate(xs):   # a neighbour column now sits on this sphere
            if abs(x - xs[i]) < 2.0 * r0:
                tops[k] = max(tops[k], z + r0)
    return out


def lowest_top(spheres, xRange, r0):
    """The scaffold's top where it is lowest: the minimum over the columns."""
    return min(column_tops(spheres, columns(xRange, r0), r0))


class BedFeed:
    """Grate discharge, return of spent spheres to the top, and the level check, every period."""

    def __init__(self, ids, r0, xRange, grateZ, rate, level, period,
                 rMin=1e-4, measure="volume", setRadius=None):
        self.ids = list(ids)
        self.r0, self.xRange, self.grateZ = r0, tuple(xRange), grateZ
        self.rate, self.level, self.period = rate, level, period
        self.rMin, self.measure = rMin, measure
        self.setRadius = setRadius        # setRadius(body, r); default: body.shape.radius = r
        self.owed = 0.0                   # discharge due but not yet taken (size units)
        self.discharged = 0.0
        self.returned = 0
        size(r0, measure)                 # reject a bad measure now, not mid-run

    def step(self, spheres):
        """The ids to return to the top and their new centres; also checks the level."""
        self.owed += self.rate * self.period
        out, used = discharge(spheres, self.grateZ, self.r0, self.owed, self.measure)
        self.owed -= used
        self.discharged += used
        spent = sorted(s.id for s in spheres if s.r < self.rMin and s.id not in out)
        move = out + spent
        keep = [s for s in spheres if s.id not in set(move)]
        where = placements(keep, len(move), self.xRange, self.r0)
        moved = [Sphere(i, x, z, self.r0) for i, (x, z) in zip(move, where)]
        top = lowest_top(keep + moved, self.xRange, self.r0)
        if top < self.level:
            raise RuntimeError(f"scaffold top {top:.4g} m fell below the level {self.level:.4g} m: "
                               f"too few spheres to keep the bed full")
        self.returned += len(move)
        return dict(zip(move, where))

    # Yade side ---------------------------------------------------------------
    def runner(self):
        """The PyRunner that calls apply() every period of virtual time."""
        global _FEED
        _FEED = self
        from yade.wrapper import PyRunner
        return PyRunner(command="sys.modules['bedFeed']._FEED.apply()",
                        virtPeriod=self.period, label="bedFeed")

    def apply(self):
        from yade import mpy as mp
        from yade.system import O
        from yade.minieigen import Vector3
        parallel = bool(mp.numThreads and mp.numThreads > 1)
        mine = []
        for i in self.ids:
            if i >= len(O.bodies) or O.bodies[i] is None:
                continue
            b = O.bodies[i]
            if parallel and b.subdomain != mp.rank:
                continue
            mine.append((i, b.state.pos[0], b.state.pos[2], b.shape.radius))
        everyone = mp.comm.allgather(mine) if parallel else [mine]
        spheres = [Sphere(*t) for part in everyone for t in part]
        try:
            moves = self.step(spheres)
        except RuntimeError as e:
            _abort(str(e))
        for i, (x, z) in moves.items():
            if not any(i == t[0] for t in mine):
                continue
            b = O.bodies[i]
            b.state.pos = Vector3(x, b.state.pos[1], z)
            b.state.vel = Vector3(0, 0, 0)
            b.state.angVel = Vector3(0, 0, 0)
            b.state.lambda_ = 1.0
            if self.setRadius:
                self.setRadius(b, self.r0)
            else:
                b.shape.radius = self.r0
        if not parallel or mp.rank == 0:
            print(f"[bedFeed] t={O.time:.6g} returned {len(moves)} discharged {self.discharged:.6g}",
                  flush=True)


def _abort(msg):
    """Stop every rank of both programs, as demState does."""
    print(f"bedFeed: {msg}", file=sys.stderr, flush=True)
    from mpi4py import MPI
    MPI.COMM_WORLD.Abort(1)
