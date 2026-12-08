# Research model

This module supports research on mitigating user cold start in scientific paper recommendation through hybrid active learning. It is independent of the frontend and backend. Scientific functionality and tests have not yet been implemented.

Python 3.11 is required. uv manages the non-packaged project: `pyproject.toml` declares dependencies, `uv.lock` records the resolution, and `requirements.txt` is a generated runtime-only export, not a separate source of truth.

The module contains `notebooks/` for future exploration, `src/research_model/` for reusable research logic, `configs/` for settings, `scripts/` for automation, `tests/` for future tests, `experiments/` for experiment work, `artifacts/` for outputs, and `docker/` for future CPU and GPU environments.

Runtime dependencies are pandas, NumPy, SciPy, matplotlib, seaborn, PyArrow, Pandera (pandas support), scikit-learn and PyYAML. The development group contains pytest, pytest-cov, Ruff, JupyterLab and ipykernel. PyTorch, Transformers, Sentence Transformers, MLflow and Kaggle are deferred to future missions.

## Setup and maintenance

Install uv separately following [the official installation guide](https://docs.astral.sh/uv/getting-started/installation/), and ensure Python 3.11 is available. From PowerShell in `model/`:

```powershell
uv python find 3.11
uv python pin 3.11
uv lock
uv sync --locked
uv lock --check
uv export --locked --format requirements-txt --no-dev --no-emit-project --output-file requirements.txt
```

`uv sync --locked` creates and synchronizes `.venv`; use `uv run` to execute in it. When dependencies need updating, review the version constraints in `pyproject.toml`, run `uv lock --upgrade`, inspect the lockfile diff, synchronize, validate, and regenerate the export with the command above. The export includes hashes and platform markers.

The Python discovery, pin, lock, lock check and export commands above have run successfully. Two synchronization attempts stalled during downloads and were interrupted; the environment is not yet validated. Retry `uv sync --locked` and then run the following checks:

```powershell
uv run --locked python --version
uv pip list
uv run --locked python -c "import pandas, numpy, scipy, matplotlib, seaborn, pyarrow, pandera.pandas, sklearn, yaml; print('Imports OK')"
uv run --locked pytest --version
uv run --locked ruff --version
uv run --locked jupyter lab --version
uv pip check
```

Future Docker CPU and CI environments should use Python 3.11 and the lockfile; GPU images additionally need a compatible CUDA runtime. Docker configuration is not yet implemented. Kaggle may have a different Python version and preinstalled libraries; verify runtime compatibility separately before using the scientific code and experiment settings there. Automated tests will be added in a later mission.
