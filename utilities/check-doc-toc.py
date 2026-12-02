#!/usr/bin/env python3
"""check-doc-toc.py — check that doc/README.md, the table of contents, lists every page.

Each doc/*.md page (and CONTRIBUTING.md) must have a page line "- [label](page.md)"
there, and every page line must point to an existing file. Exit 1 otherwise.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC = os.path.join(ROOT, "doc")
TOC = os.path.join(DOC, "README.md")
PAGE = re.compile(r"^- \[[^\]]+\]\(([^)#\s]+\.md)\)")


def main():
    if sys.argv[1:]:
        sys.exit("usage: utilities/check-doc-toc.py")
    with open(TOC) as f:
        listed = [m.group(1) for m in map(PAGE.match, f) if m]
    linked = {os.path.normpath(os.path.join(DOC, p)) for p in listed}
    pages = {os.path.join(DOC, p) for p in os.listdir(DOC) if p.endswith(".md") and p != "README.md"}
    pages.add(os.path.join(ROOT, "CONTRIBUTING.md"))
    errors = [f"not in doc/README.md: {os.path.relpath(p, ROOT)}" for p in sorted(pages - linked)]
    errors += [f"doc/README.md links a missing page: {p}" for p in listed
               if not os.path.isfile(os.path.normpath(os.path.join(DOC, p)))]
    for e in errors:
        print(e, file=sys.stderr)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
