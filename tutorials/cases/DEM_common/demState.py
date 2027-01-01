"""Save a coupled run's Yade state at the solver's write times, and resume from it (#322).

The solver restarts from a time directory; this module gives Yade the matching
state. Each Yade rank saves its own scene (O.save, mpy's split scene) and a
pickle of the script's own state, in demState/<iter>/, at the start of the DEM
iteration whose time is a solver write time: before any engine has run, so
nothing in that iteration is applied twice on resume. The last state of a run
is saved after mp.mpirun returns. A run resumes when the solver starts later
than its first time directory (controlDict startFrom): every rank loads the
state saved at that time, or the whole run stops.

Usage in a Yade script (see MicroTGA-DEM_lambdaDot_common/MPI_lambda.py):

    import demState
    dem = demState.DemState(foam, scriptState=lambda: {...})   # after O.dt is set
    O.engines = [dem.saver()] + [...]
    ...                                       # mp settings
    if dem.resuming:
        saved = dem.restore()                 # the dict scriptState returned
        fluidCoupling = mp.fluidCouplingEngine()
    mp.mpirun(foamTime.UNTIL_SOLVER_ENDS)
    dem.save()

The coupling engine is replaced on restore by a new PgfCoupling with the saved
body list: it then handshakes with the new solver and carries none of the old
run's end-of-run state. Its body list is not part of O.save, so a body parked
with eraseId stays out of the coupling only through the saved list.
"""

import math
import os
import pickle
import shutil
import sys

from yade import mpy as mp, utils
from yade.wrapper import PgfCoupling, PyRunner  # O: a Yade builtin, as in mpy

import foamTime

STATE_DIR = "demState"
_DEM = None
MARKER = "complete"  # "time iter nRanks", written by rank 0 once every rank has saved


def _abort(msg):
    """Stop every rank of both programs: one Yade rank's exception would leave the others waiting."""
    print(f"demState: {msg}", file=sys.stderr, flush=True)
    from mpi4py import MPI
    MPI.COMM_WORLD.Abort(1)


def _precision(d):
    """'' if the solver's fields come back exactly on resume, else the setting that rounds them (#478)."""
    if d.get("writeFormat", "ascii") == "binary":
        return ""
    digits = int(d.get("writePrecision", "6"))
    return "" if digits >= 17 else f"ascii with writePrecision {digits}"


