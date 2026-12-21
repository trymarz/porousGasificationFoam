#!/bin/bash
# pgf shell and pgf run find uv on the caller's PATH (#439): a case script can
# call uv, while the rest of the caller's PATH (here another tool beside uv)
# stays out. A nested pgf call finds it too; pgf doctor says which uv it found.

. "$(dirname "${BASH_SOURCE[0]}")/toolingLib.sh"

fake="$TEST_TMP/home-local-bin"
mkdir -p "$fake"
printf '#!/bin/sh\necho "uv 0.0.0-fake"\n' >"$fake/uv"
printf '#!/bin/sh\necho other\n' >"$fake/otherTool"
chmod +x "$fake/uv" "$fake/otherTool"

# A uv in the system directories (the CI image has one) comes first on pgf's PATH,
# so the checks for the caller's uv need a system without one.
if [ -z "$(PATH=/usr/local/bin:/usr/bin:/bin command -v uv)" ]; then
    out="$(PATH="$fake:$PATH" "$PGF" shell --bare -- uv --version 2>"$TEST_TMP/err")"
    check "uv --version runs the caller's uv (got: $out)" [ "$out" = "uv 0.0.0-fake" ]
    out="$(PATH="$fake:$PATH" "$PGF" shell --bare -c 'readlink -f "$(command -v uv)"' 2>/dev/null)"
    check "uv resolves to the caller's uv (got: $out)" [ "$out" = "$(readlink -f "$fake/uv")" ]
    out="$(PATH="$fake:$PATH" "$PGF" shell --bare -c 'command -v otherTool || echo none' 2>/dev/null)"
    check "the rest of the caller's PATH stays out (got: $out)" [ "$out" = none ]
    out="$(PATH="$fake:$PATH" "$PGF" shell --bare -c 'echo "${PATH##*:}"' 2>/dev/null)"
    check "uv's directory is last on PATH (got: $out)" [ "$out" = "$PGF_RUN_ROOT/tmp/pgf-uv" ]
    out="$(PATH="$fake:$PATH" "$PGF" shell --bare -c '"$PGF_ROOT/pgf" shell --bare -- uv --version' 2>/dev/null)"
    check "a nested pgf shell finds uv too (got: $out)" [ "$out" = "uv 0.0.0-fake" ]

    PATH="$fake:$PATH" "$PGF" doctor >"$TEST_TMP/doctor.out" 2>&1
    check "pgf doctor reports the uv it found" grep -q "OK   uv is $(readlink -f "$fake/uv") (0.0.0-fake)" "$TEST_TMP/doctor.out"
fi

# Without uv on the caller's PATH, uv stays missing and pgf doctor says so.
if [ -z "$(PATH=/usr/local/bin:/usr/bin:/bin command -v uv)" ]; then
    out="$(PATH=/usr/local/bin:/usr/bin:/bin "$PGF" shell --bare -c 'command -v uv || echo none' 2>/dev/null)"
    check "no uv on the caller's PATH, none inside (got: $out)" [ "$out" = none ]
    PATH=/usr/local/bin:/usr/bin:/bin "$PGF" doctor >"$TEST_TMP/doctor-none.out" 2>&1
    check "pgf doctor says no uv was found" grep -q "SKIP no uv on PATH" "$TEST_TMP/doctor-none.out"
fi

[ "$TEST_FAILURES" -eq 0 ] || { echo "--- stderr"; cat "$TEST_TMP/err"; echo "--- doctor"; cat "$TEST_TMP/doctor.out"; }
finish
