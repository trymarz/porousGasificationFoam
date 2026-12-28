#!/bin/bash
# pgf contract (#497): bedFeed.log refills are a feed, summed per interval in the
# chosen measure; malformed or foreign lines are ignored; no log, no feed. The mesh's
# solidFeed is read from the solver log, and the total ratio only given where 1 is
# its target (#547).

. "$(dirname "${BASH_SOURCE[0]}")/toolingLib.sh"
command -v uv >/dev/null || skip_test "no uv on PATH"

d="$(mktemp -d "$TEST_TMP/case-XXXXXX")"
printf 't 2.5 refill 2 0.5 remove 0\nnoise\nt 3 refill 1 1 remove 4\n' >"$d/bedFeed.log"
mkdir "$d/constant"
echo 'lambdaMode apparentVolume;' >"$d/constant/lambdaDict"
echo 'pyrolysisCoeffs { solidFeed { cellZone feed; Y { Ywood 0.9; Ymoisture 0.1; } } }' \
    >"$d/constant/pyrolysisProperties"
mkdir -p "$d/plain/constant"
echo 'interpolateUs true;' >"$d/plain/constant/lambdaDict"
echo 'pyrolysisCoeffs { }' >"$d/plain/constant/pyrolysisProperties"
# A run stopped at t 3 and resumed from t 2: the totals restart from zero, and
# what the first run fed after t 2 was thrown away with it.
feedLine() { echo "solid feed: cells = 1, mass = 1 kg, enthalpy = 1 J; run totals $1 kg, 9 J"; }
{
    echo 'Create mesh for time = 0'
    echo 'Time = 1'; feedLine 0.5
    echo 'Time = 2'; feedLine 1
    echo 'Time = 3'; feedLine 1.5
    echo "| $(feedLine 7)"
    echo 'Create mesh for time = 2'
    echo 'Time = 3'; feedLine 2
    echo 'Time = 4'; feedLine 2.5e+0
} >"$d/log.coupled"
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

import numpy as np
case, plain = sys.argv[2], sys.argv[2] + "/plain"
rho = {"wood": 600.0, "moisture": 1000.0}
rows = cc.mesh_feed_log(case + "/log.coupled")
print("meshfed", cc.mesh_fed(rows, 0, 2), cc.mesh_fed(rows, 1, 4), cc.mesh_fed(rows, 2, 2.5))
print("perkg", round(cc.mesh_feed(case, rho), 9), cc.mesh_feed(plain, rho))
print("modes", cc.lambda_mode(case), cc.lambda_mode(plain))
known = np.array([1.0, 2.0])
print("resized", cc.resized(np.array([2.0, 1.0, 1.0]), known), cc.resized(np.array([1.9]), known),
      cc.resized(np.array([4e-3]), np.array([np.float32(4e-3)])))
line = lambda reason, fed=2.0, measure="volume": cc.total_line(1.0, 2.0, 1.0, fed, reason, measure)
print(line(cc.no_ratio_reason("apparentVolume", True, False)))
print("area", line("", measure="area"))
print("nofeed", line("", None))
print("unknown", line(cc.no_ratio_reason("apparentVolume", True, True), None))
print("rate", line(cc.no_ratio_reason("constant", True, False)))
print("fixed", line(cc.no_ratio_reason("apparentVolume", False, False)))
PY
)"
echo "$out" | sed 's/^/    /'
check "two log lines read, noise ignored" grep -qx "log \[(2.5, \[0.5, 0.5\]), (3.0, \[1.0\])\]" <<<"$out"
check "feed over (0, 5] is 2 x 0.25 + 1 pi" grep -qx "all 1.5" <<<"$out"
check "the interval is open at its start" grep -qx "after 1.0" <<<"$out"
check "a case without bedFeed.log has no feed" grep -qx "none \[\]" <<<"$out"
check "mesh feed between two times, joined over a restart" grep -qx "meshfed 1.0 3.0 0.0" <<<"$out"
check "1 kg of feed is 0.9/600 + 0.1/1000 m3; none without solidFeed" grep -qx "perkg 0.0016 None" <<<"$out"
check "lambdaMode read, constant by default" grep -qx "modes apparentVolume constant" <<<"$out"
check "a changed radius is seen, a float32 copy is no change" grep -qx "resized False True False" <<<"$out"
check "the mesh feed counts in the ratio" grep -q "^  kinematics total: .* chi0 x mesh fed 2, ratio 1$" <<<"$out"
check "--measure area names its range" grep -q "^area .*ratio 1 (area: about 0.67 to 1 " <<<"$out"
check "no solidFeed: the ratio as before" grep -q "^nofeed .*chi0 x mesh lost 1, ratio 3$" <<<"$out"
check "solidFeed without --log: no ratio" grep -q "^unknown .*no ratio: solidFeed .*--log$" <<<"$out"
check "a rate mode: no ratio" grep -q "^rate .*no ratio: lambdaMode constant " <<<"$out"
check "constant radii: no ratio" grep -q "^fixed .*no ratio: no body radius " <<<"$out"
finish
