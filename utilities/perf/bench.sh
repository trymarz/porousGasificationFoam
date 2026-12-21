#!/bin/bash
# Time one tutorial with profiling on (#511): bench.sh [options] <tutorial> <label>
#   -n N        repeats (default 3)
#   -e T        endTime override (a window); keep it a multiple of writeInterval
#   -p NP       run serially-written cases on NP ranks (decomposePar, scotch)
#   -c CPUS     taskset core list (default: all)
# Each repeat: pgf copy -> enable profiling + timeInfo -> run -> summarise.
# Results: $PGF_BENCH_ROOT (default ~/OpenFOAM/<user>-v2606/run/bench511)/<label>/
set -euo pipefail
here=$(cd "${0%/*}" && pwd); wt=$(cd "$here/../.." && pwd)
# PGF_BENCH_CHECKOUT: time another checkout (an older commit) with these scripts.
wt=${PGF_BENCH_CHECKOUT:-$wt}
reps=3 endT= np=1 cpus=
while getopts "n:e:p:c:" o; do
    case $o in n) reps=$OPTARG;; e) endT=$OPTARG;; p) np=$OPTARG;; c) cpus=$OPTARG;; *) exit 2;; esac
done
shift $((OPTIND-1))
tut=${1:?tutorial}; label=${2:?label}
root=${PGF_BENCH_ROOT:-$HOME/OpenFOAM/$USER-v2606/run/bench511}/$label
mkdir -p "$root"
cd "$wt"
# An older checkout refuses keys a newer pgf added to the user env.conf:
# hand it a copy without them (PGF_BENCH_DROP_KEYS, space-separated).
user_conf=${XDG_CONFIG_HOME:-$HOME/.config}/pgf/env.conf
if [ -n "${PGF_BENCH_DROP_KEYS:-}" ] && [ -f "$user_conf" ]; then
    mkdir -p "$root/.config/pgf"
    grep -vE "^($(tr ' ' '|' <<<"$PGF_BENCH_DROP_KEYS"))=" "$user_conf" > "$root/.config/pgf/env.conf" || true
    export XDG_CONFIG_HOME=$root/.config
fi

for r in $(seq 1 "$reps"); do
    out=$(./pgf copy "$tut" "bench-$label-r$r" --force 2>&1) || { echo "$out"; exit 1; }
    case_dir=$(grep -oE '(/|~)[^ ]*/bench-'"$label-r$r" <<<"$out" | head -1)
    case_dir=${case_dir/#\~/$HOME}
    [ -d "$case_dir" ] || { echo "$out"; exit 1; }
    python3 "$here/patchControlDict.py" "$case_dir/system/controlDict" "$endT"
    if [ "$np" -gt 1 ]; then
        printf 'FoamFile{version 2.0;format ascii;class dictionary;object decomposeParDict;}\nnumberOfSubdomains %s;\nmethod scotch;\n' \
            "$np" > "$case_dir/system/decomposeParDict"
    fi
    run=(./pgf run "$case_dir")
    if [ "$np" -gt 1 ]; then
        # Serial Allrun, but the solver on NP ranks: run the case's own setup, then mpirun.
        cat > "$case_dir/Allrun.bench" <<EOF
#!/bin/sh
cd "\${0%/*}" || exit
. "\${WM_PROJECT_DIR:?}/bin/tools/RunFunctions"
set -e
[ -f setupCase.py ] && python3 setupCase.py
runApplication blockMesh
runApplication decomposePar
runParallel \$(getApplication)
EOF
        chmod +x "$case_dir/Allrun.bench"
        run+=(Allrun.bench)
    fi
    [ -n "$cpus" ] && run=(taskset -c "$cpus" "${run[@]}")
    t0=$(date +%s.%N)
    rc=0; "${run[@]}" > "$root/run-r$r.out" 2>&1 || rc=$?
    t1=$(date +%s.%N)
    {
        echo "case=$case_dir"; echo "tutorial=$tut"; echo "repeat=$r"; echo "rc=$rc"
        echo "wall=$(echo "$t1 - $t0" | bc)"; echo "np=$np"; echo "cpus=${cpus:-all}"
        echo "endTime=${endT:-case}"; echo "commit=$(git rev-parse --short HEAD)"
        echo "governor=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2>/dev/null)"
        echo "host=$(hostname)"; echo "date=$(date -Is)"
        echo "load1=$(cut -d' ' -f1 /proc/loadavg)"
    } > "$root/meta-r$r.txt"
    python3 "$here/profileSummary.py" "$case_dir" > "$root/summary-r$r.tsv" || true
    echo "$label r$r rc=$rc wall=$(grep ^wall= "$root/meta-r$r.txt" | cut -d= -f2)s"
done
