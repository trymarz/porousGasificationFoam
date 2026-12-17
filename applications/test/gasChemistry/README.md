# Gas chemistry: PGF against Cantera

Runs one sealed, adiabatic, rigid cell of gas in `porousGasificationFoam` (inert solid) for several mixtures and gas sets, and compares temperature and species over time with reference solutions. Plan and results: [issue 467](https://github.com/trymarz/porousGasificationFoam/issues/467).

| File | What it does |
|---|---|
| `gasSets.py` | the gas sets and the mixtures; add a set here |
| `runCells.py` | runs the cells in PGF, from a copy of `flameEquilibrium/base` |
| `reference.py` | the same set integrated with scipy on Cantera's thermodynamics (the case's JANAF data), and `detail`, a detailed mechanism in a Cantera reactor |
| `fit.py` | fits `A` and `Ta` of the `fitted` set to heat-up times of detailed chemistry (a fit, not published rates); takes about 5 minutes |
| `compare.py` | prints failures, end temperatures and heat-up times; `--plot` draws the curves |

```bash
python3 -m venv ~/cantera && ~/cantera/bin/pip install cantera scipy matplotlib
./pgf build
export GASCHEM_OUT=/path/outside/the/checkout
./pgf shell -- ~/cantera/bin/python applications/test/gasChemistry/runCells.py --out "$GASCHEM_OUT" present whole1
~/cantera/bin/python applications/test/gasChemistry/reference.py detail present whole1
~/cantera/bin/python applications/test/gasChemistry/compare.py present whole1 --plot
```

- `pgf shell` starts with a clean environment, so `runCells.py` takes the output directory as `--out`.
- 44 cells per set take about 30 s on 4 cores at the default 1 ms step (`--dt`).
- `--label NAME --lib DIR` runs with another build of OpenFOAM's `libchemistryModel.so` in `DIR`, to test a change to the chemistry solver. `--ode` and `--euler` choose the solver, `--method` the chemistry model (default `fullJacobian`; `--lib` and `--euler` need `--method standard`).
- `detail` is GRI-Mech 3.0; for the tar mixture it is `nDodecane_Reitz.yaml` (shipped with Cantera, has benzene), run as an ideal gas.
- A reference that does not finish in 40 s, or drifts to negative concentrations, is skipped and reported. This happens for sets with half orders and traces of O2.
