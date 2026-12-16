#!/usr/bin/env python3
"""Assert dimensions and sign of OpenFOAM volScalarFields, restricted to
cells selected by a mask field, for a single decomposed case.

Built for the lambdaDot regression fixtures (tutorials/cases/MicroTGA-DEM_*):
reads the fields written at the case's last time step, across all
processor* directories (no reconstruction needed -- porosityF and the
checked fields share the same decomposition), and checks:

  - --dims FIELD=D0 D1 D2 D3 D4 D5 D6   field's `dimensions` line matches
    exactly, across every processor and every value written.
  - --sign FIELD=positive|negative|zero  the mean of FIELD over cells where
    MASK < threshold satisfies the sign (zero requires every selected value
    to be exactly 0.0, not just a small mean -- the code paths this guards
    produce a hard zero, not a cancellation).
  - --mean-below FIELD=VALUE  the mean of FIELD over the same cells is below
    VALUE. With --sign FIELD=positive it brackets a factor in (0, VALUE), e.g.
    the apparentVolume lambdaDot r, which is 1 for no size change.

--threshold defaults to 0.9999, the porosity below which these fixtures' solid
is connected (1 - solidRegimes/connectedAboveSolidFraction); pass it explicitly for a case that differs.

Usage:
  checkFieldSign.py <caseDir> [--mask FIELD] [--threshold VALUE]
                    [--dims FIELD=d0 d1 d2 d3 d4 d5 d6]...
                    [--sign FIELD=positive|negative|zero]...
                    [--mean-below FIELD=VALUE]...

Fields are read with foamlib (utilities/py_utils), so run it through
uv run --project "$PGF_ROOT/utilities/py_utils".

Exit codes: 0 pass, 1 assertion failure, 2 infrastructure error.
"""

import argparse
import glob
import os
import sys

try:
    from foamlib import FoamFieldFile
except ImportError:
    print("ERROR: no foamlib; run checkFieldSign.py through "
          'uv run --project "$PGF_ROOT/utilities/py_utils" python', file=sys.stderr)
    sys.exit(2)


def dims_text(dims):
    """A dimension set as the 7 numbers of a `dimensions` line, e.g. "0 0 -1 0 0 0 0"."""
    return " ".join(f"{float(d):g}" for d in dims)


def read_field(path):
    """Return (dims_string, values) -- values is a list, or a bare float for
    a uniform field (the caller broadcasts it to cell count as needed).
    foamlib, the reference reader, takes ASCII, binary and compressed (.gz) fields."""
    try:
        field = FoamFieldFile(path)
        cls = field["FoamFile"]["class"]
        dims = dims_text(field.dimensions)
        value = field.internal_field
    except Exception as exc:  # foamlib's parse errors have no common base class
        raise ValueError(f"cannot read {path}: {exc}") from exc
    if cls != "volScalarField":
        raise ValueError(f"{path}: class {cls}, expected volScalarField")
    if isinstance(value, (int, float)):
        return dims, float(value)
    return dims, [float(v) for v in value]


def field_path(time_dir, field):
    """The field's file in time_dir, plain or compressed; None if neither exists."""
    for path in (os.path.join(time_dir, field), os.path.join(time_dir, field + ".gz")):
        if os.path.isfile(path):
            return path
    return None


def broadcast(value, n):
    if isinstance(value, list):
        if len(value) != n:
            raise ValueError(f"length mismatch: {len(value)} vs {n}")
        return value
    return [value] * n


def latest_time_dir(proc_dir):
    times = []
    for entry in os.listdir(proc_dir):
        path = os.path.join(proc_dir, entry)
        if not os.path.isdir(path):
            continue
        try:
            times.append((float(entry), entry))
        except ValueError:
            continue
    if not times:
        return None
    times.sort()
    # Skip time 0: lambdaDot's first coupling call zeroes it deliberately
    # (no previous Ts to difference against yet).
    nonzero = [t for t in times if t[0] > 0]
    return (nonzero or times)[-1][1]


