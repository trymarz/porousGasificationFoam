"""Python-Markdown extension for the PGF documentation site (mkdocs.yml).

It does the HTML-level steps that stage.py cannot do on the Markdown:
- inline code gets break points after "/" and "_", so a long path can wrap
  instead of stretching the gaps of a justified line;
- a picture alone in its paragraph becomes a figure, its alt text the
  caption (GitHub shows the same picture without one).
"""

import re

from markdown.extensions import Extension
from markdown.postprocessors import Postprocessor

PRE = re.compile(r"(<pre\b.*?</pre>)", re.S)
INLINE_CODE = re.compile(r"(<code\b[^>]*>)(.*?)(</code>)", re.S)
TAG = re.compile(r"(<[^>]+>)")
LONE_IMG = re.compile(r'<p>(<img alt="([^"]+)"[^>]*>)</p>')


def _break_points(m):
    text = TAG.split(m.group(2))  # odd parts are tags: left alone
    for i in range(0, len(text), 2):
        text[i] = re.sub(r"([/_])(?=[^/_\s])", r"\1<wbr>", text[i])
    return m.group(1) + "".join(text) + m.group(3)


def html(text):
    parts = PRE.split(text)  # odd parts are code blocks: left alone
    for i in range(0, len(parts), 2):
        parts[i] = INLINE_CODE.sub(_break_points, parts[i])
        parts[i] = LONE_IMG.sub(
            r"<figure>\1<figcaption>\2</figcaption></figure>", parts[i]
        )
    return "".join(parts)


class _Post(Postprocessor):
    def run(self, text):
        return html(text)


class PgfExtension(Extension):
    def extendMarkdown(self, md):
        md.postprocessors.register(_Post(md), "pgf_markdown", 0)


def makeExtension(**kwargs):
    return PgfExtension(**kwargs)
