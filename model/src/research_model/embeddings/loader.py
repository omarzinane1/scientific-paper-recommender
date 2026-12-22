"""Load and validate local TF-IDF and MiniLM production candidates."""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse

from research_model.utils.integrity import verify_file

COMMON_REQUIRED_FILES = {
    "index.parquet",
    "catalog.parquet",
    "global_theta.npy",
    "popularity.npy",
}

TFIDF_REQUIRED_FILES = COMMON_REQUIRED_FILES | {
    "matrix.npz",
    "vectorizer.joblib",
    "engine.py",
}

MINILM_REQUIRED_FILES = COMMON_REQUIRED_FILES | {
    "matrix.npy",
}

REQUIRED_FILES = TFIDF_REQUIRED_FILES

EmbeddingMatrix = sparse.csr_matrix | np.ndarray


@dataclass(frozen=True)
class ModelArtifacts:
    matrix: EmbeddingMatrix
    index: pd.DataFrame
    catalog: pd.DataFrame
    theta: np.ndarray
    popularity: np.ndarray
    weights: np.ndarray
    strength: float
    model_version: str
    representation: str = "TF-IDF"
    matrix_format: str = "sparse_csr"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def resolve_matrix_format(manifest: dict) -> tuple[str, str]:
    """Resolve the representation, including legacy TF-IDF exports."""
    representation = manifest.get("representation", "TF-IDF")

    require(
        representation in {"TF-IDF", "MiniLM"},
        "Unsupported representation",
    )

    expected_format = "dense_npy" if representation == "MiniLM" else "sparse_csr"

    matrix_format = manifest.get("matrix_format", expected_format)

    require(
        matrix_format == expected_format,
        "Representation and matrix format mismatch",
    )

    return representation, matrix_format


def validate_matrix(
    matrix: EmbeddingMatrix,
    manifest: dict,
    representation: str,
) -> None:
    """Validate dimensions, numerical values and L2 normalization."""
    require(matrix.ndim == 2, "Matrix must be two-dimensional")

    rows, features = matrix.shape

    require(rows > 0 and features > 0, "Empty matrix")
    require(
        matrix.shape == (manifest["rows"], manifest["features"]),
        "Matrix shape mismatch",
    )
    require(matrix.dtype == np.float32, "Invalid matrix dtype")

    if representation == "TF-IDF":
        require(sparse.isspmatrix_csr(matrix), "Invalid CSR format")
        require(matrix.has_canonical_format, "Non-canonical CSR matrix")
        require(
            np.isfinite(matrix.data).all() and (matrix.data >= 0).all(),
            "Invalid TF-IDF values",
        )

        for start in range(0, rows, 5000):
            block = matrix[start : start + 5000]
            norms = np.asarray(block.multiply(block).sum(axis=1)).ravel()

            require(
                np.allclose(norms, 1, atol=1e-4, rtol=0),
                "Invalid TF-IDF row norms",
            )

    else:
        require(isinstance(matrix, np.ndarray), "Invalid dense matrix")

        for start in range(0, rows, 5000):
            block = matrix[start : start + 5000]

            require(
                np.isfinite(block).all(),
                "Invalid MiniLM values",
            )

            norms = np.linalg.norm(block, axis=1)

            require(
                np.allclose(norms, 1, atol=1e-4, rtol=0),
                "Invalid MiniLM row norms",
            )


def load_artifacts(directory: str | Path) -> ModelArtifacts:
    """Verify and load a trusted local model export."""
    directory = Path(directory).resolve()

    require(
        not directory.name.endswith(".partial"),
        "Incomplete export",
    )

    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))

    require(
        manifest["run_id"] == directory.name,
        "Run ID mismatch",
    )

    representation, matrix_format = resolve_matrix_format(manifest)

    required_files = MINILM_REQUIRED_FILES if representation == "MiniLM" else TFIDF_REQUIRED_FILES

    require(
        required_files <= manifest["files"].keys(),
        "Missing manifest entries",
    )

    for name, record in manifest["files"].items():
        require(
            Path(name).name == name and "/" not in name and "\\" not in name,
            "Invalid artifact name",
        )

        path = directory / name

        require(
            path.resolve().parent == directory,
            "Artifact outside export",
        )

        verify_file(path, record)

    if representation == "MiniLM":
        matrix = np.load(
            directory / "matrix.npy",
            allow_pickle=False,
            mmap_mode="r",
        )
    else:
        matrix = sparse.load_npz(directory / "matrix.npz").tocsr()

    validate_matrix(matrix, manifest, representation)

    index = pd.read_parquet(directory / "index.parquet")
    catalog = pd.read_parquet(directory / "catalog.parquet")

    theta = np.load(
        directory / "global_theta.npy",
        allow_pickle=False,
    )

    popularity = np.load(
        directory / "popularity.npy",
        allow_pickle=False,
    )

    weights = np.asarray(manifest["weights"], dtype=float)
    strength = float(manifest["personal_lambda"])

    rows, features = matrix.shape

    require(
        len(index) == len(catalog) == rows,
        "Catalogue size mismatch",
    )

    require(
        index.arxiv_id.notna().all() and index.arxiv_id.is_unique,
        "Invalid article IDs",
    )

    require(
        np.array_equal(index.row.to_numpy(), np.arange(rows)),
        "Invalid row index",
    )

    require(
        index.arxiv_id.tolist() == catalog.arxiv_id.tolist(),
        "Catalogue alignment mismatch",
    )

    require(
        catalog[["title", "abstract"]].notna().all().all(),
        "Missing metadata",
    )

    require(
        theta.shape == (features + 1,) and np.isfinite(theta).all(),
        "Invalid prior",
    )

    require(
        popularity.shape == (rows,) and np.isfinite(popularity).all(),
        "Invalid popularity",
    )

    require(
        ((popularity >= 0) & (popularity <= 1)).all(),
        "Popularity outside [0, 1]",
    )

    require(
        weights.shape == (3,)
        and np.isfinite(weights).all()
        and (weights >= 0).all()
        and np.isclose(weights.sum(), 1),
        "Invalid weights",
    )

    require(
        np.isfinite(strength) and strength > 0,
        "Invalid regularization",
    )

    model_version = manifest["model_version"]

    require(
        isinstance(model_version, str) and bool(model_version.strip()),
        "Invalid model version",
    )

    return ModelArtifacts(
        matrix=matrix,
        index=index,
        catalog=catalog,
        theta=theta,
        popularity=popularity,
        weights=weights,
        strength=strength,
        model_version=model_version,
        representation=representation,
        matrix_format=matrix_format,
    )
