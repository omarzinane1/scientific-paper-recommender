"""Load and validate the local TF-IDF production candidate."""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse

from research_model.utils.integrity import verify_file

REQUIRED_FILES = {
    "matrix.npz",
    "index.parquet",
    "catalog.parquet",
    "global_theta.npy",
    "popularity.npy",
    "vectorizer.joblib",
    "engine.py",
}


@dataclass(frozen=True)
class ModelArtifacts:
    matrix: sparse.csr_matrix
    index: pd.DataFrame
    catalog: pd.DataFrame
    theta: np.ndarray
    popularity: np.ndarray
    weights: np.ndarray
    strength: float
    model_version: str


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def load_artifacts(directory: str | Path) -> ModelArtifacts:
    """Verify a trusted local export before loading its numerical data."""
    directory = Path(directory).resolve()
    require(not directory.name.endswith(".partial"), "Incomplete export")
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    require(manifest["run_id"] == directory.name, "Run ID mismatch")
    require(REQUIRED_FILES <= manifest["files"].keys(), "Missing manifest entries")
    for name, record in manifest["files"].items():
        require(
            Path(name).name == name and "/" not in name and "\\" not in name,
            "Invalid artifact name",
        )
        path = directory / name
        require(path.resolve().parent == directory, "Artifact outside export")
        verify_file(path, record)
    matrix = sparse.load_npz(directory / "matrix.npz").tocsr()
    index = pd.read_parquet(directory / "index.parquet")
    catalog = pd.read_parquet(directory / "catalog.parquet")
    theta = np.load(directory / "global_theta.npy", allow_pickle=False)
    popularity = np.load(directory / "popularity.npy", allow_pickle=False)
    weights = np.asarray(manifest["weights"], dtype=float)
    strength = float(manifest["personal_lambda"])
    rows, features = matrix.shape
    require(rows > 0 and features > 0, "Empty matrix")
    require(matrix.shape == (manifest["rows"], manifest["features"]), "Matrix shape mismatch")
    require(matrix.dtype == np.float32 and matrix.has_canonical_format, "Invalid CSR format")
    require(np.isfinite(matrix.data).all() and (matrix.data >= 0).all(), "Invalid TF-IDF values")
    for start in range(0, rows, 5000):
        block = matrix[start : start + 5000]
        norms = np.asarray(block.multiply(block).sum(axis=1)).ravel()
        require(np.allclose(norms, 1, atol=1e-4), "Invalid TF-IDF row norms")
    require(len(index) == len(catalog) == rows, "Catalogue size mismatch")
    require(index.arxiv_id.notna().all() and index.arxiv_id.is_unique, "Invalid article IDs")
    require(np.array_equal(index.row.to_numpy(), np.arange(rows)), "Invalid row index")
    require(index.arxiv_id.tolist() == catalog.arxiv_id.tolist(), "Catalogue alignment mismatch")
    require(catalog[["title", "abstract"]].notna().all().all(), "Missing metadata")
    require(theta.shape == (features + 1,) and np.isfinite(theta).all(), "Invalid prior")
    require(popularity.shape == (rows,) and np.isfinite(popularity).all(), "Invalid popularity")
    require(((popularity >= 0) & (popularity <= 1)).all(), "Popularity outside [0, 1]")
    require(
        weights.shape == (3,)
        and np.isfinite(weights).all()
        and (weights >= 0).all()
        and np.isclose(weights.sum(), 1),
        "Invalid weights",
    )
    require(np.isfinite(strength) and strength > 0, "Invalid regularization")
    return ModelArtifacts(
        matrix, index, catalog, theta, popularity, weights, strength, manifest["model_version"]
    )
