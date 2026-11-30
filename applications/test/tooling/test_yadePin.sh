#!/bin/bash
# The yade binary against the yade-pgf pin (#264 PR 4): built from the pin, or
# carrying the pin's mpy.py, is OK; another commit with the same coupling API, or
# no commit, warns (fails for pgf test dem); another API fails everywhere.

. "$(dirname "${BASH_SOURCE[0]}")/toolingLib.sh"
. "$PGF_ROOT/utilities/pgf/coupling.sh"
export XDG_CACHE_HOME="$TEST_TMP/cache"

g() { git -C "$TEST_TMP/fy" -c user.name=t -c user.email=t@t "$@"; }
c="$TEST_TMP/fy/pkg/openfoam"
mkdir -p "$c" "$TEST_TMP/fy/py" && g init -q || die "git init failed"
echo "// api 1" >"$c/PgfCoupling.hpp" && echo "# mpy old" >"$TEST_TMP/fy/py/mpy.py" && g add -A && g commit -qm old
old="$(g rev-parse HEAD)"
echo "# mpy pin" >"$TEST_TMP/fy/py/mpy.py" && g add -A && g commit -qm pin
pin="$(g rev-parse HEAD)"
echo "// not the API" >"$TEST_TMP/fy/README" && g add -A && g commit -qm docs
same="$(g rev-parse HEAD)"
echo "// api 2" >"$c/PgfCoupling.hpp" && g add -A && g commit -qm api
other="$(g rev-parse HEAD)"
g checkout -q "$pin"

# A scratch PGF tree whose index pins $pin.
tree="$TEST_TMP/pgf"
mkdir -p "$tree" && git -C "$tree" init -q &&
    git -C "$tree" update-index --add --cacheinfo "160000,$pin,submodules/yade-pgf" || die "cannot pin"

# fake_yade COMMIT — a yade whose -v names COMMIT (none if empty).
fake_yade() {
    local f="$TEST_TMP/yade-${1:-none}"
    printf '#!/bin/sh\necho "Yade 2026.1%s"\n' "${1:+-git-${1:0:7}}" >"$f" && chmod +x "$f"
    printf '%s' "$f"
}
level() { PGF_ROOT="$tree" pgf_yade_check "$(fake_yade "$1")" "$TEST_TMP/fy" | cut -c1-4 | tr -d ' '; }
msg() { PGF_ROOT="$tree" pgf_yade_check "$1" "$TEST_TMP/fy"; }

check "built from the pin: OK" [ "$(level "$pin")" = OK ]
check "an older commit, same API: WARN" [ "$(level "$old")" = WARN ]
check "  naming both commits and how far apart" \
    bash -c 'grep -q "^WARN yade .* built from yade-pgf ${2:0:7}, 1 commit older than the pin ${3:0:10}.*fix: build yade at yade-pgf ${3:0:10}.*pgf config set YADE_BIN=" <<<"$1"' \
    _ "$(msg "$(fake_yade "$old")")" "$old" "$pin"
check "another commit, same API: WARN" [ "$(level "$same")" = WARN ]
check "another API: FAIL" [ "$(level "$other")" = FAIL ]
check "a commit the trunk lacks: WARN" [ "$(level deadbeefdeadbeef)" = WARN ]
check "no commit reported: WARN" [ "$(level "")" = WARN ]
PGF_ROOT="$tree" pgf_yade_check "$(fake_yade "$other")" "$TEST_TMP/fy" >/dev/null
check "FAIL returns 1" [ $? -eq 1 ]

# pgf test dem asks for the pin (PGF_YADE_PIN_REQUIRED=1): off it or unknown
# fails, unless PGF_YADE_OFF_PIN=1.
strict() { PGF_YADE_PIN_REQUIRED=1 PGF_ROOT="$tree" pgf_yade_check "$(fake_yade "$1")" "$TEST_TMP/fy"; }
out="$(strict "$old")"
check "required pin: an older commit FAILs, returning 1" [ $? -eq 1 ]
check "  saying the baselines need the pin" grep -q "^FAIL .*older than the pin.*dem baselines need yade at the pin" <<<"$out"
check "required pin: the pin is OK" [ "$(strict "$pin" | cut -c1-2)" = OK ]
check "required pin: no commit FAILs" [ "$(strict "" | cut -c1-4)" = FAIL ]
out="$(PGF_YADE_OFF_PIN=1 strict "$old")"
check "PGF_YADE_OFF_PIN=1: a WARN that names it, returning 0" \
    bash -c '[ "$1" -eq 0 ] && grep -q "^WARN .*older than the pin.*PGF_YADE_OFF_PIN=1" <<<"$2"' _ $? "$out"

