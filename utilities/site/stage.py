#!/usr/bin/env python3
"""Stage the Markdown in doc/ for the documentation site (mkdocs.yml).

The Markdown is written for GitHub. Zensical runs no MkDocs hooks, so this
script writes a copy the site can build unchanged, in .site-docs/:
- the repository README becomes the home page, doc/README.md the contents
  page, and CONTRIBUTING.md a page of its own;
- links that leave doc/ (sources, tutorial cases) point to GitHub;
- HTML blocks (<details>, the README's centred header) get markdown="1",
  so the Markdown inside them renders as it does on GitHub.
The HTML-level steps are in pgf_markdown.py. Run it before every build.
"""

import re
import sys
from pathlib import Path

REPO_URL = "https://github.com/trymarz/porousGasificationFoam"
ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "doc"
OUT = ROOT / ".site-docs"
SKIP = {"Doxygen"}

# Pages that live outside doc/: site path -> repository path.
EXTRA_PAGES = {
    "index.md": "README.md",
    "CONTRIBUTING.md": "CONTRIBUTING.md",
}
CONTENTS = "contents.md"  # site path of doc/README.md

LINK = re.compile(r"(\]\()([^)\s]+)(\))")
HTML_BLOCK = re.compile(r"<(details|div)(\s[^>]*)?>")


def rewrite(target, outside_doc):
    """Map one link target, as written for GitHub, to the site."""
    if re.match(r"[a-z]+:|#|/", target):
        return target
    path, _, anchor = target.partition("#")
    anchor = "#" + anchor if anchor else ""
    if outside_doc:  # a link written relative to the repository root
        if path.startswith("doc/"):
            path = path[len("doc/"):]
        else:
            path = "../" + path
    if path == "README.md":
        return CONTENTS + anchor
    if path.startswith("../"):
        repo_path = path[len("../"):]
        if repo_path in EXTRA_PAGES.values():
            site = {v: k for k, v in EXTRA_PAGES.items()}[repo_path]
            return site + anchor
        kind = "tree" if repo_path.endswith("/") or repo_path == "" else "blob"
        return f"{REPO_URL}/{kind}/main/{repo_path}{anchor}"
    return target if not outside_doc else path + anchor


def _markdown_inside(m):
    attrs = m.group(2) or ""
    if "markdown=" in attrs:
        return m.group(0)
    return f'<{m.group(1)}{attrs} markdown="1">'


def page(markdown, outside_doc):
    out, in_fence = [], False
    for line in markdown.splitlines(keepends=True):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        if not in_fence:
            line = LINK.sub(
                lambda m: m.group(1) + rewrite(m.group(2), outside_doc) + m.group(3),
                line,
            )
            line = HTML_BLOCK.sub(_markdown_inside, line)
            if outside_doc:
                line = line.replace('src="doc/', 'src="')
        out.append(line)
    return "".join(out)


def staged():
    """Site path -> text of every staged file (bytes for non-Markdown)."""
    files = {}
    for f in sorted(SRC.rglob("*")):
        rel = f.relative_to(SRC)
        if f.is_dir() or rel.parts[0] in SKIP:
            continue
        if f.suffix == ".md":
            site = CONTENTS if rel.as_posix() == "README.md" else rel.as_posix()
            files[site] = page(f.read_text(encoding="utf-8"), False).encode()
        else:
            files[rel.as_posix()] = f.read_bytes()
    for site_path, repo_path in EXTRA_PAGES.items():
        text = (ROOT / repo_path).read_text(encoding="utf-8")
        files[site_path] = page(text, True).encode()
    return files


def main():
    # Write only what changed and remove what is gone, so a running
    # `zensical serve` never sees a half-written copy.
    files = staged()
    for site, data in files.items():
        out = OUT / site
        if not out.exists() or out.read_bytes() != data:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
    for f in sorted(OUT.rglob("*"), reverse=True):
        rel = f.relative_to(OUT).as_posix()
        if f.is_file() and rel not in files:
            f.unlink()
        elif f.is_dir() and not any(f.iterdir()):
            f.rmdir()
    print(f"staged {SRC.relative_to(ROOT)}/ in {OUT.relative_to(ROOT)}/", file=sys.stderr)


if __name__ == "__main__":
    main()
