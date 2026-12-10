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

Once research code exists, use `pytest-cov` with `--cov=src/research_model --cov-report=term-missing` on the pytest command. There is no coverage threshold while the source is empty. The GitHub Actions workflow runs the locked suite and quality checks.

Planned scientific tests include Scholar Inbox validation, arXiv identifier matching, user-level train/validation/test isolation, leakage prevention, missing ratings, embedding dimensions and finite values, hybrid score normalization and nonnegative alpha/beta/gamma summing to one, duplicate onboarding questions and skip feedback, Precision@K, Recall@K, NDCG@K, training reproducibility and artifact validation. These checks are not implemented yet.

## Continuous integration

`.github/workflows/model-ci.yml` defines Model CI on GitHub-hosted Ubuntu 24.04 runners. Pushes to `main`, `develop` and `feature/model/**`, and pull requests targeting `main` or `develop`, trigger it when `model/**` or the workflow changes. Manual dispatch is also configured, but GitHub requires the workflow to exist on the default branch for manual dispatch. Obsolete runs in the same workflow and branch or pull request are cancelled.

The Python quality job installs uv 0.9.26, caches its dependency downloads using `model/uv.lock`, uses Python 3.11, synchronizes locked development dependencies, checks dependency consistency and runs Ruff and portable tests. Docker-specific tests are skipped in that job. The independent Docker job builds the existing CPU image, prepares empty data paths, grants the container user access only to output directories, and runs the full synthetic suite including mandatory Docker checks. No datasets, embeddings or model weights are needed or uploaded. The jobs have read-only repository permissions and do not retain checkout credentials.

After the workflow is committed and pushed, inspect the Actions tab, select **Model CI**, and open each job and failed step for logs. Reproduce the checks with the local and Docker commands in the testing section above. A successful GitHub-hosted run is still required to validate the workflow; local checks alone do not establish remote success. GitHub Actions usage limits and charges depend on repository visibility and account plan.

Path-filtered workflows should not be configured as unconditional required checks for all pull requests without an always-running status-check strategy, since unrelated changes can leave a required check pending. Coverage thresholds remain deferred until research code exists. Future CI can add synthetic data validation, preprocessing, metadata matching, leakage, embedding, recommender, active-learning, metric, lightweight training and artifact checks. Continuous Training and large-scale NLP processing belong in separately selected compute environments such as Kaggle, not every push; deployment is not configured.

## Kaggle research environment

Import `notebooks/00_environment_setup.ipynb` into a private Kaggle notebook and attach authorized inputs using the [manual workflow](scripts/kaggle/README.md). `configs/data/kaggle.yaml` records reference settings; the standalone notebook settings cell must be adjusted to match actual mounts. No private dataset location is assumed. Discovery checks only filenames and sizes and reports missing or ambiguous matches; it does not read dataset rows. Each execution writes a uniquely timestamped `reports/environment_manifest_<UTC timestamp>_<unique id>.json` under the configured working root, preserving previous reports. Review outputs before sharing and keep execution outputs and manifests out of Git.

The notebook inspects the managed runtime and imports without installing packages, sets a seed and runs only tiny synthetic checks. The manifest captures versions, platform, input availability, output paths and smoke results; it does not establish full model determinism. Kaggle's managed Python and libraries are independent of the local Windows Python 3.11/uv, VS Code, pytest, Ruff, Docker CPU and GitHub Actions environments. CPU is the default; compatibility and licensed data access must be verified on Kaggle before EDA.

Scholar Inbox originates with [Flicke et al.](https://aclanthology.org/2025.acl-demo.30/) and is distributed through the [authors' repository](https://github.com/avg-dev/scholar_inbox_datasets) under CC BY-NC-ND 4.0. Attribution, non-commercial use and restrictions on distributing adapted material must be considered; do not assume a private cloud upload is authorized. The [arXiv Kaggle data card](https://www.kaggle.com/Cornell-University/arxiv?select=arxiv-metadata-oai-snapshot.json) describes its metadata as CC0, while individual papers can have separate rights. Confirm versions and terms before use. CLI automation is optional future work and no credentials are stored in this project.

The user's prior Kaggle execution reported Python 3.13.18, Linux x86_64 and an accessible arXiv file at `/kaggle/input/datasets/Cornell-University/arxiv/arxiv-metadata-oai-snapshot.json` (5,776,821,150 bytes). All four synthetic smoke checks and output storage passed; Pandera was missing. This differs from the separately validated local Docker CPU environment (Python 3.11.18) and local Windows baseline (Python 3.11.9). The previous manifest was preserved rather than refreshed. The revised notebook needs a fresh Kaggle execution; it does not assert equivalence with `uv.lock` or future module compatibility.

Basic EDA does not require Pandera; future Pandera-based validation does. Scholar Inbox EDA can start locally using the existing `data/raw/scholar_inbox` files after normal license review. To check filenames in the standalone notebook, explicitly set `LOCAL_SCHOLAR_MOUNT` to their absolute directory path. Combined processing requires both datasets, appropriate dependencies and an approved access strategy. Scholar Inbox cloud access remains unresolved; the notebook does not upload data and neither approval flag should be set without actual approval.
