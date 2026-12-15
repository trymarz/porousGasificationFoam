#!/bin/bash
# A case kept outside the tree reaches PGF only through $PGF_ROOT (#434; doc/case-guide.md,
# "Cases kept outside the tree"): each path it may use exists, foamTime reads such a case,
# and demGuard.sh stops a shell without the DEM build. Nothing is built or run.

FAKE="$(mktemp -d "${TMPDIR:-/tmp}/pgf-fakefoam-XXXXXX")" || exit 2
: "${PGF_FOAM_BASHRC:=$FAKE/etc/bashrc}"
mkdir -p "$FAKE/etc" && : >"$FAKE/etc/bashrc"
. "$(dirname "${BASH_SOURCE[0]}")/toolingLib.sh"
trap 'rm -rf "$TEST_TMP" "$FAKE"' EXIT

for f in pgf thermoData/solidThermoData utilities/py_utils/pyproject.toml \
    tutorials/cases/DEM_common/foamTime.py tutorials/cases/DEM_common/demGuard.sh; do
    check "\$PGF_ROOT/$f exists" [ -e "$PGF_ROOT/$f" ]
done

own="$TEST_TMP/elsewhere/myCase"
mkdir -p "$own/system"
printf 'FoamFile { version 2.0; object controlDict; }\nendTime 1; deltaT 0.1; writeControl runTime; writeInterval 0.5;\n' \
    >"$own/system/controlDict"
out="$(cd "$own" && PGF_ROOT="$PGF_ROOT" python3 -I -B -c '
import os, sys
sys.path.insert(0, os.path.join(os.environ["PGF_ROOT"], "tutorials", "cases", "DEM_common"))
import foamTime
t = foamTime.read()
print(f"{t.deltaT:g} {t.writeInterval:g} {t.endTime:g}")' 2>&1)"
check "foamTime, found through \$PGF_ROOT, reads a case outside the tree ($out)" [ "$out" = "0.1 0.5 1" ]

(cd "$own" && env -i PATH=/usr/bin:/bin sh -c '. "$1"' _ "$PGF_ROOT/tutorials/cases/DEM_common/demGuard.sh") \
    >/dev/null 2>"$TEST_TMP/err"
rc=$?
check "demGuard.sh stops a shell without the DEM build (rc=$rc)" [ "$rc" -eq 2 ]
check "  and names the fix: pgf run" grep -q "run this via: pgf run" "$TEST_TMP/err"

finish
