#!/usr/bin/env python3
"""cpuFence.py — the CPU fence of pgf dem run (#445).

  cpuFence.py fence           the fence: the CPUs of every core this process may
                              run on, if that is less than the machine; else ""
  cpuFence.py pelist [CPUS]   Open MPI's logical index of each core in CPUS
                              (default: this process's affinity), comma-separated
  cpuFence.py check FENCE     exit 1, with a message, if this process may run on
                              a CPU outside FENCE

CPU lists use the kernel's form (0-3,8). Open MPI 5 maps --bind-to core inside
the whole machine, not inside the taskset fence it was started in; its
--map-by pe-list takes hwloc's logical core indices, not CPU numbers. hwloc
numbers cores depth-first through the topology, every level sorted by its
first CPU; pelist rebuilds that order from sysfs (PGF_SYSFS, default /sys).
hwloc-calc is the reference: pgf doctor and test_cpuFenceHwloc.sh compare
pelist with it where it is installed (#449).
"""

import os
import sys

SYS = os.environ.get("PGF_SYSFS", "/sys")
CPU = SYS + "/devices/system/cpu"


def parse(text):
    cpus = set()
    for part in text.replace("\n", ",").split(","):
        part = part.strip()
        if not part:
            continue
        lo, _, hi = part.partition("-")
        cpus.update(range(int(lo), int(hi or lo) + 1))
    return cpus


def fmt(cpus):
    out, run = [], []
    for c in sorted(cpus):
        if run and c == run[-1] + 1:
            run.append(c)
            continue
        if run:
            out.append(f"{run[0]}-{run[-1]}" if len(run) > 1 else str(run[0]))
        run = [c]
    if run:
        out.append(f"{run[0]}-{run[-1]}" if len(run) > 1 else str(run[0]))
    return ",".join(out)


def read(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return None


def machine():
    """The CPUs hwloc sees: the cgroup's cpuset when there is one, else all online."""
    cg = read("/proc/self/cgroup") if SYS == "/sys" else None
    for line in (cg or "").splitlines():
        if line.startswith("0::"):
            eff = read(f"{SYS}/fs/cgroup{line[3:]}/cpuset.cpus.effective")
            if eff:
                return parse(eff)
    online = read(CPU + "/online")
    if online is None:
        sys.exit(f"cpuFence.py: cannot read {CPU}/online")
    return parse(online)


def core_of(cpu, cpus):
    t = read(f"{CPU}/cpu{cpu}/topology/core_cpus_list") or read(f"{CPU}/cpu{cpu}/topology/thread_siblings_list")
    if t is None:
        sys.exit(f"cpuFence.py: no core topology for CPU {cpu} in {CPU}")
    return frozenset(parse(t) & cpus)


def ancestors(cpu, cpus):
    """The CPU sets of the levels above cpu's core: package, die, NUMA node, caches, cluster."""
    sets = []
    for name in ("package_cpus_list", "die_cpus_list", "cluster_cpus_list"):
        t = read(f"{CPU}/cpu{cpu}/topology/{name}")
        if t:
            sets.append(parse(t))
    node = SYS + "/devices/system/node"
    for entry in sorted(os.listdir(node)) if os.path.isdir(node) else []:
        t = read(f"{node}/{entry}/cpulist") if entry.startswith("node") else None
        if t and cpu in parse(t):
            sets.append(parse(t))
    cache = f"{CPU}/cpu{cpu}/cache"
    for entry in sorted(os.listdir(cache)) if os.path.isdir(cache) else []:
        t = read(f"{cache}/{entry}/shared_cpu_list")
        if t and read(f"{cache}/{entry}/type") != "Instruction":
            sets.append(parse(t))
    sets = [s & cpus for s in sets]
    return sorted((s for s in sets if s), key=len, reverse=True)


def cores(cpus):
    """The machine's cores in hwloc's logical order."""
    found = {core_of(c, cpus) for c in cpus}
    return sorted(found, key=lambda core: [min(s) for s in ancestors(min(core), cpus)] + [min(core)])


def main(argv):
    cmd = argv[1] if len(argv) > 1 else ""
    mine = set(os.sched_getaffinity(0))
    if cmd == "fence" and len(argv) == 2:
        all_cpus = machine()
        if mine >= all_cpus:
            return 0
        print(fmt(set().union(*(core for core in cores(all_cpus) if core & mine))))
        return 0
    if cmd == "pelist" and len(argv) in (2, 3):
        want = parse(argv[2]) if len(argv) == 3 else mine
        print(",".join(str(i) for i, core in enumerate(cores(machine())) if core & want))
        return 0
    if cmd == "check" and len(argv) == 3:
        fence = parse(argv[2])
        if mine <= fence:
            return 0
        print(f"pgf dem run: an MPI rank is bound to CPUs {fmt(mine)}, outside the CPUs the run was "
              f"started on ({argv[2]}); see pgf help dem", file=sys.stderr)
        return 1
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
