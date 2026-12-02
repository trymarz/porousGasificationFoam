#!/bin/bash
# doc/README.md, the table of contents, lists every doc page:
# utilities/check-doc-toc.py checks it. Fake bashrc; nothing is built.

FAKE="$(mktemp -d "${TMPDIR:-/tmp}/pgf-fakefoam-XXXXXX")" || exit 2
: "${PGF_FOAM_BASHRC:=$FAKE/etc/bashrc}"
mkdir -p "$FAKE/etc" && : >"$FAKE/etc/bashrc"
. "$(dirname "${BASH_SOURCE[0]}")/toolingLib.sh"
trap 'rm -rf "$TEST_TMP" "$FAKE"' EXIT

check "doc/README.md lists every doc page (utilities/check-doc-toc.py)" \
    python3 "$PGF_ROOT/utilities/check-doc-toc.py"
finish
