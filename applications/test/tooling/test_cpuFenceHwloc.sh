#!/bin/bash
# cpuFence.py pelist rebuilds hwloc's logical core order from sysfs, for pgf dem
# run's --map-by pe-list (#445). hwloc-calc is the reference (#449): on the same
# fake sysfs trees (HWLOC_FSROOT) both must give the same core indices. Without
# hwloc-calc the test reports SKIP (exit 77).

. "$(dirname "${BASH_SOURCE[0]}")/toolingLib.sh"

hwloc_calc="$(command -v hwloc-calc)" || skip_test "no hwloc-calc; fix: sudo apt-get install hwloc-nox"
fencePy="$PGF_ROOT/utilities/pgf/cpuFence.py"

# mask LIST — a comma-separated CPU list as sysfs's hex mask.
mask() {
    local m=0 c
    for c in ${1//,/ }; do m=$((m | 1 << c)); done
    printf '%x\n' "$m"
}

# tree NAME PACKAGES CORE... — a fake root NAME/sys with the topology files hwloc reads:
#   each CORE lists one core's CPUs ("0,4": two threads), PACKAGES each package's
#   CPUs ("0,1 2,3"), all comma-separated.
tree() {
    local root="$TEST_TMP/$1" pkgs="$2" core c p n i=0 t
    shift 2
    for core in "$@"; do
        for c in ${core//,/ }; do
            t="$root/sys/devices/system/cpu/cpu$c/topology"
            mkdir -p "$t"
            for n in core_cpus thread_siblings; do
                echo "$core" >"$t/${n}_list"
                mask "$core" >"$t/$n"
            done
            n=0
            for p in $pkgs; do
                if [[ ",$p," == *",$c,"* ]]; then
                    echo "$p" | tee "$t/package_cpus_list" >"$t/core_siblings_list"
                    mask "$p" | tee "$t/package_cpus" >"$t/core_siblings"
                    echo "$n" >"$t/physical_package_id"
                fi
                n=$((n + 1))
            done
            echo "$i" >"$t/core_id"
            echo 0 >"$t/die_id"
        done
        i=$((i + 1))
    done
    for n in online possible present; do
        echo "0-$(($(echo "$@" | tr ' ,' '\n\n' | sort -n | tail -1)))" >"$root/sys/devices/system/cpu/$n"
    done
    printf '%s' "$root"
}

# hwloc ROOT CPUS — hwloc-calc's logical core indices of the cores in CPUS; -x86
#   keeps this machine's own CPUID out of the fake topology.
hwloc() {
    local r
    local -a ranges loc=()
    IFS=, read -ra ranges <<<"$2"
    for r in "${ranges[@]}"; do loc+=("pu:$r"); done
    HWLOC_FSROOT="$1" HWLOC_COMPONENTS=-x86 "$hwloc_calc" --physical-input --intersect core "${loc[@]}" 2>"$TEST_TMP/hwloc.err"
}

# same ROOT CPUS — cpuFence.py pelist and hwloc-calc agree on ROOT.
same() {
    local ours ref
    ours="$(PGF_SYSFS="$1/sys" python3 "$fencePy" pelist "$2")"
    ref="$(hwloc "$1" "$2")"
    [ -n "$ref" ] && [ ! -s "$TEST_TMP/hwloc.err" ] && [ "$ours" = "$ref" ] && return 0
    echo "    cpuFence.py: $ours; hwloc-calc: $ref $(tr '\n' ' ' <"$TEST_TMP/hwloc.err")"
    return 1
}

# 8 single-thread cores; package 0 holds CPUs 0,1,4,5, package 1 2,3,6,7 (test_pgfDemRun.sh).
a="$(tree split "0,1,4,5 2,3,6,7" 0 1 2 3 4 5 6 7)"
# 4 cores of 2 threads, siblings 0,4 1,5 2,6 3,7, one package.
b="$(tree smt "0,1,2,3,4,5,6,7" 0,4 1,5 2,6 3,7)"
# 2 packages of 2 two-thread cores, numbered across packages.
c="$(tree smt2 "0,2,4,6 1,3,5,7" 0,4 1,5 2,6 3,7)"
for cpus in 2,3,5 0-7 6 7,0; do
    check "split packages, CPUs $cpus" same "$a" "$cpus"
done
for cpus in 0-7 4 1,6 3,7; do
    check "two threads a core, CPUs $cpus" same "$b" "$cpus"
done
for cpus in 0-7 1 2,5 6-7; do
    check "two packages of two-thread cores, CPUs $cpus" same "$c" "$cpus"
done

finish
