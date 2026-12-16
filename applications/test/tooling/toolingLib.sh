#!/bin/bash
# toolingLib.sh — shared helpers for the build/environment tooling tests.
#
# Source-only. Each test_*.sh in this directory sources it and runs alone:
#   PGF_FOAM_BASHRC=/path/to/OpenFOAM-v2606/etc/bashrc \
#   PGF_BUILD_ROOT=/scratch/pgf-builds  applications/test/tooling/test_<name>.sh
# PGF_BUILD_ROOT defaults to ${TMPDIR:-/tmp}/pgf-tooling-builds, so a test never
# builds into the default $WM_PROJECT_USER_DIR/pgf-builds. Exit 0 PASS, 1 FAIL,
# 2 ERROR (could not set the test up), 77 SKIP (a tool it needs is missing).

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    echo "toolingLib.sh is source-only" >&2
    exit 2
fi

set -u

TOOLING_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PGF_ROOT="$(cd "$TOOLING_DIR/../../.." && pwd -P)"
PGF="$PGF_ROOT/pgf"
BUILD_SH="$PGF_ROOT/utilities/pgf/build.sh"
PGF_LIB_TEST="$PGF_ROOT/utilities/pgf/test.sh"  # what pgf test runs

export PGF_BUILD_ROOT="${PGF_BUILD_ROOT:-${TMPDIR:-/tmp}/pgf-tooling-builds}"
if [ -z "${PGF_FOAM_BASHRC:-}" ] && [ -n "${WM_PROJECT_DIR:-}" ]; then
    export PGF_FOAM_BASHRC="$WM_PROJECT_DIR/etc/bashrc"
fi
[ -r "${PGF_FOAM_BASHRC:-}" ] || {
    echo "ERROR: set PGF_FOAM_BASHRC (or WM_PROJECT_DIR) to OpenFOAM's etc/bashrc" >&2
    exit 2
}

TEST_NAME="$(basename "$0" .sh)"
TEST_TMP="$(mktemp -d "${TMPDIR:-/tmp}/pgf-$TEST_NAME-XXXXXX")" || exit 2
TEST_FAILURES=0
# pgf's scratch (pgf-bin, TMPDIR, test runs) stays in the test's own dir, not the user's (#362).
export PGF_RUN_ROOT="$TEST_TMP/runs"
trap 'rm -rf "$TEST_TMP"' EXIT

pass() { echo "  PASS  $*"; }
fail() { echo "  FAIL  $*"; TEST_FAILURES=$((TEST_FAILURES + 1)); }
die()  { echo "  ERROR $*" >&2; exit 2; }
skip_test() { echo "$TEST_NAME: SKIP ($*)"; exit 77; }

# check <description> <command ...> — run a predicate and record the result.
check() {
    local what="$1"
    shift
    if "$@"; then pass "$what"; else fail "$what"; fi
}

finish() {
    if [ "$TEST_FAILURES" -eq 0 ]; then
        echo "$TEST_NAME: PASS"
        exit 0
    fi
    echo "$TEST_NAME: FAIL ($TEST_FAILURES check(s))"
    exit 1
}

# tree_sums <dir ...> — sha256 of every regular file below the dirs, sorted.
tree_sums() {
    local d
    for d in "$@"; do
        [ -d "$d" ] && find "$d" -type f -print0
    done | LC_ALL=C sort -z | xargs -0 -r sha256sum
}

# isolated_build [build.sh args] — build.sh --isolated under pgf exec --bare.
isolated_build() {
    "$PGF" exec --bare -- "$BUILD_SH" --isolated "$@"
}

tree_prefix() {
    "$PGF" exec --bare -- "$BUILD_SH" --print-prefix "$@" 2>/dev/null
}

default_user_dir() {
    "$PGF" exec --bare -- printenv PGF_DEFAULT_USER_DIR 2>/dev/null
}

REGRESSION_DIR="$PGF_ROOT/applications/test/regression"

# ensure_prefix — build (or reuse) this tree's --isolated prefix, quietly.
ensure_prefix() {
    isolated_build >"$TEST_TMP/ensure-prefix.log" 2>&1 ||
        { tail -30 "$TEST_TMP/ensure-prefix.log"; die "build.sh --isolated failed"; }
}

# tutorials_state — what git sees under tutorials/ (ignored files included) plus
#   a hash of the working-tree diff there and in applications/.
tutorials_state() {
    git -C "$PGF_ROOT" status --porcelain --ignored -- tutorials
    git -C "$PGF_ROOT" diff -- tutorials applications | sha1sum
}

# all_gone [-g] <pid ...> — wait up to PGF_GONE_WAIT s (default 5) until none of the
#   processes (-g: process groups) is alive. A zombie counts as gone: kill -0 still
#   succeeds on it while a late-reaping PID 1 has not collected it yet (#365).
all_gone() {
    local group=0 p end alive
    [ "${1:-}" = -g ] && { group=1; shift; }
    end=$(($(date +%s) + ${PGF_GONE_WAIT:-5}))
    while :; do
        alive=0
        for p in "$@"; do
            if [ "$group" -eq 1 ]; then
                ps -A -o pgid=,stat= | awk -v g="$p" '$1 == g && $2 !~ /^Z/ { f = 1 } END { exit !f }'
            else
                ps -o stat= -p "$p" 2>/dev/null | grep -qv '^Z'
            fi && { alive=1; break; }
        done
        [ "$alive" -eq 0 ] && return 0
        [ "$(date +%s)" -ge "$end" ] && return 1
        sleep 0.2
    done
}
