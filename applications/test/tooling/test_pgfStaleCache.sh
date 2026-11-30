#!/bin/bash
# Two builds of one checkout against different OpenFOAM trees (#360): the second
# fails in make, and pgf build names the stale in-tree cache and the fix, and
# cleans nothing on its own. Fake trees and a fake wmake; nothing compiles.

FAKE="$(mktemp -d "${TMPDIR:-/tmp}/pgf-fakefoam-XXXXXX")" || exit 2
: "${PGF_FOAM_BASHRC:=$FAKE/etc/bashrc}"
mkdir -p "$FAKE/etc" && : >"$FAKE/etc/bashrc"
. "$(dirname "${BASH_SOURCE[0]}")/toolingLib.sh"
OPTS=pgfTest360   # a WM_OPTIONS of its own, so no real cache is touched
trap 'rm -rf "$TEST_TMP" "$FAKE"; find "$PGF_ROOT" -path "*/Make/$OPTS" -prune -exec rm -rf {} +' EXIT

# Tree A has the header (like v2406's Scalar.H); tree B lacks it.
for t in A B; do mkdir -p "$TEST_TMP/foam$t/src/OpenFOAM/lnInclude"; done
: >"$TEST_TMP/foamA/src/OpenFOAM/lnInclude/Scalar.H"

# The fake wmake behaves like make on a .dep: a listed header that is gone stops it.
mkdir -p "$TEST_TMP/bin"
cat >"$TEST_TMP/bin/wmake" <<'EOF'
#!/bin/sh
d="Make/$WM_OPTIONS"; mkdir -p "$d"
if [ -f "$d/x.C.dep" ] && [ ! -e "$WM_PROJECT_DIR/src/OpenFOAM/lnInclude/Scalar.H" ]; then
    echo "make: *** No rule to make target '$WM_PROJECT_DIR/src/OpenFOAM/lnInclude/Scalar.H', needed by '$d/x.C.dep'.  Stop."
    exit 2
fi
printf '$(OBJECTS_DIR)/x.C.dep: \\\n$(WM_PROJECT_DIR)/src/OpenFOAM/lnInclude/Scalar.H \\\n' >"$d/x.C.dep"
EOF
chmod +x "$TEST_TMP/bin/wmake"

# fb TREE ARGS — build.sh against fake tree TREE.
fb() {
    local tree=$1; shift
    env -i PATH="$TEST_TMP/bin:/usr/bin:/bin" HOME="$TEST_TMP" TMPDIR="$TEST_TMP" \
        WM_PROJECT_DIR="$TEST_TMP/foam$tree" WM_OPTIONS=$OPTS WM_PROJECT_VERSION=v2606 \
        FOAM_USER_LIBBIN="$TEST_TMP/u/lib" FOAM_USER_APPBIN="$TEST_TMP/u/bin" \
        "$BUILD_SH" --prefix "$TEST_TMP/pre$tree" "$@"
}
targets=(--libs-only --no-DEM --no-thermophysicalModels)
dep="$PGF_ROOT/porousGasificationMedia/pyrolysisModels/Make/$OPTS/x.C.dep"

fb A "${targets[@]}" >"$TEST_TMP/out" 2>&1
rc=$?
check "a build against tree A exits 0 (rc=$rc)" [ "$rc" -eq 0 ]
check "  and gives no stale-cache hint" bash -c '! grep -q "another OpenFOAM tree" "$1"' _ "$TEST_TMP/out"
check "staleDeps.py finds nothing against tree A" \
    test -z "$(python3 "$PGF_ROOT/utilities/pgf/staleDeps.py" "$TEST_TMP/foamA" "$PGF_ROOT" | grep "/$OPTS")"

fb B "${targets[@]}" >"$TEST_TMP/out" 2>&1
rc=$?
check "the same checkout against tree B fails (rc=$rc)" [ "$rc" -eq 1 ]
check "  names the stale cache" \
    grep -q "FAIL the in-tree wmake cache was built against another OpenFOAM tree" "$TEST_TMP/out"
check "  with each stale target and a missing header" \
    grep -q "^    porousGasificationMedia/pyrolysisModels/Make/$OPTS: .*/foamB/src/OpenFOAM/lnInclude/Scalar.H$" "$TEST_TMP/out"
check "  and the fix" grep -q "FAIL fix: pgf build clean, then pgf build again" "$TEST_TMP/out"
check "  and cleans nothing on its own" [ -f "$dep" ]

find "$PGF_ROOT" -path "*/Make/$OPTS" -prune -exec rm -rf {} +
fb B "${targets[@]}" >"$TEST_TMP/out" 2>&1
rc=$?
check "after a clean, the build against tree B exits 0 (rc=$rc)" [ "$rc" -eq 0 ]

finish
