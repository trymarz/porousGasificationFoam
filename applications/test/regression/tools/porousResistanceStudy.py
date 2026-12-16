#!/usr/bin/env python3
"""Run and assess disposable Darcy/Forchheimer resistance studies.

The study copies the canonical one-dimensional Darcy case into a disposable
work directory, changes ``Df``, ``forchheimerCoeff``, and inlet velocity with
OpenFOAM's ``foamDictionary -set`` (#449), then runs the case's own ``Allrun``.  It reports pressure drop, mass-flow closure,
average velocity, and an isothermal ideal-gas Darcy-Forchheimer estimate.

This is a verification study, not a replacement for the registered regression
cases.  Generated cases and logs are kept in the reported work directory so a
result can be inspected after the command completes.

``--expect CASE --df DF --forchheimer F`` instead writes the steady measured
over analytic pressure drop of an already-run case to
``postProcessing/regressionDarcyForchheimer``, for an ``==`` invariant (#179).
"""

from __future__ import annotations

import argparse
import math
import re
import shlex
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compareScalars import ComparisonError, parse_dat  # noqa: E402


ROOT = Path(__file__).resolve().parents[4]
DEFAULT_TEMPLATE = ROOT / "tutorials/cases/canonical/darcy"

LENGTH = 0.05
AREA = 0.005 * 0.005
TEMPERATURE = 300.0
MOLAR_MASS_N2 = 0.0280134
R_UNIVERSAL = 8.31446261815324
SUTHERLAND_AS = 1.67212e-6
SUTHERLAND_TS = 170.672

EXPECTATION_FUNCTION = "regressionDarcyForchheimer"

_NUMERIC_TIME_RE = re.compile(r"^(?:0|[1-9][0-9]*)(?:\.[0-9]+)?$")


class StudyError(RuntimeError):
    """A study case did not produce a trustworthy result."""


@dataclass(frozen=True)
class StudySpec:
    name: str
    df: float
    forchheimer: float
    velocity: float


@dataclass(frozen=True)
class Measurement:
    spec: StudySpec
    pressure_inlet: float
    pressure_outlet: float
    mass_inlet: float
    mass_outlet: float
    velocity_average: float
    expected_drop: float
    measured_drop: float
    pressure_relative_error: float
    mass_relative_error: float


def last_row(case_dir: Path, function_name: str) -> list[float]:
    """Read the final row from one function-object data file."""
    root = case_dir / "postProcessing" / function_name
    files = list(root.glob("*/*.dat"))
    if not files:
        raise StudyError(f"no data file for {function_name} in {case_dir}")
    files.sort(key=lambda path: float(path.parent.name))
    try:
        _, rows = parse_dat(files[-1])
    except ComparisonError as exc:
        raise StudyError(f"{files[-1]}: {exc}") from exc
    if not rows:
        raise StudyError(f"no data rows for {function_name} in {files[-1]}")
    return list(rows[-1])


def replace_required(text: str, pattern: str, replacement: str, label: str) -> str:
    updated, count = re.subn(pattern, replacement, text, count=1, flags=re.MULTILINE)
    if count != 1:
        raise StudyError(f"could not update {label}")
    return updated


def foam_dictionary(path: Path, *args: str) -> str:
    """Run foamDictionary, OpenFOAM's own dictionary reader and editor, on path."""
    try:
        done = subprocess.run(
            ["foamDictionary", *args, str(path)], capture_output=True, text=True, check=False
        )
    except FileNotFoundError:
        raise StudyError("foamDictionary is not on PATH; run inside pgf shell") from None
    if done.returncode != 0:
        raise StudyError(f"{path}: foamDictionary {' '.join(args)} failed: {' '.join(done.stderr.split())}")
    return done.stdout


def set_entry(path: Path, entry: str, value: str) -> None:
    """Set an entry that must already exist (foamDictionary -set would add a missing one)."""
    foam_dictionary(path, "-entry", entry, "-value")
    foam_dictionary(path, "-entry", entry, "-set", value)


def configure_case(case_dir: Path, spec: StudySpec) -> None:
    """Apply one study point to a copied case."""
    diagonal = f"({spec.df:g} 0 0 0 {spec.df:g} 0 0 0 {spec.df:g})"
    set_entry(case_dir / "0.orig/Df", "internalField", f"uniform {diagonal}")
    set_entry(case_dir / "constant/porosityProperties", "forchheimerCoeff", f"{spec.forchheimer:g}")
    vector = f"uniform ({spec.velocity:g} 0 0)"
    set_entry(case_dir / "0.orig/U", "internalField", vector)
    set_entry(case_dir / "0.orig/U", "boundaryField/inlet/value", vector)

    # The copy is outside the checkout: point its dp expectation here, at this spec.
    # Allrun is a shell script, not a dictionary: edited by pattern; the canonical
    # Allruns quote the script path (#284), hence the optional quote.
    allrun_path = case_dir / "Allrun"
    expectation = (
        f"python3 {shlex.quote(str(Path(__file__).resolve()))} \\\n"
        f"    --expect . --df {spec.df:g} --forchheimer {spec.forchheimer:g}"
    )
    allrun_text = replace_required(
        allrun_path.read_text(encoding="utf-8"),
        r"python3 \S*porousResistanceStudy\.py\"? \\\n\s*--expect \. --df \S+ --forchheimer \S+",
        expectation.replace("\\", "\\\\"),
        "Allrun dp expectation",
    )
    allrun_path.write_text(allrun_text, encoding="utf-8")


