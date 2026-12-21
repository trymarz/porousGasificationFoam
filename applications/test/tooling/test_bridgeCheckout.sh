#!/bin/bash
# pgf build --yade compiles submodules/PgfDemBridge as checked out, so it must
# be the pinned commit (#518): at the pin and clean is OK; off the pin, dirty or
# not checked out fails, naming git submodule update --init.

. "$(dirname "${BASH_SOURCE[0]}")/toolingLib.sh"
. "$PGF_ROOT/utilities/pgf/coupling.sh"

g() { git -C "$TEST_TMP/$1" -c user.name=t -c user.email=t@t "${@:2}"; }
mkdir -p "$TEST_TMP/br/src" && g br init -q || die "git init failed"
echo "// v1" >"$TEST_TMP/br/src/a.hpp" && g br add -A && g br commit -qm v1
pin="$(g br rev-parse HEAD)"
echo "// v2" >"$TEST_TMP/br/src/a.hpp" && g br commit -qam v2
other="$(g br rev-parse HEAD)"

# A scratch PGF tree pinning $pin, the bridge cloned in place.
tree="$TEST_TMP/pgf"
mkdir -p "$tree/submodules" && git -C "$tree" init -q &&
    git -C "$tree" update-index --add --cacheinfo "160000,$pin,submodules/PgfDemBridge" || die "cannot pin"
msg() { PGF_ROOT="$tree" pgf_bridge_checkout_check; }

check "not checked out: FAIL" bash -c 'grep -q "^FAIL .*not checked out.*git submodule update --init submodules/PgfDemBridge" <<<"$1"' _ "$(msg)"
git clone -q "$TEST_TMP/br" "$tree/submodules/PgfDemBridge" && g pgf/submodules/PgfDemBridge checkout -q "$pin" || die "clone failed"
check "at the pin: OK" bash -c 'grep -q "^OK " <<<"$1"' _ "$(msg)"
g pgf/submodules/PgfDemBridge checkout -q "$other"
check "off the pin: FAIL naming both commits" \
    bash -c 'grep -q "^FAIL .*at ${2:0:10}, PGF pins ${3:0:10}; fix: git submodule update --init" <<<"$1"' _ "$(msg)" "$other" "$pin"
g pgf/submodules/PgfDemBridge checkout -q "$pin" && echo "// edit" >>"$tree/submodules/PgfDemBridge/src/a.hpp"
check "dirty on the pin: FAIL" bash -c 'grep -q "^FAIL .*local changes" <<<"$1"' _ "$(msg)"
finish
