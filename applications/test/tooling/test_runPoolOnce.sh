#!/bin/bash
# The regression drivers' --jobs pool runs each case once and numbers each [n/N]
# row once (#597), also where mkdir reports success to two callers, as in Ubuntu
# 26.04's uutils: a stand-in mkdir that always succeeds makes that certain.

. "$(dirname "${BASH_SOURCE[0]}")/toolingLib.sh"
. "$REGRESSION_DIR/tools/regressionLib.sh"

nCases=12 jobs=4
ids=() todo=()
for ((i = 0; i < nCases; i++)); do ids+=("group/case$i"); todo+=("$i"); done

mkdir -p "$TEST_TMP/bin"
printf '#!/bin/sh\nexec %s -p "$@"\n' "$(command -v mkdir)" >"$TEST_TMP/bin/mkdir"
chmod +x "$TEST_TMP/bin/mkdir"

# runs NAME — one pool run under $TEST_TMP/NAME; case 3 fails, the rest pass.
runs() {
    root="$TEST_TMP/$1"
    for i in "${ids[@]}"; do mkdir -p "$root/$i"; done
    runCase() { echo "${ids[$1]}" >>"$root/ran"; sleep 0.02; [ "$1" -ne 3 ]; }
    reg_run_pool "$jobs" "$root" ids todo runCase >"$root/rows" 2>&1
    sort "$root/ran" >"$root/ranSorted"
    grep -oE '\[ *[0-9]+/' "$root/rows" | tr -dc '0-9\n' | sort -n >"$root/numbers"
}
printf '%s\n' "${ids[@]}" | sort >"$TEST_TMP/once"
seq "$nCases" >"$TEST_TMP/numbers"

for name in system-mkdir always-succeeding-mkdir; do
    path="$PATH"
    [ "$name" = system-mkdir ] || PATH="$TEST_TMP/bin:$PATH"
    runs "$name"
    PATH="$path"
    check "$name: each case ran once" diff "$TEST_TMP/once" "$root/ranSorted"
    check "$name: rows are numbered 1 to $nCases, once each" diff "$TEST_TMP/numbers" "$root/numbers"
    check "$name: the failed case keeps its status" [ "$(reg_pool_status "$root/group/case3")" = 1 ]
    check "$name: a passed case keeps its status" [ "$(reg_pool_status "$root/group/case4")" = 0 ]
done

finish
