#!/bin/bash
# rectangleGasifierDEM/Allrun exits 1 when one of its checks fails (#593), names it,
# still runs the other checks and keeps every log. Stand-ins replace pgf, yade, the
# solver and the check scripts, so no run happens: this covers the script only.

. "$(dirname "${BASH_SOURCE[0]}")/toolingLib.sh"

root="$TEST_TMP/root" bin="$TEST_TMP/bin" case="$TEST_TMP/case"
mkdir -p "$root/tutorials/cases" "$bin" "$case"
cp -r "$PGF_ROOT/tutorials/cases/DEM_common" "$root/tutorials/cases/" &&
    cp "$PGF_ROOT/tutorials/cases/rectangleGasifierDEM/"{Allrun,filterLog.awk} "$case/" || die "cannot copy the case"
touch "$case/relaxedSpheres.txt"      # a resumed run: no mesh, no settling

stub() { { echo '#!/bin/sh'; cat; } >"$1" && chmod +x "$1"; }
stub "$bin/yade" </dev/null
stub "$bin/porousGasificationFoam" </dev/null
stub "$bin/ldd" <<<'echo liblambdaDotModel.so'      # what demGuard.sh looks for
stub "$root/pgf" <<'EOF'
case $1 in
    dem) echo 'Time = 0.1'; exit "${RC_dem:-0}" ;;
    contract) echo 'contract report'; echo 'contract error text' >&2; exit "${RC_contract:-0}" ;;
esac
EOF
for c in checkGas checkEnergy; do
    printf 'import os, sys\nprint("%s report")\nsys.exit(int(os.environ.get("RC_%s", 0)))\n' $c $c >"$case/$c.py"
done

# allrun [RC_x=N ...] — run Allrun with these exit codes; sets rc.
allrun() {
    rm -f "$case"/log.*
    env "$@" PATH="$bin:$PATH" PGF_ROOT="$root" "$case/Allrun" >"$TEST_TMP/out" 2>"$TEST_TMP/err"
    rc=$?
}
logs_kept() {
    grep -q 'contract report' "$case/log.contract" && grep -q 'checkGas report' "$case/log.checkGas" &&
        grep -q 'checkEnergy report' "$case/log.checkEnergy"
}

allrun RC_dem=0
check "every check passes: exit 0 (rc=$rc)" [ "$rc" -eq 0 ]
check "  every log written" logs_kept
check "  the reports are shown" grep -q 'checkEnergy report' "$TEST_TMP/out"
check "  nothing called failed" bash -c '! grep -q failed "$1"' _ "$TEST_TMP/err"

for c in contract checkGas checkEnergy; do
    allrun "RC_$c=2"
    check "$c fails: exit 1 (rc=$rc)" [ "$rc" -eq 1 ]
    check "  Allrun names it alone" grep -q "checks failed: $c (exit 2, log.$c)\$" "$TEST_TMP/err"
    check "  every log written" logs_kept
done
check "the error text of a check is in its log" grep -q 'contract error text' "$case/log.contract"

allrun RC_contract=2 RC_checkEnergy=1
check "two checks fail: both named" \
    grep -q 'contract (exit 2, log.contract) checkEnergy (exit 1, log.checkEnergy)$' "$TEST_TMP/err"

allrun RC_dem=3
check "the coupled run fails: exit 1, no checks (rc=$rc)" \
    bash -c '[ "$1" -eq 1 ] && [ ! -e "$2/log.contract" ]' _ "$rc" "$case"

[ "$TEST_FAILURES" -eq 0 ] || cat "$TEST_TMP/err"
finish
