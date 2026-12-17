"""
pgfViewMain -- the script pgfView hands to paraview / pvbatch.

The GUI's --script takes no arguments, so pgfView passes them in the
environment: PGFVIEW_CASE, PGFVIEW_COMPARE for --compare, PGFVIEW_TIME for
--time, PGFVIEW_PNG and PGFVIEW_SIZE for --png; PGFVIEW_PALETTE for --palette;
PGFVIEW_VIEWS (comma-separated) for --views. PGFVIEW_DIR is this directory,
for the GUI, which runs the script as <string> without __file__.
"""

import os
import sys

try:
    here = os.path.dirname(os.path.abspath(__file__))
except NameError:
    here = os.environ["PGFVIEW_DIR"]
sys.path.insert(0, here)
import pgfViews  # noqa: E402

case = pgfViews.Case(os.environ["PGFVIEW_CASE"])
other = os.environ.get("PGFVIEW_COMPARE")
if other:
    other = pgfViews.Case(other, needSystem=False)
    if other.label == case.label:
        case.label, other.label = case.name + " (A)", other.name + " (B)"
png = os.environ.get("PGFVIEW_PNG")
t = os.environ.get("PGFVIEW_TIME")
t = float(t) if t else None
palette = os.environ.get("PGFVIEW_PALETTE") or None
only = [v for v in os.environ.get("PGFVIEW_VIEWS", "").split(",") if v] or None
if png:
    w, h = (int(x) for x in os.environ.get("PGFVIEW_SIZE", "1000x750").split("x"))
    palette = palette or pgfViews.PNG_PALETTE
    if other:
        pgfViews.writeComparePngs(case, other, png, t, (w, h), palette, only)
    else:
        pgfViews.writePngs(case, png, t, (w, h), palette, only)
elif other:
    pgfViews.showCompareGui(case, other, palette, t, only)
else:
    pgfViews.showGui(case, palette, t, only)
