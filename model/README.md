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

## Docker CPU environment

Install Docker Desktop with the Compose V2 plugin and use Linux containers. On Windows, start Docker Desktop and ensure the project drive is available for bind mounts. The CPU Dockerfile is `docker/cpu/Dockerfile`; `compose.yaml` builds `scientific-paper-recommender-model:cpu` from the model directory. It uses the official `python:3.11.18-slim-bookworm` image (index digest `sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1`) and Astral's `uv:0.9.26` (index digest `sha256:9a23023be68b2ed09750ae636228e903a54a05ea56ed03a934d00fe9fbeded4b`), installs the locked development and runtime dependencies, and runs as a non-root user. The image's Python patch release differs from the local 3.11.9 installation. Platform-specific dependencies can differ between Windows and Linux.

The Linux environment is at `/opt/venv`, outside the bind mounts and independent of Windows `.venv`. Source, notebooks, scripts, configs and tests are mounted under `/workspace/model`. The raw dataset mount is read-only at `/workspace/data/raw`; processed data and embeddings are mounted at `/workspace/data/processed` and `/workspace/data/embeddings`. Generated artifacts persist in `model/artifacts/` via `/workspace/model/artifacts`. Future pipelines should use these paths. Write access to host bind mounts depends on host permissions; configure ownership or ACLs for the container user where needed, without granting unrestricted access.

From PowerShell in `model/`, the following are intended validation commands; successful execution depends on a working Docker daemon and image build:

```powershell
docker compose config --quiet
docker compose build model-cpu
docker compose run --rm model-cpu python --version
docker compose run --rm model-cpu uv --version
docker compose run --rm model-cpu uv pip check --python /opt/venv/bin/python
docker compose run --rm model-cpu uv lock --check
docker compose run --rm model-cpu python -c "import pandas, numpy, scipy, matplotlib, seaborn, pyarrow, pandera.pandas, sklearn, yaml; print('All Docker imports OK')"
docker compose run --rm model-cpu pytest --version
docker compose run --rm model-cpu ruff --version
docker compose run --rm model-cpu jupyter lab --version
docker compose run --rm model-cpu id
docker image inspect scientific-paper-recommender-model:cpu
```

After updating and reviewing the dependency lock, rebuild with `docker compose build model-cpu`; the dependency layer is separate from the source files. The build does not update the lock. If Docker cannot connect, start Docker Desktop and check Linux-container mode; if a mount is inaccessible or unwritable, inspect drive sharing and host ACLs. The build context excludes common datasets, weights, secrets and generated outputs; review new file formats before adding them. Automated testing and training pipeline integration are future work.

GPU support is deferred: it requires Python 3.11, compatible NVIDIA drivers and CUDA runtime, a separate CPU/GPU dependency strategy, PyTorch, Transformers, Sentence Transformers and GPU availability checks. No GPU environment is configured. Kaggle uses a managed environment and cannot be assumed to run this Compose image; compatibility will be checked separately in DS-05.

## Testing and code quality

The synthetic smoke suite lives in `tests/unit`, `tests/data`, `tests/ml` and `tests/integration`, with shared fictional fixtures in `tests/conftest.py`. `tests/pytest.ini` controls discovery, strict configuration and markers; `configs/ruff.toml` configures Python 3.11 linting and formatting. The tests exercise library imports, seeded generation and splitting, synthetic Parquet and schema checks, and small scikit-learn operations. They neither load actual datasets nor establish scientific validity.

From `model/`, run locally:

```powershell
uv lock --check
uv pip check
uv run --locked pytest -c tests/pytest.ini tests
uv run --locked ruff check --config configs/ruff.toml src tests
uv run --locked ruff format --check --config configs/ruff.toml src tests
```

Docker tests are skipped unless `--run-docker` is explicitly enabled inside the CPU container. They check the runtime, raw read-only mount and writable output directories with temporary files:

```powershell
docker compose run --rm model-cpu pytest -c tests/pytest.ini tests --run-docker
docker compose run --rm model-cpu ruff check --config configs/ruff.toml src tests
docker compose run --rm model-cpu ruff format --check --config configs/ruff.toml src tests
docker compose run --rm model-cpu uv pip check --python /opt/venv/bin/python
```

Once research code exists, use `pytest-cov` with `--cov=src/research_model --cov-report=term-missing` on the pytest command. There is no coverage threshold while the source is empty. Future GitHub Actions integration can run the locked suite and quality checks.

Planned scientific tests include Scholar Inbox validation, arXiv identifier matching, user-level train/validation/test isolation, leakage prevention, missing ratings, embedding dimensions and finite values, hybrid score normalization and nonnegative alpha/beta/gamma summing to one, duplicate onboarding questions and skip feedback, Precision@K, Recall@K, NDCG@K, training reproducibility and artifact validation. These checks are not implemented yet.
