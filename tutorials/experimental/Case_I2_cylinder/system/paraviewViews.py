# Views for Case_I2_cylinder; read by applications/utilities/paraview/pgfView
# (doc/paraview.md). The particle cylinder's axis is z, so slice through it along y.
# Ts is 0 outside the cylinder (setFields default), so fix its range to the bed's.
_axialSlice = {"normal": [0, 1, 0]}

views = [
    ("meshFields", {"slice": _axialSlice, "ranges": {"Ts": [840, 900]}}),
    ("solidRegime", {"slice": _axialSlice}),
    ("porosityThreshold", {}),
    ("demSpheres", {"colorBy": ["lambdaDot"]}),
    ("demSprings", {}),
    ("overTime", {}),
]
