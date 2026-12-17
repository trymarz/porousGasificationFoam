# /// script
# requires-python = ">=3.10"
# dependencies = ["cantera>=3.0"]
# ///
"""Write the flameEquilibrium cells' reference.json: the end states they must reach.

Run `uv run applications/test/regression/tools/flameEquilibriumReference.py`
after changing a mixture, T0, p0 or the cells' thermo.compressibleGas. It lives
here, not in the tutorial, because the cells' own check needs no Cantera.

Each cell is a sealed, rigid, adiabatic gas cell, so u and v stay at their
initial values. Cantera builds the gas from the case's own JANAF (NASA-7)
coefficients and gives two end states at that u and v:
  reversible    the chemical equilibrium of the case's species (Gibbs
                minimisation, independent of OpenFOAM's Kc);
  irreversible  complete conversion of fuel to CO2 and H2O, the state the
                irreversible set runs to.
It also prints, for information, the equilibrium with the radicals O, H and
OH of GRI-Mech 3.0, to show what the reverse global steps leave out.
"""

import json
import pathlib
import re

import cantera as ct

HERE = (pathlib.Path(__file__).resolve().parents[4]
        / "tutorials/cases/canonical/flameEquilibrium")
THERMO = HERE / "base/constant/thermo.compressibleGas"
T0, P0 = 1500.0, 1e5
# Moles. A product diluent keeps the complete-conversion temperature inside
# the JANAF range, so the irreversible cell finishes instead of crashing.
MIXTURES = {
    "COO2": {"CO": 2, "O2": 1, "CO2": 2},
    "H2O2": {"H2": 2, "O2": 1, "H2O": 2},
}
ELEMENTS = {
    "N2": {"N": 2}, "H2O": {"H": 2, "O": 1}, "CO": {"C": 1, "O": 1},
    "O2": {"O": 2}, "H2": {"H": 2}, "CO2": {"C": 1, "O": 2},
}


def foam_species(path, names):
    """Cantera species from an OpenFOAM janaf thermo file."""
    text = re.sub(r"//[^\n]*", "", path.read_text())
    out = []
    for name in names:
        block = re.search(r"(?ms)^" + name + r"\s*\{(.*?)^\}", text).group(1)
        num = lambda key: float(re.search(key + r"\s+([^;]+);", block).group(1))
        coeffs = lambda key: [float(c) for c in re.search(
            key + r"\s*\(([^)]*)\)", block).group(1).split()]
        sp = ct.Species(name, ELEMENTS[name])
        sp.thermo = ct.NasaPoly2(num("Tlow"), num("Thigh"), 1e5,  # OpenFOAM Pstd
                                 [num("Tcommon")] + coeffs("highCpCoeffs")
                                 + coeffs("lowCpCoeffs"))
        out.append(sp)
    return out


def complete(gas, moles):
    """Moles after full conversion of CO and H2 with the O2 there is."""
    n = {s: float(moles.get(s, 0)) for s in gas.species_names}
    for fuel, product in (("CO", "CO2"), ("H2", "H2O")):
        d = min(n[fuel], 2 * n["O2"])
        n[fuel] -= d
        n["O2"] -= d / 2
        n[product] += d
    return n


def state(gas):
    return {"T": gas.T, "p": gas.P,
            "Y": {s: float(y) for s, y in zip(gas.species_names, gas.Y)}}


def main():
    gas = ct.Solution(thermo="ideal-gas",
                      species=foam_species(THERMO, list(ELEMENTS)))
    ref = {"T0": T0, "p0": P0, "cells": {}}
    for name, moles in MIXTURES.items():
        gas.TPX = T0, P0, moles
        u, v, y0 = gas.u, gas.v, dict(zip(gas.species_names, gas.Y))
        gas.equilibrate("UV")
        rev = state(gas)
        gas.TPX = T0, P0, complete(gas, moles)
        gas.UVY = u, v, gas.Y
        irr = state(gas)
        ref["cells"][name] = {"Y0": {s: float(y) for s, y in y0.items()},
                              "reversible": rev, "irreversible": irr}

        gri = ct.Solution("gri30.yaml")
        gri.TPX = T0, P0, moles
        gri.equilibrate("UV")
        print(f"{name}: T0 {T0:.0f} K; equilibrium {rev['T']:.1f} K, "
              f"complete conversion {irr['T']:.1f} K; "
              f"GRI-Mech 3.0 with radicals {gri.T:.1f} K")
    (HERE / "reference.json").write_text(json.dumps(ref, indent=1) + "\n")


if __name__ == "__main__":
    main()
