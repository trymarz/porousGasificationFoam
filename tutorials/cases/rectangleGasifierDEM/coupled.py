"""Coupled Yade script for rectangleGasifierDEM: the full DEM scaffold (#498).

Both channels are live, as in shrinkingBedDEM: the mesh sends each sphere r
(lambdaMode apparentVolume) and the remove flag (removeDisconnected, #493);
the spheres send their velocity back as Us. bedFeed.py (#490) parks the
spheres the mesh flags, and those shrunk below PARK_BELOW of the fresh radius
(#557), and refills every column below the feed level from a
pool of parked spares, so the scaffold top follows the mesh bed level held by
solidFeed (#465). The outlet facet is the grate: a wall only.

Usage (from Allrun): pgf dem run -ndem 2 coupled.py
"""
import math
import os
import sys

sys.path.insert(0, os.getcwd())

from yade import mpy as mp
from yade import pack
from yade.system import O

import demGeometry as geom

sys.path.insert(0, os.path.join(os.environ['PGF_ROOT'], 'tutorials', 'cases', 'DEM_common')
                if os.environ.get('PGF_ROOT') else os.path.join(os.getcwd(), '..', 'DEM_common'))
import bedFeed
import demState
import foamTime

N_SPARES     = int(os.environ.get("PGF_DEM_SPARES", "1500"))   # pool size; an empty pool stops the run
FEED_PERIOD  = 0.05     # s, between removal/refill passes
RADIUS_EVERY = 0.01     # s, between radius updates
PARK_BELOW   = 0.2      # share of the fresh radius below which a sphere is parked (#557)

foam = foamTime.read()
DEM_SUBSTEPS  = max(1, math.ceil(foam.exchangeInterval / geom.dem_dt - 1e-9))
O.dynDt       = False
O.dt          = foam.exchangeInterval / DEM_SUBSTEPS
writeInterval = foam.writeInterval
timeRatio     = foamTime.FoamTime.iterations(writeInterval, O.dt)
r0            = geom.sphere_radius

geom.add_materials()
geom.add_walls()

sp = pack.SpherePack()
sp.load("relaxedSpheres.txt")
for c, r in sp:
    b = sphere(c, r, material="spheremat")
    b.state.blockedDOFs = geom.blocked_dofs
    O.bodies.append(b)
sphereIDs = [b.id for b in O.bodies if type(b.shape) == Sphere]
spares = bedFeed.park_new(N_SPARES, r0, (0.0, 0.0, -1.0), "spheremat")
os.makedirs("spheres", exist_ok=True)
if mp.rank == 0:
    print(f"[DEM] {len(sphereIDs)} relaxed spheres, {len(spares)} spares, O.dt={O.dt}")

fluidCoupling = PgfCoupling()
fluidCoupling.setIdList(sphereIDs)

feed = bedFeed.BedFeed(sphereIDs, spares, r0=r0,
                       xRange=(-geom.width / 2, geom.width / 2),
                       level=geom.level, period=FEED_PERIOD,
                       blockedDOFs=geom.blocked_dofs, parkBelow=PARK_BELOW)


def changeRadius():
    """radius = r0 * lambda for the coupled spheres this rank holds."""
    for i in feed.active:
        b = O.bodies[i] if i < len(O.bodies) else None
        if b is None:
            continue
        if b.state.lambda_ <= 0:
            bedFeed._abort(f"sphere {i}: lambda {b.state.lambda_} <= 0")
        b.shape.radius = r0 * b.state.lambda_


pvd_spheres    = []

# Saves Yade's state at each solver write; a restarted solver resumes from it (#322).
dem = demState.DemState(foam, scriptState=lambda: {"feed": feed.saved(), "pvd": pvd_spheres})

