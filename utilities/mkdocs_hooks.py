"""MkDocs hooks for the PGF documentation site (mkdocs.yml).

The Markdown in doc/ is written for GitHub. These hooks let the same files
build the site unchanged:
- the repository README becomes the home page, doc/README.md the contents
  page, and CONTRIBUTING.md a page of its own;
- links that leave doc/ (sources, tutorial cases) point to GitHub;
- HTML blocks (<details>, the README's centred header) get markdown="1",
  so the Markdown inside them renders as it does on GitHub;
- inline code gets break points after "/" and "_", so a long path can wrap
  instead of stretching the gaps of a justified line;
- a picture alone in its paragraph becomes a figure, its alt text the
  caption (GitHub shows the same picture without one).
"""

import re
from pathlib import Path

from mkdocs.structure.files import File

REPO_URL = "https://github.com/trymarz/porousGasificationFoam"
ROOT = Path(__file__).resolve().parent.parent

# Pages that live outside doc/: site path -> repository path.
EXTRA_PAGES = {
    "index.md": "README.md",
    "CONTRIBUTING.md": "CONTRIBUTING.md",
}
CONTENTS = "contents.md"  # site path of doc/README.md

LINK = re.compile(r"(\]\()([^)\s]+)(\))")
HTML_BLOCK = re.compile(r"<(details|div)(\s[^>]*)?>")
PRE = re.compile(r"(<pre\b.*?</pre>)", re.S)
INLINE_CODE = re.compile(r"(<code\b[^>]*>)(.*?)(</code>)", re.S)
TAG = re.compile(r"(<[^>]+>)")
LONE_IMG = re.compile(r'<p>(<img alt="([^"]+)"[^>]*>)</p>')


def on_files(files, config):
    toc = files.get_file_from_path("README.md")
    if toc is not None:
        files.remove(toc)
        files.append(File.generated(config, CONTENTS, content=toc.content_string))
    for site_path, repo_path in EXTRA_PAGES.items():
        text = (ROOT / repo_path).read_text(encoding="utf-8")
        files.append(File.generated(config, site_path, content=text))
    return files


def _rewrite(target, outside_doc):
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


def on_page_markdown(markdown, page, config, files):
    outside_doc = page.file.src_uri in EXTRA_PAGES
    out, in_fence = [], False
    for line in markdown.splitlines(keepends=True):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        if not in_fence:
            line = LINK.sub(
                lambda m: m.group(1) + _rewrite(m.group(2), outside_doc) + m.group(3),
                line,
            )
            line = HTML_BLOCK.sub(_markdown_inside, line)
            if outside_doc:
                line = line.replace('src="doc/', 'src="')
        out.append(line)
    return "".join(out)


def _markdown_inside(m):
    attrs = m.group(2) or ""
    if "markdown=" in attrs:
        return m.group(0)
    return f'<{m.group(1)}{attrs} markdown="1">'


def on_page_content(html, page, config, files):
    parts = PRE.split(html)  # odd parts are code blocks: left alone
    for i in range(0, len(parts), 2):
        parts[i] = INLINE_CODE.sub(_break_points, parts[i])
        parts[i] = LONE_IMG.sub(
            r"<figure>\1<figcaption>\2</figcaption></figure>", parts[i]
        )
    return "".join(parts)


def _break_points(m):
    text = TAG.split(m.group(2))  # odd parts are tags: left alone
    for i in range(0, len(text), 2):
        text[i] = re.sub(r"([/_])(?=[^/_\s])", r"\1<wbr>", text[i])
    return m.group(1) + "".join(text) + m.group(3)
