#!/usr/bin/env python3
"""staleDeps.py FOAM_DIR ROOT — list the in-tree wmake caches that name a missing file (#360).

wmake keeps the objects and .dep files of code outside the OpenFOAM tree in the
checkout, Make/<WM_OPTIONS>/. A .dep names each header as $(WM_PROJECT_DIR)/...;
built against another OpenFOAM (e.g. v2406 has Scalar.H, v2606 does not), it can
name a header the current tree lacks, and make stops with "No rule to make target".
Prints one "<Make/WM_OPTIONS dir relative to ROOT>\t<first missing path>" line per
such cache; read-only, cleans nothing. Exit 0 always (2 on bad arguments).
"""
import os
import sys


def missing_in(dep, foam, cache):
    """First header DEP names that does not exist, or None."""
    base = os.path.dirname(os.path.dirname(os.path.dirname(dep)))  # the target dir
    with open(dep, errors="replace") as f:
        for line in f:
            tok = line.strip().rstrip("\\").strip()
            if not tok or tok.startswith("#") or tok.endswith(":") or tok.startswith("$(OBJECTS_DIR)"):
                continue
            if tok.startswith("$(WM_PROJECT_DIR)/"):
                path = foam + tok[len("$(WM_PROJECT_DIR)"):]
            elif tok.startswith("$("):
                continue  # another make variable: not ours to resolve
            else:
                path = os.path.normpath(os.path.join(base, tok))
            if path not in cache:
                cache[path] = os.path.exists(path)
            if not cache[path]:
                return path
    return None


def main(argv):
    if len(argv) != 3:
        print(__doc__.splitlines()[0], file=sys.stderr)
        return 2
    foam, root = argv[1].rstrip("/"), argv[2]
    cache = {}
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if not x.startswith("."))
        if os.path.basename(os.path.dirname(d)) != "Make":
            continue
        for name in sorted(files):
            if name.endswith(".dep"):
                miss = missing_in(os.path.join(d, name), foam, cache)
                if miss:
                    print(f"{os.path.relpath(d, root)}\t{miss}")
                    break
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