def copy_case(template: Path, destination: Path) -> None:
    """Copy source inputs while excluding generated OpenFOAM output."""

    def ignore(_path: str, names: list[str]) -> set[str]:
        ignored = {
            "0",
            "postProcessing",
            "reference",
            "render",
            "processor0",
            "processor1",
            "processor2",
            "processor3",
        }
        ignored.update(name for name in names if _NUMERIC_TIME_RE.match(name))
        return ignored

    shutil.copytree(template, destination, ignore=ignore)
    poly_mesh = destination / "constant/polyMesh"
    if poly_mesh.exists():
        shutil.rmtree(poly_mesh)


def run_case(case_dir: Path) -> None:
    log_path = case_dir / "study.log"
    with log_path.open("w", encoding="utf-8") as log:
        completed = subprocess.run(
            ["./Allrun"],
            cwd=case_dir,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=False,
        )
    if completed.returncode != 0:
        raise StudyError(f"{case_dir.name} Allrun failed with {completed.returncode}")


def nitrogen_viscosity(temperature: float) -> float:
    return SUTHERLAND_AS * math.sqrt(temperature) / (
        1.0 + SUTHERLAND_TS / temperature
    )


def expected_pressure_drop(
    pressure_outlet: float,
    mass_flux: float,
    df: float,
    forchheimer: float,
) -> float:
    """Estimate pressure drop from the isothermal ideal-gas integral."""
    gas_constant = R_UNIVERSAL / MOLAR_MASS_N2
    viscosity = nitrogen_viscosity(TEMPERATURE)
    pressure_squared = pressure_outlet**2 + 2.0 * gas_constant * TEMPERATURE * LENGTH * (
        viscosity * df * mass_flux + forchheimer * mass_flux**2
    )
    return math.sqrt(pressure_squared) - pressure_outlet


def measure(case_dir: Path, spec: StudySpec) -> Measurement:
    pressure_inlet = last_row(case_dir, "regressionPInlet")[1]
    pressure_outlet = last_row(case_dir, "regressionPOutlet")[1]
    mass_inlet = last_row(case_dir, "regressionMassInlet")[1]
    mass_outlet = last_row(case_dir, "regressionMassOutlet")[1]
    velocity_average = last_row(case_dir, "regressionUAverage")[1]

    mass_flux = abs(mass_outlet) / AREA
    expected_drop = expected_pressure_drop(
        pressure_outlet,
        mass_flux,
        spec.df,
        spec.forchheimer,
    )
    measured_drop = pressure_inlet - pressure_outlet
    pressure_relative_error = abs(measured_drop - expected_drop) / max(
        abs(expected_drop), 1.0
    )
    mass_relative_error = abs(mass_inlet + mass_outlet) / max(
        abs(mass_inlet), abs(mass_outlet), 1.0e-30
    )
    values = (
        pressure_inlet,
        pressure_outlet,
        mass_inlet,
        mass_outlet,
        velocity_average,
        expected_drop,
        measured_drop,
        pressure_relative_error,
        mass_relative_error,
    )
    if not all(math.isfinite(value) for value in values):
        raise StudyError(f"non-finite result in {case_dir}")
    return Measurement(spec, *values)


def write_expectation(case_dir: Path, df: float, forchheimer: float) -> Path:
    """Write the last-row measured/analytic pressure-drop ratio of a run case."""
    result = measure(case_dir, StudySpec(case_dir.name, df, forchheimer, 0.0))
    time = last_row(case_dir, "regressionPOutlet")[0]
    out = case_dir / "postProcessing" / EXPECTATION_FUNCTION / "0" / "dpRatio.dat"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        f"# Df {df:g} forchheimerCoeff {forchheimer:g}\n"
        "# Time dpMeasured dpAnalytic dpRatio\n"
        f"{time:.10g} {result.measured_drop:.10e} {result.expected_drop:.10e} "
        f"{result.measured_drop / result.expected_drop:.10e}\n",
        encoding="utf-8",
    )
    return out


def build_specs(args: argparse.Namespace) -> list[StudySpec]:
    specs = [
        StudySpec(f"darcy_Df{df:g}", df, 0.0, args.darcy_velocity)
        for df in args.darcy_df
    ]
    specs.extend(
        StudySpec(
            f"forchheimer_U{velocity:g}",
            args.forchheimer_df,
            args.forchheimer_coeff,
            velocity,
        )
        for velocity in args.forchheimer_velocity
    )
    return specs


