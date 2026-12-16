#!/bin/bash
# dem.sh — pgf dem: coupled Yade + porousGasificationFoam runs (#328, #340).
# what:    pgf dem run starts both sides in one mpirun, from the case directory
# why:     one launcher inside the pgf CLI instead of the loose pgfDemRun script
#
#   pgf dem run [-ndem N] [-nfoam M] [-solver NAME] [--stall-timeout S] SCRIPT.py [yade args ...]
#
# One mpirun of N+M copies of this script; ranks below N exec `yade SCRIPT.py`,
# the others `SOLVER -parallel -mpi-split-by-appnum -mpi-threads`. One app, not
# `A : B`: Open MPI 5.0.7 segfaults on that (#328). The help page is in cli.sh.
# mpirun runs under demWatchdog.py, which stops a run silent for S seconds
# (exit 124). Exit 2 on a usage or case error; otherwise mpirun's status.
# Under a taskset fence, Open MPI's --bind-to core gets a pe-list of the fence's
# cores (#445), and every rank checks it was not bound outside the fence.

self="$(readlink -f -- "${BASH_SOURCE[0]}")"
PGF_ROOT="${PGF_ROOT:-$(cd "$(dirname "$self")/../.." && pwd)}"

dem_die() {
  echo "pgf dem run: $1" >&2
  exit 2
}

# Per-rank role switch: dem.sh --role NDEM SOLVER FENCE yade SCRIPT.py [args ...]; FENCE - for none
if [ "${1:-}" = --role ]; then
  ndem="$2" solver="$3" fence="$4"
  shift 4
  [ "$fence" = - ] || python3 "${self%/*}/cpuFence.py" check "$fence" || exit 2
  rank="${OMPI_COMM_WORLD_RANK:-${PMIX_RANK:-${PMI_RANK:-${SLURM_PROCID:-}}}}"
  [ -n "$rank" ] || dem_die "cannot find this process's MPI rank (no OMPI_COMM_WORLD_RANK, PMIX_RANK, PMI_RANK or SLURM_PROCID)"
  [ "$rank" -lt "$ndem" ] && exec "$@"
  exec "$solver" -parallel -mpi-split-by-appnum -mpi-threads
fi

dem_help() { exec "$PGF_ROOT/pgf" help dem; }

# dem_mpi_pin FLAGS... — under a fence, set pin to --map-by pe-list=<the fence's
# cores>:ordered when Open MPI is asked for --bind-to core without a --map-by.
dem_mpi_pin() {
  pin="" bind="" map=""
  while [ $# -gt 0 ]; do
    case "$1" in
    -bind-to | --bind-to) bind="${2:-}"; shift ;;
    -bind-to=* | --bind-to=*) bind="${1#*=}" ;;
    -map-by* | --map-by*) map=1 ;;
    esac
    shift
  done
  [ -n "$fence" ] && [ -n "$bind" ] && [ "${bind%%:*}" != none ] && [ -z "$map" ] || return 0
  [ "${bind%%:*}" = core ] && [ -n "$ompi" ] ||
    dem_die "--bind-to $bind under the CPU fence $fence: give --map-by too (pgf derives one only for Open MPI's --bind-to core; see pgf help dem)"
  local pes n
  pes="$(python3 "${self%/*}/cpuFence.py" pelist)" || dem_die "cannot list the cores of the CPU fence $fence"
  n="$(tr ',' '\n' <<<"$pes" | wc -l)"
  [ "$n" -ge "$np" ] || dem_die "--bind-to core needs $np cores, the CPU fence $fence has $n"
  pin="--map-by pe-list=$pes:ordered"
}

case "${1:-}" in
run) shift ;;
"" | -h | --help | help) dem_help ;;
*) echo "pgf: unknown dem command '$1' (see pgf help dem)" >&2; exit 2 ;;
esac

ndem=2 nfoam="" solver=porousGasificationFoam stall="${PGF_DEM_STALL_TIMEOUT:-600}"
while [ $# -gt 0 ]; do
  case "$1" in
  -ndem | -nfoam | -solver | --stall-timeout)
    [ -n "${2:-}" ] || dem_die "$1 needs a value"
    case "$1" in -ndem) ndem="$2" ;; -nfoam) nfoam="$2" ;; -solver) solver="$2" ;; *) stall="$2" ;; esac
    shift 2
    ;;
  --stall-timeout=*) stall="${1#*=}"; shift ;;
  -h | -help | --help) dem_help ;;
  -*) dem_die "unknown option $1 (see pgf help dem)" ;;
  *) break ;;
  esac
done
[ $# -ge 1 ] || dem_die "no Yade script given (see pgf help dem)"
[ -f "$1" ] || dem_die "Yade script $1 not found in $PWD"

if [ -z "$nfoam" ]; then
  [ -f system/decomposeParDict ] || dem_die "no system/decomposeParDict: give -nfoam"
  nfoam="$(foamDictionary -entry numberOfSubdomains -value system/decomposeParDict 2>/dev/null)" ||
    dem_die "cannot read numberOfSubdomains from system/decomposeParDict"
fi
case "$stall" in "" | *[!0-9]*) dem_die "--stall-timeout takes whole seconds, 0 for none (got '$stall')" ;; esac
case "$ndem$nfoam" in *[!0-9]*) dem_die "-ndem and -nfoam must be whole numbers (got $ndem, $nfoam)" ;; esac
[ "$ndem" -ge 1 ] && [ "$nfoam" -ge 1 ] || dem_die "-ndem and -nfoam must be at least 1"
# The solver always runs -parallel, so even one OpenFOAM rank reads processor0 (#328 D4).
[ -d "processor$((nfoam - 1))" ] && [ ! -d "processor$nfoam" ] ||
  dem_die "the case is not decomposed into $nfoam processor* directories (run decomposePar, numberOfSubdomains $nfoam)"

flags="" ompi=""
# An install without mpirun's help texts (a packed image, #452) gives no name for
# --version; ompi_info beside that mpirun still does.
mpi="$(command -v mpirun)"
if mpirun --version 2>&1 | grep -q "Open MPI\|OpenRTE" ||
  { [ -n "$mpi" ] && "${mpi%/*}/ompi_info" --version 2>/dev/null | grep -q "Open MPI"; }; then
  flags="--oversubscribe" ompi=1
  [ "$(id -u)" = 0 ] && flags="$flags --allow-run-as-root"
fi
np=$((ndem + nfoam))
fence="$(python3 "${self%/*}/cpuFence.py" fence)" || dem_die "cannot read this process's CPU fence"
# shellcheck disable=SC2086 # the flags are words
dem_mpi_pin $flags ${PGF_MPIRUN_FLAGS:-}
watch=()
[ "$stall" -eq 0 ] || watch=(python3 "${self%/*}/demWatchdog.py" "$stall" "${PGF_DEM_KILL_GRACE:-10}")
echo "pgf dem run: $ndem Yade + $nfoam OpenFOAM rank(s): mpirun -np $np $flags${pin:+ $pin} ${PGF_MPIRUN_FLAGS:-}" \
  "(stall timeout: $([ "$stall" -eq 0 ] && echo off || echo "$stall s"))${fence:+ (CPU fence: $fence)}"
# shellcheck disable=SC2086 # the flags are words
exec "${watch[@]}" mpirun $flags $pin ${PGF_MPIRUN_FLAGS:-} -np "$np" "$self" --role "$ndem" "$solver" "${fence:--}" yade "$@"
