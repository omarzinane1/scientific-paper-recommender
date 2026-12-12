# Kaggle research workspace

This is a manual workflow. The setup notebook has been executed on Kaggle, but this revised version and approved Scholar Inbox cloud access remain to be verified there. The setup notebook is `model/notebooks/00_environment_setup.ipynb` and the reference configuration is `model/configs/data/kaggle.yaml`. The notebook is standalone: edit its settings cell to match the actual mounts; it does not automatically load the YAML file.

1. Open [Kaggle](https://www.kaggle.com/) and create a private research notebook.
2. Import `00_environment_setup.ipynb` through the notebook editor's file upload/import control. Kaggle's interface can change; consult its [notebook documentation](https://www.kaggle.com/docs/notebooks) if labels differ.
3. Select CPU in notebook settings. Use GPU only in a later, explicitly scoped mission.
4. Use Add Input/Add Data to attach [Cornell-University/arxiv](https://www.kaggle.com/datasets/Cornell-University/arxiv). Check the attached dataset version and actual mount path.
5. Review the Scholar Inbox license and determine an approved cloud-access method before transferring or attaching its original `rated_papers.csv` and `implicit_interactions.csv`. Private upload alone does not establish permission. If access is not approved, leave them unattached and record the blocker.
6. Check input paths and edit the notebook settings if necessary. Run all cells in order and review runtime, missing dependencies, duplicate files and readiness.
7. Save a private notebook version with outputs, after reviewing them for sensitive paths; download the current `reports/environment_manifest_<UTC timestamp>_<unique id>.json` if needed. Each execution creates a new report and preserves earlier reports. Keep notebook source synchronized with GitHub with execution counts and outputs cleared; do not commit manifests or dataset contents.

Disable Internet when the required dependencies and authorized inputs are already present. A missing dependency requires a developer-reviewed compatible Kaggle environment, not an automatic installation. Kaggle has a managed Python environment and may differ from the local Python 3.11/uv lock or the Docker image; do not assume that Docker Compose runs on Kaggle. Record the actual dataset versions manually where available.

## Observed environments and stage readiness

The user's completed Kaggle run reported Linux x86_64, Python 3.13.18, 4 CPUs, 33,658,163,200 bytes RAM and 20,940,546,048 bytes free storage. It reported NumPy 2.1.3, pandas 2.3.3, SciPy 1.16.3, matplotlib 3.10.0, seaborn 0.13.2, PyArrow 23.0.1, scikit-learn 1.6.1 and PyYAML 6.0.3; Pandera was missing. All four synthetic checks and output storage passed. The observed arXiv file was `/kaggle/input/datasets/Cornell-University/arxiv/arxiv-metadata-oai-snapshot.json` (5,776,821,150 bytes). These are prior-run observations, not a guarantee about future runtimes or dataset versions. The old manifest was preserved during that run and does not describe its latest execution.

The separately validated local Docker CPU environment uses Linux Python 3.11.18 and `/opt/venv`; local Windows uses Python 3.11.9 with uv. The Kaggle environment does not reproduce the local lock exactly. Future research modules need compatibility checks on their actual supported runtimes.

Pandera is required for future Pandera-based validation, not basic EDA; it remains in the local locked environment. On Kaggle, its absence blocks that validation stage, and is not silently installed. Local Scholar Inbox EDA can start independently of Kaggle and arXiv after normal license review: in the notebook settings explicitly set `LOCAL_SCHOLAR_MOUNT` to the absolute repository `data/raw/scholar_inbox` path. Default local checks use temporary roots and do not inspect the files. Combined processing requires both inputs, the relevant dependencies and an approved access strategy; Kaggle access to Scholar Inbox also requires explicit cloud approval. Leave both approval flags false until actually approved. Stage readiness only checks the current execution and does not certify scientific correctness.

## Provenance and licensing

[Scholar Inbox datasets](https://github.com/avg-dev/scholar_inbox_datasets) are associated with [Flicke et al., ACL 2025](https://aclanthology.org/2025.acl-demo.30/), and their repository provides [CC BY-NC-ND 4.0](https://github.com/avg-dev/scholar_inbox_datasets/blob/main/LICENSE). Credit the authors, provide source and license links and indicate changes; commercial use is restricted, and distributing adapted material is not permitted under the license. Review applicable rights and publication plans, including derived data and individual interactions, before sharing; seek permission or advice where needed. Preserve originals. Published estimates of 774k ratings and 556k interactions are not verified local counts.

The [Cornell arXiv data card](https://www.kaggle.com/Cornell-University/arxiv?select=arxiv-metadata-oai-snapshot.json) identifies its metadata as CC0 1.0; individual papers may have different terms. Confirm the current data card and version at attachment time. Do not publish datasets or user interactions from this workflow.

## Optional future CLI authentication

The [official Kaggle CLI authentication guide](https://github.com/Kaggle/kaggle-cli/blob/main/docs/README.md#authentication) describes browser OAuth, an API-token environment variable, an access-token file, and legacy `kaggle.json` credentials. The CLI is not required for this mission. Never put credentials in notebook cells or Git; use the official guidance if automation is later approved. No credentials or remote configuration are needed for the manual steps above.

## Planned notebook sequence

Only `00_environment_setup.ipynb` exists in this mission. Planned: `01_exploratory_data_analysis.ipynb`, `02_data_preprocessing.ipynb`, `03_metadata_enrichment.ipynb`, `04_text_embeddings.ipynb`, `05_recommendation_engine.ipynb`, `06_active_learning_baselines.ipynb`, `07_hybrid_active_learning.ipynb`, `08_model_evaluation.ipynb`, and `09_ablation_study.ipynb`. Future notebooks should call reusable `src/research_model` modules rather than duplicating production logic.
