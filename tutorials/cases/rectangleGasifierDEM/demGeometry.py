"""DEM geometry shared by relax.py and coupled.py (rectangleGasifierDEM).

The walls are the facets of rectangleGasifier's blockMeshDict: side walls,
ports, top, and the outlet, which acts as the grate (a wall only, #490). The
spheres are one hexagonal layer at y = 0 filling the column up to `level`,
the top of the mesh feed layer, with translation in y and rotation about x
and z blocked. Soft and damped, as in shrinkingBedDEM: they stand for slow
bed motion, not real contacts.
"""
from math import radians, sqrt

from yade import *          # FrictMat
from yade import ymport
from yade.system import O

sphere_radius = 0.004    # m
width         = 0.2      # m, setupCase.width
level         = 0.78     # m, top of the feed layer (system/topoSetDict)
blocked_dofs  = "yXZ"
dem_dt        = 5e-5     # s, largest DEM step
damping       = 0.7
sphere_young  = 5e5      # Pa


def add_materials():
    O.materials.append(FrictMat(young=sphere_young, poisson=0.5,
                                frictionAngle=radians(15), density=1050,
                                label="spheremat"))
    O.materials.append(FrictMat(young=sphere_young * 100, poisson=0.5,
                                frictionAngle=0, density=0, label="wallmat"))


def add_walls():
    O.bodies.append(ymport.blockMeshDict("system/blockMeshDict",
                                         material="wallmat"))


def hex_layer():
    """Centres of a touching hexagonal layer between the walls, below level."""
    r, clear = sphere_radius, 1.01 * sphere_radius
    centres, row, z = [], 0, clear
    while z < level - r:
        x = -width / 2 + clear + (r if row % 2 else 0.0)
        while x <= width / 2 - clear:
            centres.append((x, 0.0, z))
            x += 2.0 * r
        row += 1
        z += sqrt(3.0) * r
    return centres
