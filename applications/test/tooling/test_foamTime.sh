#!/bin/bash
# The Yade scripts follow the solver's controlDict through DEM_common/foamTime.py
# (#328), without running either: every listed DEM case reads its times, write
# intervals convert to seconds, and --short-steps' edit of a staged copy is what
# Yade then follows, leaving the source case untouched. foamTime.py reads through
# foamDictionary (#449), so #include and $macros resolve as in the solver.

. "$(dirname "${BASH_SOURCE[0]}")/toolingLib.sh"
. "$REGRESSION_DIR/tools/regressionLib.sh"

HELPER_DIR="$PGF_ROOT/tutorials/cases/DEM_common"
SHORTEN="$REGRESSION_DIR/tools/shortenControlDict.py"

# times <caseDir> [fmt] — "deltaT writeInterval endTime" (fmt g; r for repr), or "ValueError: <message>".
times() {
    "$PGF" exec --bare -- python3 -I -B - "$HELPER_DIR" "$1" "${2:-g}" <<'PY' 2>/dev/null
import sys
sys.path.insert(0, sys.argv[1])
import foamTime
try:
    t = foamTime.read(sys.argv[2])
    f = repr if sys.argv[3] == "r" else lambda x: f"{x:g}"
    print(f(t.deltaT), f(t.writeInterval), f(t.endTime))
except ValueError as e:
    print(f"ValueError: {e}")
PY
}

reg_load_cases "$REGRESSION_DIR/cases_yade.list" DEM_CASES || die "cannot read cases_yade.list"
for c in "${DEM_CASES[@]}"; do
    check "$c: deltaT 1e-6, writes every 2e-4 s, ends at 0.002" \
        [ "$(times "$PGF_ROOT/$c")" = "1e-06 0.0002 0.002" ]
done

# fake_case <controlDict body> — a case dir holding only that controlDict.
fake_case() {
    local d
    d="$(mktemp -d "$TEST_TMP/case-XXXXXX")"
    mkdir "$d/system"
    printf 'FoamFile { version 2.0; object controlDict; }\n%s\n' "$1" >"$d/system/controlDict"
    printf '%s' "$d"
}
check "writeControl timeStep counts solver steps (5 x 0.1 s)" \
    [ "$(times "$(fake_case 'endTime 1; deltaT 0.1; writeControl timeStep; writeInterval 5;')")" = "0.1 0.5 1" ]
check "refuses writeControl cpuTime" \
    grep -q "^ValueError: .*writeControl cpuTime" <<<"$(times "$(fake_case 'endTime 1; deltaT 0.1; writeControl cpuTime; writeInterval 5;')")"
check "an undefined \$macro stops, with OpenFOAM's message naming it" \
    grep -q "^ValueError: .*failed: .*variable name dt " <<<"$(times "$(fake_case 'endTime 1; deltaT $dt; writeInterval 1;')")"
check "a non-numeric deltaT stops, naming deltaT" \
    grep -q "^ValueError: .*'deltaT' must be a number, got abc" <<<"$(times "$(fake_case 'endTime 1; deltaT abc; writeInterval 1;')")"
check "a missing endTime stops, naming endTime" \
    grep -q "^ValueError: .*'endTime' must be a number, got None" <<<"$(times "$(fake_case 'deltaT 0.1; writeInterval 1;')")"
check "a \$macro deltaT is expanded" \
    [ "$(times "$(fake_case 'dt 0.1; endTime 1; deltaT $dt; writeInterval 1;')")" = "0.1 0.1 1" ]
inc="$(fake_case '#include "times"
endTime 1; writeControl timeStep; writeInterval 4;')"
printf 'deltaT 0.25;\n' >"$inc/system/times"
check "a deltaT from an #include'd file is read (4 x 0.25 s)" [ "$(times "$inc")" = "0.25 1 1" ]
check "deltaT keeps every digit, not foamDictionary's default 6" \
    [ "$(times "$(fake_case 'endTime 1; deltaT 1.234567891234e-6; writeControl runTime; writeInterval 0.5;')" r)" = "1.234567891234e-06 0.5 1.0" ]

