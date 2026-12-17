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

## Scholar Inbox exploratory analysis

The exploratory code under `src/research_model/data/` reads the explicit and implicit CSV files as strings without modifying them and computes aggregate counts, unique-pair sparsity, historical activity, onboarding label-availability bounds, overlaps and monthly activity. Configuration lives in `configs/data/eda.yaml`; relative paths are resolved from `model/` in Windows and Docker. The notebook `notebooks/01_exploratory_data_analysis.ipynb` calls these modules and avoids showing interaction records.

From `model/`, run `uv run --locked --no-sync python scripts/run_eda.py --config configs/data/eda.yaml`; in the CPU container use `docker compose run --rm model-cpu python scripts/run_eda.py --config configs/data/eda.yaml`. See `python scripts/run_eda.py --help` for file and output overrides. Output is restricted to ignored `artifacts/reports/eda/<unique-run>/` directories, with aggregate CSV and JSON files, a report, figures and a manifest containing source hashes, configuration, environment and provenance. Source hashes are checked before and after analysis. The exporter checks selected group counts and complements and aborts for small groups; this is not a complete disclosure-control guarantee, so review aggregates and cross-table inference before sharing. The CSV reader preserves empty fields as empty strings, so blank and in-memory null counts have distinct meanings.

The exploratory tests use fictional fixtures and no real interactions. Rating sign interpretation and the UTC treatment of naive timestamps are explicit assumptions, not confirmed source semantics. Popularity is not answerability; unobserved pairs are not negatives; implicit events are not positive ratings. Low historical activity and budget eligibility are proxies, not observed onboarding behavior. Selection, exposure and missing-not-at-random effects limit conclusions. DS-07 should validate data semantics, schemas and leakage safeguards; Kaggle arXiv metadata integration belongs to a later mission.

## Data validation

DS-07 specifies contracts for the original Scholar Inbox CSV files. EDA describes observations; validation checks whether inputs satisfy explicit contracts; preprocessing decisions belong to DS-08. `configs/data/validation.yaml` defines paths, accepted rating tokens, timestamp policy and severities. `src/research_model/validation/` contains non-coercing Pandera schemas, aggregate quality checks, reporting and orchestration. The French notebook `notebooks/02_data_validation.ipynb` calls the same pipeline.

From `model/`, run `uv run --locked --no-sync python scripts/validate_data.py --config configs/data/validation.yaml`. In Docker use `docker compose run --rm model-cpu python scripts/validate_data.py --config configs/data/validation.yaml`. The CLI supports `--explicit`, `--implicit`, `--output`, `--fail-fast` and `--help`. A blocking error exits nonzero; warnings alone do not. Defaults resolve paths from `model/` and produce uniquely named, Git-ignored runs under `artifacts/reports/validation/`; custom output locations need their own privacy and Git-ignore review.

Each run records source sizes and streamed SHA-256 hashes, configuration and aggregate results in JSON, CSV and Markdown. Reports contain no individual identifiers or rows. Selected small-group counts and complements trigger suppression, but this is not a guarantee against all cross-table inference; review before sharing. The pipeline checks source hashes before and after validation. IDs remain strings, including legacy arXiv formats; no normalization occurs. Both `1` and `-1` are accepted as observed raw tokens, while their precise sentiment mapping remains unverified.

Missing timestamps are allowed and reported as warnings by default; invalid nonempty timestamps block validation. Parsing uses a separate series with mixed formats and treats naive dates as UTC for checking only; the source timezone remains unconfirmed. Exact duplicates and repeated pairs are warnings by default, differing times informational, and contradictory ratings separate warnings; severities are configurable. No rows are removed, no timestamps imputed and implicit feedback is not converted to a rating. Tests use synthetic data. Kaggle's currently observed environment lacks Pandera; this local/Docker validation does not install it there.

## Event-level preprocessing

DS-08 derives event-level research tables only after the DS-07 contracts pass. Validation detects issues; preprocessing applies the explicitly configured transformations without altering the original CSV files. Configuration is in `configs/data/preprocessing.yaml`; reusable identifier, rating, timestamp and duplicate operations are in `src/research_model/preprocessing/`. The French notebook `notebooks/03_preprocessing.ipynb` uses the same pipeline.