def parse_field_arg(spec):
    field, _, rest = spec.partition("=")
    if not rest:
        raise argparse.ArgumentTypeError(f"expected FIELD=VALUE, got: {spec}")
    return field, rest


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("case_dir")
    ap.add_argument("--mask", default="porosityF")
    ap.add_argument("--threshold", type=float, default=0.9999)
    ap.add_argument("--dims", action="append", default=[], metavar="FIELD=D0 .. D6")
    ap.add_argument("--sign", action="append", default=[],
                     metavar="FIELD=positive|negative|zero")
    ap.add_argument("--mean-below", action="append", default=[],
                     metavar="FIELD=VALUE")
    args = ap.parse_args()

    case_dir = os.path.abspath(args.case_dir)
    proc_dirs = sorted(glob.glob(os.path.join(case_dir, "processor*")))
    if not proc_dirs:
        print(f"ERROR: no processor* directories found under {case_dir}",
              file=sys.stderr)
        return 2

    try:
        dims_checks = {f: dims_text(d.split()) for f, d in (parse_field_arg(s) for s in args.dims)}
    except ValueError as exc:
        print(f"ERROR: --dims: {exc}", file=sys.stderr)
        return 2
    sign_checks = dict(parse_field_arg(s) for s in args.sign)
    try:
        below_checks = {f: float(v) for f, v in
                        (parse_field_arg(s) for s in args.mean_below)}
    except ValueError as exc:
        print(f"ERROR: --mean-below: {exc}", file=sys.stderr)
        return 2

    # Reject an unrecognised sign rather than silently asserting nothing:
    # neither branch below would match it and the case would pass unchecked.
    bad = {f: s for f, s in sign_checks.items()
           if s not in ("positive", "negative", "zero")}
    if bad:
        for field, sign in bad.items():
            print(f"ERROR: --sign {field}={sign}: expected one of "
                  "positive, negative, zero", file=sys.stderr)
        return 2

    value_fields = set(sign_checks) | set(below_checks)
    needed_fields = set(dims_checks) | value_fields | {args.mask}

    dims_seen = {f: set() for f in dims_checks}
    values = {f: [] for f in value_fields}
    mask_values = []

    for proc_dir in proc_dirs:
        time_dir = latest_time_dir(proc_dir)
        if time_dir is None:
            print(f"ERROR: no time directories under {proc_dir}", file=sys.stderr)
            return 2

        parsed = {}
        for field in needed_fields:
            path = field_path(os.path.join(proc_dir, time_dir), field)
            if path is None:
                print(f"ERROR: {os.path.join(proc_dir, time_dir, field)} not found", file=sys.stderr)
                return 2
            try:
                parsed[field] = read_field(path)
            except ValueError as exc:
                print(f"ERROR: {exc}", file=sys.stderr)
                return 2

        for field in dims_checks:
            dims_seen[field].add(parsed[field][0])

        mask_raw = parsed[args.mask][1]
        n = len(mask_raw) if isinstance(mask_raw, list) else None
        for field in value_fields:
            field_raw = parsed[field][1]
            if n is None:
                n = len(field_raw) if isinstance(field_raw, list) else 1
            field_vals = broadcast(field_raw, n)
            values[field].extend(field_vals)
        mask_values.extend(broadcast(mask_raw, n or 1))

    failures = []

    for field, expected in dims_checks.items():
        seen = dims_seen[field]
        if seen != {expected}:
            failures.append(
                f"{field}: expected dimensions [{expected}], saw {sorted(seen)}"
            )

    solid_mask = [m < args.threshold for m in mask_values]
    n_solid = sum(solid_mask)
    if value_fields and n_solid == 0:
        failures.append(
            f"no cells with {args.mask} < {args.threshold} found across "
            f"{len(mask_values)} cells -- packed-bed box did not register"
        )
    else:
        for field, sign in sign_checks.items():
            solid_vals = [v for v, keep in zip(values[field], solid_mask) if keep]
            if sign == "zero":
                max_abs = max(abs(v) for v in solid_vals)
                print(f"  {field}: {n_solid} solid cells, max|value| = {max_abs:.6e}")
                if max_abs != 0.0:
                    failures.append(
                        f"{field}: expected exact zero over solid cells, "
                        f"max|value| = {max_abs:.6e}"
                    )
            else:
                mean_val = sum(solid_vals) / len(solid_vals)
                print(f"  {field}: {n_solid} solid cells, mean = {mean_val:.6e}")
                if sign == "positive" and mean_val <= 0.0:
                    failures.append(
                        f"{field}: expected positive mean over solid cells, "
                        f"got {mean_val:.6e}"
                    )
                elif sign == "negative" and mean_val >= 0.0:
                    failures.append(
                        f"{field}: expected negative mean over solid cells, "
                        f"got {mean_val:.6e}"
                    )

        for field, limit in below_checks.items():
            solid_vals = [v for v, keep in zip(values[field], solid_mask) if keep]
            mean_val = sum(solid_vals) / len(solid_vals)
            print(f"  {field}: {n_solid} solid cells, mean = {mean_val:.12e}")
            if not mean_val < limit:
                failures.append(
                    f"{field}: expected mean over solid cells below {limit}, "
                    f"got {mean_val:.12e}"
                )

    if failures:
        for f in failures:
            print(f"ERROR: {f}", file=sys.stderr)
        return 1

    print("checkFieldSign.py: all dimension and sign checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
