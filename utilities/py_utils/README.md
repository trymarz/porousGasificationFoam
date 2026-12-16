# py_utils

A [uv](https://docs.astral.sh/uv/) project that holds only Python dependencies, for scripts that build meshes with `classy_blocks`, read or write VTK, or read OpenFOAM fields with `foamlib`. It has no package code. The dependencies and the Python version are in `pyproject.toml`, `uv.lock` and `.python-version`.

```bash
cd utilities/py_utils
uv sync                       # create .venv with the locked dependencies
uv run python <script.py>     # run a script with them
```

PGF itself and `pgf` do not need this project; of the tutorials, only the DEM regression cases do, for their `checkFieldSign.py` step. A case script run by `pgf run` or `pgf shell` can call `uv` from your PATH (`pgf help environment` → uv). A `pgf pack` image holds `uv` and this environment ([The build system → Apptainer images](../../doc/build.md#apptainer-images)).