def print_measurement(measurement: Measurement) -> None:
    spec = measurement.spec
    print(
        f"{spec.name:24} Df={spec.df:.3e} F={spec.forchheimer:.3e} "
        f"Uin={spec.velocity:.4g} "
        f"dp={measurement.measured_drop:.6g} Pa "
        f"theory={measurement.expected_drop:.6g} Pa "
        f"err={measurement.pressure_relative_error:.2%} "
        f"mdot={measurement.mass_inlet:.6g}/{measurement.mass_outlet:.6g} kg/s "
        f"U={measurement.velocity_average:.6g}"
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--template",
        type=Path,
        default=DEFAULT_TEMPLATE,
        help="canonical Darcy case used as the disposable template",
    )
    parser.add_argument(
        "--workdir",
        type=Path,
        help="empty or new directory for the generated study cases (keep it outside the checkout)",
    )
    parser.add_argument(
        "--expect",
        type=Path,
        metavar="CASE",
        help="write CASE's measured/analytic dp ratio instead of running a study",
    )
    parser.add_argument("--df", type=float, help="Df in m^-2 for --expect")
    parser.add_argument(
        "--forchheimer", type=float, help="forchheimerCoeff for --expect"
    )
    parser.add_argument(
        "--darcy-df",
        type=float,
        nargs="+",
        default=[1.0e8, 1.0e9, 1.0e10],
        help="Darcy Df values in m^-2",
    )
    parser.add_argument(
        "--darcy-velocity",
        type=float,
        default=0.1,
        help="Darcy sweep inlet velocity in m/s",
    )
    parser.add_argument(
        "--forchheimer-df",
        type=float,
        default=1.0e8,
        help="Df used for the Forchheimer velocity sweep in m^-2",
    )
    parser.add_argument(
        "--forchheimer-coeff",
        type=float,
        default=1.0e5,
        help="Forchheimer coefficient used for the velocity sweep",
    )
    parser.add_argument(
        "--forchheimer-velocity",
        type=float,
        nargs="+",
        default=[0.05, 0.1, 0.2],
        help="Forchheimer sweep inlet velocities in m/s",
    )
    parser.add_argument(
        "--mass-rtol",
        type=float,
        default=1.0e-3,
        help="maximum relative inlet/outlet mass-flow mismatch",
    )
    parser.add_argument(
        "--pressure-rtol",
        type=float,
        default=0.15,
        help="maximum relative error against the analytical pressure estimate",
    )
    args = parser.parse_args()
    if args.expect is None and args.workdir is None:
        parser.error("one of --workdir or --expect is required")
    if args.expect is not None and (args.df is None or args.forchheimer is None):
        parser.error("--expect needs --df and --forchheimer")
    return args


def main() -> int:
    args = parse_args()
    if args.expect is not None:
        try:
            print(write_expectation(args.expect.resolve(), args.df, args.forchheimer))
        except (OSError, StudyError) as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
        return 0
    template = args.template.resolve()
    if not template.is_dir():
        print(f"ERROR: template case not found: {template}", file=sys.stderr)
        return 2

    workdir = args.workdir.resolve()
    if workdir.exists() and any(workdir.iterdir()):
        print(f"ERROR: workdir is not empty: {workdir}", file=sys.stderr)
        return 2
    workdir.mkdir(parents=True, exist_ok=True)

    measurements: list[Measurement] = []
    failures: list[str] = []
    print(f"Study output: {workdir}")
    for spec in build_specs(args):
        case_dir = workdir / spec.name
        try:
            copy_case(template, case_dir)
            configure_case(case_dir, spec)
            run_case(case_dir)
            measurement = measure(case_dir, spec)
            measurements.append(measurement)
            print_measurement(measurement)
            if measurement.mass_relative_error > args.mass_rtol:
                failures.append(
                    f"{spec.name}: mass-flow mismatch "
                    f"{measurement.mass_relative_error:.3e} > {args.mass_rtol:.3e}"
                )
            if measurement.measured_drop <= 0.0:
                failures.append(f"{spec.name}: pressure does not drop downstream")
            if measurement.pressure_relative_error > args.pressure_rtol:
                failures.append(
                    f"{spec.name}: pressure error "
                    f"{measurement.pressure_relative_error:.2%} > {args.pressure_rtol:.2%}"
                )
        except (OSError, StudyError) as exc:
            failures.append(f"{spec.name}: {exc}")
            print(f"ERROR {spec.name}: {exc}", file=sys.stderr)

    darcy = [item for item in measurements if item.spec.forchheimer == 0.0]
    if len(darcy) > 1:
        darcy.sort(key=lambda item: item.spec.df)
        if any(a.measured_drop >= b.measured_drop for a, b in zip(darcy, darcy[1:])):
            failures.append("Darcy pressure drop is not strictly increasing with Df")

    forchheimer = [item for item in measurements if item.spec.forchheimer != 0.0]
    if len(forchheimer) > 1:
        forchheimer.sort(key=lambda item: item.spec.velocity)
        if any(
            a.measured_drop >= b.measured_drop
            for a, b in zip(forchheimer, forchheimer[1:])
        ):
            failures.append(
                "Forchheimer pressure drop is not strictly increasing with velocity"
            )

    if failures:
        print("\nStudy FAILED:", file=sys.stderr)
        for failure in failures:
            print(f"- {failure}", file=sys.stderr)
        return 1
    print("\nStudy PASS: finite flow, mass closure, positive pressure drop, and trends verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