# The mpy.py installed beside yade decides when yade -v disagrees with it.
installed() { # installed NAME VERSION-COMMIT MPY-TEXT — prefix/bin/yade-NAME and its py/yade/mpy.py
    local p="$TEST_TMP/inst-$1" lib
    lib="$p/lib/x86_64-linux-gnu/yade-$1/py/yade"
    mkdir -p "$p/bin" "$lib" && echo "$3" >"$lib/mpy.py"
    printf '#!/bin/sh\necho "Yade version: 2026.1%s"\n' "${2:+.git-${2:0:7}}" >"$p/bin/yade-$1" && chmod +x "$p/bin/yade-$1"
    printf '%s' "$p/bin/yade-$1"
}
out="$(msg "$(installed a "$old" "# mpy pin")")"
check "the pin's mpy.py under an older version string: OK, saying so" \
    grep -q "^OK   yade .* has the mpy.py of the pinned yade-pgf ${pin:0:10}; its version names ${old:0:7}" <<<"$out"
check "the pin's mpy.py and no version: OK" [ "$(msg "$(installed b "" "# mpy pin")" | cut -c1-2)" = OK ]
out="$(msg "$(installed c "$pin" "# mpy old")")"
check "the pin's version but another mpy.py: WARN" grep -q "^WARN yade .* says it is the pinned .*mpy.py differs" <<<"$out"

# The commit is cached per binary: a second call does not run yade.
y="$(fake_yade "$pin")"
first="$(pgf_yade_commit "$y")"
printf '#!/bin/sh\nexit 1\n' >"$TEST_TMP/broken" && chmod +x "$TEST_TMP/broken"
touch -r "$y" "$TEST_TMP/broken"
check "the commit is read from yade -v" [ "$first" = "${pin:0:7}" ]
check "and cached" [ "$(pgf_yade_commit "$y")" = "${pin:0:7}" ]

# pgf exec --yade refuses a yade with another coupling API.
prefix="$TEST_TMP/prefix"
mkdir -p "$prefix/bin" "$prefix/lib"
printf '#!/bin/sh\n' >"$prefix/bin/porousGasificationFoam" && chmod +x "$prefix/bin/porousGasificationFoam"
echo '{"variant": "yade1"}' >"$prefix/.pgf-build.json"
YADE_TRUNK="$TEST_TMP/fy" YADE_BIN="$(fake_yade "$other")" "$PGF" exec --prefix "$prefix" --yade -- true 2>"$TEST_TMP/err"
rc=$?
# This checkout's pin is not in the fake trunk, so the API comparison decides.
check "pgf exec --yade exits 2 on another coupling API (rc=$rc)" [ "$rc" -eq 2 ]
check "and says why" grep -q "coupling API differs" "$TEST_TMP/err"
YADE_TRUNK="$TEST_TMP/fy" YADE_BIN="$(fake_yade "$same")" "$PGF" exec --prefix "$prefix" --yade -- true 2>"$TEST_TMP/err"
check "pgf exec --yade runs with a warning on a commit-only difference" \
    bash -c '[ "$1" -eq 0 ] && grep -q "WARN yade .* not the pin.*DEM results may differ" "$2"' _ $? "$TEST_TMP/err"

# pgf status shows the yade DEM runs would use, off the pin as a WARN.
YADE_TRUNK="$TEST_TMP/fy" YADE_BIN="$(fake_yade deadbeefdeadbeef)" PGF_COLOR=never "$PGF" status >"$TEST_TMP/status.out" 2>&1
check "pgf status warns about a yade off the pin, with the fix" \
    bash -c 'grep -q "^  WARN yade .* not the pin" "$1" && grep -q "fix: build yade at yade-pgf" "$1"' _ "$TEST_TMP/status.out"

# pgf test dem refuses a yade off the pin before it builds anything.
export PGF_TIERS_CONF="$TEST_TMP/tiers.conf" XDG_STATE_HOME="$TEST_TMP/state"
echo 'pgf_tier dem Allrun.yade yade1 1 - "--yade --mpi loopback" - "-"' >"$PGF_TIERS_CONF"
YADE_BIN="$(fake_yade deadbeefdeadbeef)" PGF_COLOR=never "$PGF" test dem --run-root "$TEST_TMP/demrun" >"$TEST_TMP/dem.out" 2>&1
rc=$?
check "pgf test dem exits 2 on a yade off the pin (rc=$rc)" [ "$rc" -eq 2 ]
check "  with one FAIL line naming both commits" grep -q "^  FAIL yade .* built from yade-pgf deadbee, not the pin $(pgf_coupling_pin | cut -c1-10)" "$TEST_TMP/dem.out"
check "  the fix" grep -q "fix: build yade at yade-pgf .*pgf config set YADE_BIN=" "$TEST_TMP/dem.out"
check "  and the escape hatch" grep -q "PGF_YADE_OFF_PIN=1 pgf test dem" "$TEST_TMP/dem.out"
check "  having built and recorded nothing" bash -c '[ ! -e "$1" ] && [ ! -e "$2" ]' _ "$TEST_TMP/demrun" "$TEST_TMP/state/pgf/runs/last/dem.json"