def export_spheres():
    local_centers = []
    local_radii   = []
    local_vels    = []
    for b in O.bodies:
        if isinstance(b.shape, Sphere) and b.dynamic:
            local_centers.append(b.state.pos)
            local_radii.append(b.shape.radius)
            local_vels.append(b.state.vel)

    all_centers = mp.comm.gather(local_centers, root=0)
    all_radii   = mp.comm.gather(local_radii,   root=0)
    all_vels    = mp.comm.gather(local_vels,    root=0)

    if mp.rank == 0:
        centers = [p for sub in all_centers for p in sub]
        radii   = [r for sub in all_radii   for r in sub]
        vels    = [v for sub in all_vels    for v in sub]
        npts    = len(centers)

        tf = round(O.time / writeInterval) * writeInterval   # the solver's write time
        fp = f"spheres/spheres_{tf:.10g}.vtp"
        with open(fp, "w") as f:
            f.write('<?xml version="1.0"?>\n')
            f.write('<VTKFile type="PolyData" version="0.1" byte_order="LittleEndian">\n')
            f.write('  <PolyData>\n')
            f.write(f'    <Piece NumberOfPoints="{npts}" NumberOfVerts="{npts}">\n')
            f.write('      <Points>\n')
            f.write('        <DataArray type="Float32" NumberOfComponents="3" format="ascii">\n')
            for p in centers:
                f.write(f'          {p[0]} {p[1]} {p[2]}\n')
            f.write('        </DataArray>\n      </Points>\n')
            f.write('      <Verts>\n')
            f.write('        <DataArray type="Int32" Name="connectivity" format="ascii">\n')
            for i in range(npts):
                f.write(f'          {i}\n')
            f.write('        </DataArray>\n')
            f.write('        <DataArray type="Int32" Name="offsets" format="ascii">\n')
            for i in range(npts):
                f.write(f'          {i+1}\n')
            f.write('        </DataArray>\n      </Verts>\n')
            f.write('      <PointData>\n')
            f.write('        <DataArray type="Float32" Name="radius" format="ascii">\n')
            for r in radii:
                f.write(f'          {r}\n')
            f.write('        </DataArray>\n')
            f.write('        <DataArray type="Float32" Name="velocity" NumberOfComponents="3" format="ascii">\n')
            for v in vels:
                f.write(f'          {v[0]} {v[1]} {v[2]}\n')
            f.write('        </DataArray>\n      </PointData>\n')
            f.write('    </Piece>\n  </PolyData>\n</VTKFile>\n')

        pvd_spheres.append((tf, os.path.basename(fp)))
        with open("spheres/spheres.pvd", "w") as f:
            f.write('<?xml version="1.0"?>\n<VTKFile type="Collection" version="0.1">\n  <Collection>\n')
            for t, fn in pvd_spheres:
                f.write(f'    <DataSet timestep="{t:.6f}" file="{fn}"/>\n')
            f.write('  </Collection>\n</VTKFile>\n')

# ---------------------------------------------------------------------------
# Time-step diagnostics
# ---------------------------------------------------------------------------
def printAndSaveDtInfo():
    if mp.rank != 0:
        return
    yadeDt = O.dt
    foamDt = fluidCoupling.foamDeltaT
    ratio  = foamDt / yadeDt if yadeDt > 0 else float("inf")
    write_header = not os.path.exists("dtInfo.txt")
    with open("dtInfo.txt", "a") as f:
        if write_header:
            f.write("iter time yadeDt foamDt ratio\n")
        f.write(f"{O.iter} {O.time:.6e} {yadeDt:.6e} {foamDt:.6e} {ratio:.6f}\n")

O.engines = [
    dem.saver(),
    ForceResetter(),
    InsertionSortCollider([Bo1_Sphere_Aabb(), Bo1_Facet_Aabb()], label="collider"),
    InteractionLoop(
        [Ig2_Sphere_Sphere_ScGeom(), Ig2_Facet_Sphere_ScGeom()],
        [Ip2_FrictMat_FrictMat_FrictPhys()],
        [Law2_ScGeom_FrictPhys_CundallStrack()],
    ),
    GlobalStiffnessTimeStepper(timestepSafetyCoefficient=0.7, defaultDt=O.dt,
                               timeStepUpdateInterval=50, parallelMode=True, label="ts"),
    fluidCoupling,
    NewtonIntegrator(gravity=(0, 0, -9.81), damping=geom.damping, label="newton"),
    PyRunner(command="changeRadius()", iterPeriod=max(1, round(RADIUS_EVERY / O.dt))),
    feed.runner(),
    PyRunner(command="export_spheres()",     iterPeriod=1, nDo=1, initRun=True),
    PyRunner(command="export_spheres()",     iterPeriod=timeRatio, firstIterRun=timeRatio - 1),
    PyRunner(command="printAndSaveDtInfo()", iterPeriod=timeRatio, firstIterRun=timeRatio - 1),
]
collider.verletDist = r0 * 0.2

mp.FLUID_COUPLING       = True
mp.DOMAIN_DECOMPOSITION = True
mp.YADE_TIMING          = False
mp.VERBOSE_OUTPUT       = False
mp.USE_CPP_INTERS       = False
mp.ERASE_REMOTE_MASTER  = True
mp.REALLOC_FREQUENCY    = 12
mp.fluidBodies          = sphereIDs
if dem.resuming:
    saved = dem.restore()
    feed.restore(saved["feed"])
    pvd_spheres[:] = saved["pvd"]
    fluidCoupling = mp.fluidCouplingEngine()
mp.mpirun(foamTime.UNTIL_SOLVER_ENDS)
dem.save()
mp.mprint(f"rectangleGasifierDEM finished: removed {feed.removed}, refilled {feed.refilled}, pool {len(feed.pool)}")
exit()