# exchange CASE — the seconds between two exchanges, or "ValueError: <message>".
exchange() {
    "$PGF" exec --bare -- python3 -I -B - "$HELPER_DIR" "$1" <<'PY' 2>/dev/null
import sys
sys.path.insert(0, sys.argv[1])
import foamTime
try:
    print(f"{foamTime.read(sys.argv[2]).exchangeInterval:g}")
except ValueError as e:
    print(f"ValueError: {e}")
PY
}
# every_case <exchangeEvery line> — deltaT 5e-4, writes every 1 s.
every_case() {
    local d
    d="$(fake_case 'endTime 2; deltaT 5e-4; writeControl adjustableRunTime; writeInterval 1;')"
    mkdir "$d/constant"
    printf 'FoamFile { version 2.0; object lambdaDict; }\n%s\n' "$1" >"$d/constant/lambdaDict"
    printf '%s' "$d"
}
check "without exchangeEvery the exchange interval is deltaT" [ "$(exchange "$(every_case '')")" = "0.0005" ]
check "exchangeEvery 20 makes it 20 deltaT" [ "$(exchange "$(every_case 'exchangeEvery 20;')")" = "0.01" ]
check "refuses a write between two exchanges (exchangeEvery 30)" \
    grep -q "^ValueError: .*writeInterval 1 s is not a multiple" <<<"$(exchange "$(every_case 'exchangeEvery 30;')")"
for n in 0 -2 1.5; do
    check "refuses exchangeEvery $n" \
        grep -q "^ValueError: .*'exchangeEvery' must be a whole number" <<<"$(exchange "$(every_case "exchangeEvery $n;")")"
done

# time_dirs CASE — the solver's written times, from timeDirs().
time_dirs() {
    PYTHONPATH="$PGF_ROOT/tutorials/cases/DEM_common" python3 -c \
        'import foamTime, sys; print(*foamTime.timeDirs(sys.argv[1]))' "$1"
}
mkdir -p "$TEST_TMP/ranks/0" "$TEST_TMP/ranks/0.5" "$TEST_TMP/ranks/processor0/0"
check "one solver rank: the times are the case's, not processor0's" [ "$(time_dirs "$TEST_TMP/ranks")" = "0.0 0.5" ]
mkdir -p "$TEST_TMP/ranks/processor0/0.75" "$TEST_TMP/ranks/processor1"
check "several solver ranks: the times are processor0's" [ "$(time_dirs "$TEST_TMP/ranks")" = "0.0 0.75" ]

before="$(git -C "$PGF_ROOT" diff -- tutorials | sha1sum)"
dem="tutorials/cases/MicroTGA-DEM_lambdaDotOff"
staged="$(reg_stage_case "$PGF_ROOT" "$dem" "$TEST_TMP/dem")" || die "cannot stage $dem"
"$PGF" exec --bare -- python3 "$SHORTEN" "$staged/system/controlDict" 200 \
    >"$TEST_TMP/shorten.log" 2>&1
rc=$?
check "shortenControlDict.py edits the copy (rc=$rc)" [ "$rc" -eq 0 ]
check "the shortened copy ends after 200 steps and writes every 100" \
    [ "$(times "$staged")" = "1e-06 0.0001 0.0002" ]
check "the source case is unchanged" [ "$(times "$PGF_ROOT/$dem")" = "1e-06 0.0002 0.002" ]
check "source tutorials/ unchanged" [ "$before" = "$(git -C "$PGF_ROOT" diff -- tutorials | sha1sum)" ]

"$REGRESSION_DIR/tools/runDEMCase.sh" "$PGF_ROOT/$dem" --short-steps 200 \
    >"$TEST_TMP/no-copy.log" 2>&1
rc=$?
check "runDEMCase.sh refuses --short-steps without --run-dir (rc=$rc)" [ "$rc" -eq 2 ]
"$REGRESSION_DIR/tools/runDEMCase.sh" "$PGF_ROOT/$dem" --nsteps 200 \
    >"$TEST_TMP/nsteps.log" 2>&1
rc=$?
check "runDEMCase.sh rejects the removed --nsteps (rc=$rc)" [ "$rc" -eq 2 ]

[ "$TEST_FAILURES" -eq 0 ] || cat "$TEST_TMP/shorten.log"
finish
