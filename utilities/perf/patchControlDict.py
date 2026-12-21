"""Turn on profiling and per-step timeInfo in a copied case's controlDict (#511).

Usage: patchControlDict.py <controlDict> [endTime]
"""
import re
import sys

path = sys.argv[1]
end_time = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] else None
text = open(path).read()

timeinfo = ("\n    benchTimeInfo { type timeInfo; libs (utilityFunctionObjects);"
            " perTimeStep true; }\n")
m = re.search(r"^functions\s*\{", text, re.M)
if m:
    text = text[:m.end()] + timeinfo + text[m.end():]
else:
    text += "\nfunctions\n{" + timeinfo + "}\n"

if end_time:
    text, n = re.subn(r"^endTime\s+[^;]+;", f"endTime         {end_time};", text,
                      flags=re.M)
    if n != 1:
        sys.exit(f"{path}: endTime not found once")

text += "\nprofiling { active true; sysInfo true; cpuInfo true; }\n"
open(path, "w").write(text)