class DemState:
    def __init__(self, foam, scriptState=lambda: {}, caseDir="."):
        d = foamTime.entries(caseDir)
        if d.get("adjustTimeStep", "no") in ("yes", "on", "true"):
            _abort("adjustTimeStep yes: the saves follow a fixed deltaT; set adjustTimeStep no")
        self.foam = foam
        self.scriptState = scriptState
        self.purgeWrite = int(d.get("purgeWrite", "0"))
        self.precision = _precision(d)
        if self.precision and mp.rank == 0:
            print(f"demState: WARNING: fields written as {self.precision}; "
                  "a resume from them is not exact (set writePrecision 17 or writeFormat binary)", flush=True)
        self.startTime = foamTime.solverStartTime(caseDir)
        times = foamTime.timeDirs(caseDir)
        self.resuming = bool(times) and self.startTime > times[0] + 0.5 * foam.deltaT
        # Time from the iteration count, the same on every rank: O.time can differ
        # between ranks (a time stepper on the workers), and a save is collective (#478).
        self.k = foamTime.FoamTime.iterations(foam.exchangeInterval, O.dt)
        self.t0 = times[0] if times else self.startTime
        self.startIter = None
        global _DEM
        _DEM = self  # the saver engine's handle

    def time(self):
        """The solver time of this DEM iteration: k iterations per exchange from the first time."""
        return self.t0 + O.iter / self.k * self.foam.exchangeInterval

    def _writeIndex(self, t):
        # Time::operator++ for adjustableRunTime/runTime; timeStep gives the same steps.
        return math.floor((t - self.startTime + 0.5 * self.foam.deltaT) / self.foam.writeInterval)

    def saver(self):
        """The first engine: saves at the start of each iteration that begins a solver write time."""
        return PyRunner(command="sys.modules['demState']._DEM.saveIfDue()", iterPeriod=1, label="demStateSaver")

    def saveIfDue(self):
        if O.iter == self.startIter or O.iter % self.k:
            return
        t = self.time()
        if self._writeIndex(t) > self._writeIndex(t - self.foam.deltaT):
            self.save()

    def save(self):
        """Collective on the Yade ranks: this rank's scene and script state, in demState/<iter>/."""
        if O.iter % self.k:  # the solver stopped the run between two exchanges: nothing resumes there
            return
        d = os.path.join(STATE_DIR, str(O.iter))
        os.makedirs(d, exist_ok=True)
        base = os.path.join(d, f"rank{mp.rank}")
        self._relinkMaterials()
        O.save(base + ".tmp.yade.gz")  # Yade picks the format from the name's ending
        os.replace(base + ".tmp.yade.gz", base + ".yade.gz")
        state = {"time": self.time(), "iter": O.iter, "coupled": mp.fluidCouplingEngine().getIdList(),
                 "precision": self.precision, "script": self.scriptState()}
        with open(base + ".pkl.tmp", "wb") as f:
            pickle.dump(state, f)
        os.replace(base + ".pkl.tmp", base + ".pkl")
        mp.comm.barrier()
        if mp.rank == 0:
            with open(os.path.join(d, MARKER), "w") as f:
                f.write(f"{self.time()!r} {O.iter} {mp.numThreads}\n")
            self._purge()

    def _relinkMaterials(self):
        # Bodies mpy sent between ranks carry copies of shared materials; O.load refuses those.
        for b in O.bodies:
            if b is None or b.material is None or b.material.id < 0:
                continue
            shared = O.materials[b.material.id]
            if b.material.dict() != shared.dict():
                _abort(f"rank {mp.rank}: body {b.id}'s material {b.material.id} differs from the scene's")
            b.material = shared

    def _saves(self):
        """(time, iter, dir) of every complete save, oldest first."""
        out = []
        for name in os.listdir(STATE_DIR) if os.path.isdir(STATE_DIR) else []:
            marker = os.path.join(STATE_DIR, name, MARKER)
            if os.path.isfile(marker):
                t, it, n = open(marker).read().split()
                out.append((float(t), int(it), int(n), os.path.join(STATE_DIR, name)))
        return sorted(out)

    def _purge(self):
        # controlDict's purgeWrite: keep as many saves as the solver keeps time directories.
        if self.purgeWrite > 0:
            for s in self._saves()[:-self.purgeWrite]:
                shutil.rmtree(s[3])

    def restore(self):
        """Load this rank's state saved at the solver's start time; returns the script state."""
        try:
            return self._restore()
        except Exception as e:  # an exception on one rank would leave every other rank waiting
            _abort(f"rank {mp.rank} could not resume: {type(e).__name__}: {e}")

    def _restore(self):
        match = [s for s in self._saves() if abs(s[0] - self.startTime) <= 0.5 * self.foam.deltaT]
        if not match:
            have = " ".join(f"{s[0]:g}" for s in self._saves()) or "none"
            _abort(f"the solver starts at {self.startTime:g} but no Yade state was saved then (saved: {have})")
        t, it, n, d = match[-1]
        if n != mp.numThreads:
            _abort(f"the state at {t:g} was saved by {n} Yade ranks, this run has {mp.numThreads}")
        if it % self.k:
            _abort(f"the state at {t:g} (iter {it}) is not at a coupling exchange")
        base = os.path.join(d, f"rank{mp.rank}")
        O.load(base + ".yade.gz")
        with open(base + ".pkl", "rb") as f:
            state = pickle.load(f)
        rounded = state.get("precision", self.precision)  # saves before #478: this run's setting
        if rounded:
            _abort(f"the fields at {t:g} were written as {rounded}, so a resume would not match the run; "
                   "rerun with writePrecision 17 or writeFormat binary")
        if O.iter != it or abs(self.time() - self.startTime) > 0.5 * self.foam.deltaT:
            _abort(f"rank {mp.rank} loaded iter {O.iter}, time {self.time():g}; expected iter {it}, time {self.startTime:g}")
        self._resplit()
        self._newCoupling(state["coupled"])
        self._spreadContacts()
        self.startIter = O.iter
        mp.mprint(f"demState: resumed at time {self.time():g}, iter {O.iter}, from {d}")
        return state["script"]

    def _resplit(self):
        # What splitScene leaves outside the scene: the Python-side flags and the subdomain links.
        if mp.rank > 0:
            mine = [b for b in O.bodies if b.isSubdomain and b.subdomain == mp.rank]
            if len(mine) != 1:
                _abort(f"rank {mp.rank}: the saved scene holds {len(mine)} subdomains of this rank")
            O._sceneObj.subD = mine[0].shape
        O.subD = O._sceneObj.subD
        O.subD.subdomains = [b.id for b in O.bodies if b.isSubdomain]
        O.subD.comm = mp.comm
        O.subD.init()
        O.splittedOnce = O.splitted = True
        O.splittedEngines = O.engines

    def _newCoupling(self, ids):
        engines = O.engines
        i = next(k for k, e in enumerate(engines) if e.__class__.__name__ == "PgfCoupling")
        new = PgfCoupling(expectLambdaMode=engines[i].expectLambdaMode, label=engines[i].label)
        new.comm = mp.comm
        new.setIdList(ids)
        engines[i] = new
        O.engines = engines
        O.splittedEngines = O.engines

    def _spreadContacts(self):
        """Mix the list of pairs once, right after the first collider run, for the threads to share it evenly."""
        engines = [e for e in O.engines if e.label != "demStateContacts"]  # an earlier resume's
        k = next(k for k, e in enumerate(engines) if e.__class__.__name__ == "InsertionSortCollider")
        engines.insert(k + 1, PyRunner(command="sys.modules['demState']._DEM.mixContacts()", iterPeriod=1,
                                       nDo=1, initRun=True, label="demStateContacts"))
        O.engines = engines
        O.splittedEngines = O.engines

    def mixContacts(self):
        # A save holds only the touching contacts, so they load to the front of the list, and the thread that
        # gets the first piece does most of the work. YADE makes each pair anew; forces are copied as values.
        pairs = O.interactions.all()
        near = [(i.id1, i.id2) for i in pairs if not i.isReal]
        real = [(i.id1, i.id2, i.geom.dict(), i.phys.dict(), i.iterMadeReal) for i in pairs if i.isReal]
        n, r = len(pairs), 0
        del pairs
        O.interactions.clear()
        for k in range(n):
            if r * n >= len(real) * (k + 1):
                utils.createInteraction(*near[k - r], virtualI=True)
                continue
            id1, id2, geom, phys, made = real[r]
            r += 1
            i = utils.createInteraction(id1, id2)
            if (i.id1, i.id2) != (id1, id2):
                _abort(f"rank {mp.rank}: contact {id1}-{id2} came back as {i.id1}-{i.id2}")
            i.geom.updateAttrs(geom)
            i.phys.updateAttrs(phys)
            i.iterMadeReal = made
        if r != len(real) or len(O.interactions) != n:
            _abort(f"rank {mp.rank}: {r} of {len(real)} contacts and {len(O.interactions)} of {n} pairs came back")
