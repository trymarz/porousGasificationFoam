#!/bin/bash
# pgf contract (#497): bedFeed.log refills are a feed, summed per interval in the
# chosen measure; malformed or foreign lines are ignored; no log, no feed.

. "$(dirname "${BASH_SOURCE[0]}")/toolingLib.sh"
command -v uv >/dev/null || skip_test "no uv on PATH"

d="$(mktemp -d "$TEST_TMP/case-XXXXXX")"
printf 't 2.5 refill 2 0.5 remove 0\nnoise\nt 3 refill 1 1 remove 4\n' >"$d/bedFeed.log"
out="$("$PGF" shell --bare -- uv run --project "$PGF_ROOT/utilities/py_utils" \
    python -I -B - "$PGF_ROOT/utilities" "$d" <<'PY' 2>&1
import math, sys
sys.path.insert(0, sys.argv[1])
import contractCheck as cc
log = cc.feed_log(sys.argv[2])
area = lambda r: math.pi * r * r
print("log", log)
print("all", round(cc.fed(log, 0, 5, area) / math.pi, 6))
print("after", round(cc.fed(log, 2.5, 5, area) / math.pi, 6))
print("none", cc.feed_log(sys.argv[1]))
PY
)"
echo "$out" | sed 's/^/    /'
check "two log lines read, noise ignored" grep -qx "log \[(2.5, \[0.5, 0.5\]), (3.0, \[1.0\])\]" <<<"$out"
check "feed over (0, 5] is 2 x 0.25 + 1 pi" grep -qx "all 1.5" <<<"$out"
check "the interval is open at its start" grep -qx "after 1.0" <<<"$out"
check "a case without bedFeed.log has no feed" grep -qx "none \[\]" <<<"$out"
finish