# doctor --yade (#280): a trunk off the pin, from the environment, or the
# checkout's own submodule off its pin each warn.
. "$PGF_ROOT/utilities/pgf/commands.sh"
_r() { echo "$1 $2"; }
declare -A PGF_CONF_SRC=()
check "a trunk at the pin: no warning" [ -z "$(PGF_ROOT="$tree" pgf_trunk_pin_check "$TEST_TMP/fy")" ]
g checkout -q "$same"
check "a trunk off the pin warns with both commits" \
    bash -c 'grep -q "^WARN YADE_TRUNK is at ${2:0:10}, the submodule pin is ${3:0:10}" <<<"$1"' \
    _ "$(PGF_ROOT="$tree" pgf_trunk_pin_check "$TEST_TMP/fy")" "$same" "$pin"
PGF_CONF_SRC[YADE_TRUNK]=env
check "a trunk from the environment warns and says how to find the export" \
    bash -c 'grep -q "^WARN YADE_TRUNK=.* comes from the environment.*grep -n YADE_TRUNK" <<<"$1"' \
    _ "$(PGF_ROOT="$tree" pgf_doctor_trunk_source "$TEST_TMP/fy")"
PGF_CONF_SRC[YADE_TRUNK]=checkout
mkdir -p "$tree/submodules" && git -c advice.detachedHead=false clone -q "$TEST_TMP/fy" "$tree/submodules/yade-pgf" &&
    git -C "$tree/submodules/yade-pgf" -c advice.detachedHead=false checkout -q "$other" || die "cannot clone the submodule"
g checkout -q "$pin"
check "the checkout's own submodule off its pin warns, with the fix" \
    bash -c 'grep -q "^WARN submodules/yade-pgf is at ${2:0:10}, off its pin.*git submodule update" <<<"$1"' \
    _ "$(PGF_ROOT="$tree" pgf_doctor_trunk_source "$TEST_TMP/fy")" "$other"
check "  also when it is the trunk itself" \
    bash -c 'grep -q "^WARN submodules/yade-pgf is at" <<<"$1"' \
    _ "$(PGF_ROOT="$tree" pgf_trunk_pin_check "$tree/submodules/yade-pgf")"

# The PgfDemBridge yade was built against (yade -v: bridge-XXXX, #354) against PGF's pin.
bpin=a0c549b980c1332534fbf41c1e8220770813fd1b
git -C "$tree" update-index --add --cacheinfo "160000,$bpin,submodules/PgfDemBridge" || die "cannot pin the bridge"
bridged() { # bridged BRIDGE — a yade whose -v names BRIDGE (none if empty)
    local f="$TEST_TMP/yade-bridge-${1:-none}"
    printf '#!/bin/sh\necho "Yade 2026.1-git-%s%s"\n' "${pin:0:7}" "${1:+-bridge-$1}" >"$f" && chmod +x "$f"
    printf '%s' "$f"
}
bline() { PGF_ROOT="$tree" pgf_yade_bridge_check "$(bridged "$1")"; }
check "bridge at PGF's pin: OK" grep -q "^OK   yade .* PgfDemBridge ${bpin:0:10}" <<<"$(bline "${bpin:0:7}")"
check "another bridge: FAIL naming both" grep -q "^FAIL yade .* PgfDemBridge 1234567, PGF pins ${bpin:0:10}; fix: .*-DPGFDEMBRIDGE_DIR=" <<<"$(bline 1234567)"
check "no bridge in yade -v: WARN to rebuild" grep -q "^WARN yade .* does not name its PgfDemBridge.*-DPGFDEMBRIDGE_DIR=" <<<"$(bline "")"
check "the commit still reads as the yade-pgf pin" [ "$(pgf_yade_commit "$(bridged "${bpin:0:7}")")" = "${pin:0:7}" ]

[ "$TEST_FAILURES" -eq 0 ] || { echo "--- last stderr"; cat "$TEST_TMP/err" "$TEST_TMP/dem.out"; }
finish