`user_id`, `arxiv_id`, `rating` and `time` remain as read from the raw files. `user_id_raw` also retains the original user token, while `user_id_normalized` and `arxiv_id_normalized` strip surrounding whitespace by default. The default arXiv policy preserves version suffixes and supports legacy identifiers; optional `strip_suffix` removes only a trailing `v` followed by a positive version number in the derived field. URL prefixes are not removed. Potential normalization collisions and normalized-pair rating conflicts are counted.

The observed rating tokens `1` and `-1` are preserved as strings. Their sign-to-sentiment mapping has not been verified, so no binary label is generated and an unverified mapping is rejected. Implicit events receive no rating. `timestamp_utc` is a separate timezone-aware column; blank timestamps remain missing and nonempty invalid values block the run. Naive input timestamps are interpreted as UTC by explicit assumption; their source timezone remains unknown.

The default event-level policy retains exact duplicates, repeated interactions and contradictory ratings. Configuration may instead remove exact duplicate raw rows or stop on contradictory ratings, including conflicts introduced by identifier normalization. Raw files are never changed and no pair-level aggregation or experimental split is produced. Original row order is preserved, retaining the first occurrence if exact duplicate removal is enabled.

From `model/`, run `uv run --locked --no-sync python scripts/preprocess_data.py --config configs/data/preprocessing.yaml`; Docker uses `docker compose run --rm model-cpu python scripts/preprocess_data.py --config configs/data/preprocessing.yaml`. The CLI supports `--explicit`, `--implicit`, `--output` and `--help`; output overrides must remain under the processed Scholar Inbox root. Each run writes `explicit_interactions.parquet`, `implicit_interactions.parquet`, a summary and manifest to the Git-ignored `data/processed/scholar_inbox/<run_id>/`, and aggregate reports to `model/artifacts/reports/preprocessing/<run_id>/`.

Source hashes are checked before and after processing; the manifest records source and output hashes, schema, configuration and dependency versions. Parquet output is read back and checked against the in-memory tables. Synthetic tests check determinism and data preservation; byte-identical hashes are only expected with the same inputs, configuration and compatible writer environment. Processed tables contain user identifiers and must remain local and Git-ignored. Reports omit individual records and conservatively suppress small groups, but require disclosure review before sharing. Future work will integrate arXiv metadata; no metadata download, recommender training or train/test split occurs here.
# DS-09 — métadonnées arXiv

Le pipeline prépare par lecture progressive les métadonnées publiques arXiv pour une future représentation de contenu : identifiant brut et normalisé, titre, résumé, auteurs, catégories, DOI et date de mise à jour. Les textes bruts sont conservés avec des variantes où seuls les espaces sont normalisés. La politique d'identifiants suit DS-08 : suppression des espaces et conservation des suffixes de version par défaut, avec prise en charge des identifiants historiques. Les métadonnées manquantes et les doublons sont comptés ; un conflit interrompt la publication. Aucun embedding n'est généré.

Le snapshot Kaggle vérifié précédemment se trouve à `/kaggle/input/datasets/Cornell-University/arxiv/arxiv-metadata-oai-snapshot.json` (5 776 821 150 octets observés). La lecture par lots et l'écriture Parquet sont bornées en mémoire ; les clés de déduplication sont stockées temporairement sur disque. Les instructions manuelles, les artefacts et la distinction entre droits sur métadonnées et contenu figurent dans [le guide Kaggle](scripts/kaggle/README.md).

Les interactions Scholar Inbox et le catalogue de leurs articles restent locaux. Après transfert manuel autorisé de l'artefact arXiv, une jointure gauche locale conserve aussi les articles non appariés et produit uniquement des rapports agrégés dans les répertoires ignorés. **Exécution réelle Kaggle : NOT EXECUTED. Jointure réelle et couverture : NOT EXECUTED.** Les tests utilisent des données synthétiques ; DS-10 est une étape future consacrée aux représentations NLP.
