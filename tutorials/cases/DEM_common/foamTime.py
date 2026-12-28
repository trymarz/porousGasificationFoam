"""The solver's time settings, read from the case's system/controlDict.

controlDict is the one place that sets a coupled run's time (#328). The Yade
script follows it: O.dt is the time between two exchanges (exchangeInterval:
deltaT times exchangeEvery of constant/lambdaDict) over a whole number of substeps,
Yade writes at the solver's writeInterval, and it sets no step count of its
own; the coupling ends Yade on the solver's last step (PgfCoupling::action).
The keys are read with OpenFOAM's foamDictionary, the reference reader (#449),
so it needs OpenFOAM on PATH, as inside pgf run, pgf shell and pgf dem run.

Usage, before O.engines and mp.mpirun:

    sys.path.insert(0, os.path.join(os.getcwd(), '..', 'DEM_common'))
    import foamTime
    foam = foamTime.read()
    O.dt = foam.exchangeInterval / DEM_SUBSTEPS
    writePeriod = foam.iterations(foam.writeInterval, O.dt)
    ...
    mp.mpirun(foamTime.UNTIL_SOLVER_ENDS)
"""

import os
import subprocess
from collections import namedtuple

# Yade's step budget: far more than any run takes; OpenFOAM's end stops Yade.
UNTIL_SOLVER_ENDS = 10**12


class FoamTime(namedtuple("FoamTime", "startTime endTime deltaT writeInterval exchangeInterval")):
    """Times in seconds; writeInterval is converted from timeStep writeControl."""

    @staticmethod
    def iterations(interval, dt):
        """Whole Yade iterations in `interval` seconds of step `dt` (at least 1)."""
        return max(1, int(round(interval / dt)))


def _foamDictionary(path, *args):
    """foamDictionary's output for `args` on `path`: OpenFOAM's own reader, so #include and $macros resolve."""
    try:
        r = subprocess.run(["foamDictionary", *args, path], capture_output=True, text=True)
    except FileNotFoundError:
        raise ValueError(f"{path}: foamDictionary is not on PATH; run inside pgf run or pgf shell") from None
    if r.returncode:
        raise ValueError(f"{path}: foamDictionary {' '.join(args)} failed: {' '.join(r.stderr.split())}")
    return r.stdout


class Entries:
    """The top-level entries of an OpenFOAM dictionary, as the solver reads them."""

    def __init__(self, path):
        self.path = path
        self.keys = set(_foamDictionary(path, "-keywords").split())

    def get(self, key, default=None):
        """The entry's value as text (17 digits, foamDictionary's default is 6), or default if absent."""
        if key not in self.keys:
            return default
        return _foamDictionary(self.path, "-entry", key, "-value", "-precision", "17").strip()


def entries(caseDir="."):
    """The Entries of caseDir/system/controlDict."""
    return Entries(os.path.join(caseDir, "system", "controlDict"))


def _exchangeEvery(caseDir):
    """Solver steps per exchange: exchangeEvery of caseDir/constant/lambdaDict, 1 without it."""
    path = os.path.join(caseDir, "constant", "lambdaDict")
    value = Entries(path).get("exchangeEvery", "1") if os.path.isfile(path) else "1"
    if not value.isdigit() or int(value) < 1:
        raise ValueError(f"{path}: 'exchangeEvery' must be a whole number >= 1, got {value}")
    return int(value)


def read(caseDir="."):
    """Return the FoamTime of caseDir/system/controlDict."""
    d = entries(caseDir)
    path = d.path

    def number(key, default=None):
        value = d.get(key)
        if value is None and default is not None:
            return default
        try:
            return float(value)
        except (TypeError, ValueError):
            raise ValueError(f"{path}: '{key}' must be a number, got {value}") from None

    deltaT = number("deltaT")
    writeInterval = number("writeInterval")
    writeControl = d.get("writeControl", "timeStep")
    if writeControl == "timeStep":
        writeInterval *= deltaT
    elif writeControl not in ("runTime", "adjustableRunTime"):
        raise ValueError(f"{path}: writeControl {writeControl} has no fixed write time")
    every = _exchangeEvery(caseDir)
    exchangeInterval = every * deltaT
    writes = writeInterval / exchangeInterval
    if every > 1 and (round(writes) < 1 or abs(writes - round(writes)) > 1e-6):
        raise ValueError(f"{path}: writeInterval {writeInterval:g} s is not a multiple of the "
                         f"{exchangeInterval:g} s between exchanges (exchangeEvery {every})")
    return FoamTime(number("startTime", 0.0), number("endTime"), deltaT, writeInterval, exchangeInterval)


def timeDirs(caseDir="."):
    """Sorted times of the solver's time directories: processor0's with several solver ranks, the case's with one."""
    several = os.path.isdir(os.path.join(caseDir, "processor1"))  # one rank writes to the case, not to its processor0
    d = os.path.join(caseDir, "processor0") if several else caseDir
    times = []
    for name in os.listdir(d):
        try:
            times.append(float(name))
        except ValueError:
            pass
    return sorted(times)


def solverStartTime(caseDir="."):
    """The time the solver will start from: controlDict's startFrom (startTime, firstTime, latestTime)."""
    d = entries(caseDir)
    path = d.path
    startFrom = d.get("startFrom", "startTime")
    if startFrom == "startTime":
        return read(caseDir).startTime
    if startFrom not in ("firstTime", "latestTime"):
        raise ValueError(f"{path}: startFrom {startFrom} is not startTime, firstTime or latestTime")
    times = timeDirs(caseDir)
    if not times:
        raise ValueError(f"{caseDir}: startFrom {startFrom} but no time directory")
    return times[0] if startFrom == "firstTime" else times[-1]
