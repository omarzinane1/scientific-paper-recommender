"""Validate production artifact loading and corruption detection."""

import hashlib
import json

import numpy as np
import pandas as pd
import pytest
from scipy import sparse

from research_model.embeddings.loader import load_artifacts


def file_record(path):
    return {
        "bytes": path.stat().st_size,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def read_manifest(directory):
    return json.loads((directory / "manifest.json").read_text(encoding="utf-8"))


def write_manifest(directory, manifest):
    (directory / "manifest.json").write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8",
    )


def update_manifest(directory, **changes):
    manifest = read_manifest(directory)
    manifest.update(changes)
    write_manifest(directory, manifest)


def refresh_checksum(directory, filename):
    manifest = read_manifest(directory)
    manifest["files"][filename] = file_record(directory / filename)
    write_manifest(directory, manifest)


@pytest.fixture
def make_export(tmp_path):
    def create(representation="MiniLM", legacy=False):
        directory = tmp_path / "test-export"
        directory.mkdir()

        matrix = np.array(
            [
                [1, 0, 0],
                [0, 1, 0],
                [0, 0, 1],
                [0.6, 0.8, 0],
            ],
            dtype=np.float32,
        )

        if representation == "MiniLM":
            matrix[0, 0] = -1

            np.save(directory / "matrix.npy", matrix)

            matrix_format = "dense_npy"

        else:
            sparse.save_npz(
                directory / "matrix.npz",
                sparse.csr_matrix(matrix),
            )

            # Legacy required files are verified but not executed.
            (directory / "vectorizer.joblib").write_bytes(b"synthetic-vectorizer")

            (directory / "engine.py").write_text(
                "# Synthetic legacy artifact\n",
                encoding="utf-8",
            )

            matrix_format = "sparse_csr"

        ids = [
            "2401.00001",
            "2401.00002",
            "2401.00003",
            "2401.00004",
        ]

        index = pd.DataFrame(
            {
                "arxiv_id": ids,
                "row": np.arange(4),
            }
        )

        catalog = pd.DataFrame(
            {
                "arxiv_id": ids,
                "title": [
                    "Machine learning",
                    "Active learning",
                    "Information retrieval",
                    "Scientific recommendation",
                ],
                "abstract": [
                    "Synthetic abstract one.",
                    "Synthetic abstract two.",
                    "Synthetic abstract three.",
                    "Synthetic abstract four.",
                ],
                "authors": ["Synthetic Author"] * 4,
                "categories": ["cs.LG"] * 4,
            }
        )

        index.to_parquet(
            directory / "index.parquet",
            index=False,
        )

        catalog.to_parquet(
            directory / "catalog.parquet",
            index=False,
        )

        np.save(
            directory / "global_theta.npy",
            np.zeros(4, dtype=np.float64),
        )

        np.save(
            directory / "popularity.npy",
            np.array([0, 0.25, 0.5, 1], dtype=np.float64),
        )

        manifest = {
            "run_id": directory.name,
            "model_version": "synthetic-test-model",
            "status": "experimental_candidate",
            "representation": representation,
            "matrix_format": matrix_format,
            "rows": 4,
            "features": 3,
            "weights": [0.5, 0.25, 0.25],
            "personal_lambda": 0.01,
            "files": {
                path.name: file_record(path) for path in directory.iterdir() if path.is_file()
            },
        }

        if legacy:
            manifest.pop("representation")
            manifest.pop("matrix_format")

        write_manifest(directory, manifest)

        return directory

    return create


# ---------------------------------------------------------
# Valid exports
# ---------------------------------------------------------


def test_valid_minilm_export(make_export):
    directory = make_export("MiniLM")

    artifacts = load_artifacts(directory)

    assert artifacts.representation == "MiniLM"
    assert artifacts.matrix_format == "dense_npy"
    assert isinstance(artifacts.matrix, np.memmap)
    assert not artifacts.matrix.flags.writeable
    assert artifacts.matrix.shape == (4, 3)
    assert artifacts.matrix.dtype == np.float32

    # Negative values are valid for semantic embeddings.
    assert artifacts.matrix[0, 0] == -1

    assert artifacts.theta.shape == (4,)
    assert artifacts.popularity.shape == (4,)
    assert artifacts.strength == 0.01

    np.testing.assert_allclose(
        artifacts.weights,
        [0.5, 0.25, 0.25],
    )


def test_valid_tfidf_export(make_export):
    directory = make_export("TF-IDF")

    artifacts = load_artifacts(directory)

    assert artifacts.representation == "TF-IDF"
    assert artifacts.matrix_format == "sparse_csr"
    assert sparse.isspmatrix_csr(artifacts.matrix)
    assert artifacts.matrix.shape == (4, 3)
    assert artifacts.matrix.has_canonical_format


def test_legacy_tfidf_manifest(make_export):
    directory = make_export("TF-IDF", legacy=True)

    artifacts = load_artifacts(directory)

    assert artifacts.representation == "TF-IDF"
    assert artifacts.matrix_format == "sparse_csr"


# ---------------------------------------------------------
# Manifest validation
# ---------------------------------------------------------


@pytest.mark.parametrize(
    "changes,message",
    [
        (
            {"run_id": "wrong-run"},
            "Run ID mismatch",
        ),
        (
            {"representation": "unknown"},
            "Unsupported representation",
        ),
        (
            {"matrix_format": "sparse_csr"},
            "Representation and matrix format mismatch",
        ),
        (
            {"rows": 999},
            "Matrix shape mismatch",
        ),
        (
            {"features": 999},
            "Matrix shape mismatch",
        ),
        (
            {"weights": [0.5, 0.5]},
            "Invalid weights",
        ),
        (
            {"weights": [0.5, 0.5, 0.5]},
            "Invalid weights",
        ),
        (
            {"weights": [-0.1, 0.6, 0.5]},
            "Invalid weights",
        ),
        (
            {"weights": [float("nan"), 0.5, 0.5]},
            "Invalid weights",
        ),
        (
            {"personal_lambda": 0},
            "Invalid regularization",
        ),
        (
            {"personal_lambda": -1},
            "Invalid regularization",
        ),
        (
            {"personal_lambda": float("inf")},
            "Invalid regularization",
        ),
        (
            {"model_version": ""},
            "Invalid model version",
        ),
        (
            {"model_version": "   "},
            "Invalid model version",
        ),
    ],
)
def test_invalid_manifest(make_export, changes, message):
    directory = make_export()

    update_manifest(directory, **changes)

    with pytest.raises(ValueError, match=message):
        load_artifacts(directory)


def test_missing_manifest_entry(make_export):
    directory = make_export()

    manifest = read_manifest(directory)
    manifest["files"].pop("matrix.npy")

    write_manifest(directory, manifest)

    with pytest.raises(
        ValueError,
        match="Missing manifest entries",
    ):
        load_artifacts(directory)


def test_incomplete_export(make_export):
    directory = make_export()

    partial = directory.with_name(directory.name + ".partial")

    directory.rename(partial)

    with pytest.raises(ValueError, match="Incomplete export"):
        load_artifacts(partial)


def test_invalid_artifact_name(make_export):
    directory = make_export()

    manifest = read_manifest(directory)

    manifest["files"]["../outside.npy"] = {
        "bytes": 0,
        "sha256": "0" * 64,
    }

    write_manifest(directory, manifest)

    with pytest.raises(ValueError, match="Invalid artifact name"):
        load_artifacts(directory)


# ---------------------------------------------------------
# File integrity
# ---------------------------------------------------------


def test_missing_artifact_file(make_export):
    directory = make_export()

    (directory / "matrix.npy").unlink()

    with pytest.raises((OSError, ValueError, RuntimeError)):
        load_artifacts(directory)


def test_checksum_mismatch(make_export):
    directory = make_export()

    path = directory / "matrix.npy"

    original = path.read_bytes()

    corrupted = bytearray(original)
    corrupted[-1] ^= 1

    path.write_bytes(corrupted)

    # File size is unchanged, but SHA-256 must differ.
    assert path.stat().st_size == len(original)

    with pytest.raises((OSError, ValueError, RuntimeError)):
        load_artifacts(directory)


def test_file_size_mismatch(make_export):
    directory = make_export()

    path = directory / "matrix.npy"

    with path.open("ab") as file:
        file.write(b"unexpected-content")

    with pytest.raises((OSError, ValueError, RuntimeError)):
        load_artifacts(directory)


# ---------------------------------------------------------
# Dense matrix validation
# ---------------------------------------------------------


@pytest.mark.parametrize(
    "value",
    [float("nan"), float("inf"), float("-inf")],
)
def test_nonfinite_minilm_values(make_export, value):
    directory = make_export()

    path = directory / "matrix.npy"

    matrix = np.load(path, allow_pickle=False)
    matrix[0, 0] = value

    np.save(path, matrix)

    refresh_checksum(directory, "matrix.npy")

    with pytest.raises(ValueError, match="Invalid MiniLM values"):
        load_artifacts(directory)


@pytest.mark.parametrize("scale", [0.0, 2.0])
def test_invalid_minilm_norms(make_export, scale):
    directory = make_export()

    path = directory / "matrix.npy"

    matrix = np.load(path, allow_pickle=False)
    matrix[0] *= scale

    np.save(path, matrix)

    refresh_checksum(directory, "matrix.npy")

    with pytest.raises(ValueError, match="Invalid MiniLM row norms"):
        load_artifacts(directory)


def test_invalid_matrix_dtype(make_export):
    directory = make_export()

    path = directory / "matrix.npy"

    matrix = np.load(path, allow_pickle=False)

    np.save(path, matrix.astype(np.float64))

    refresh_checksum(directory, "matrix.npy")

    with pytest.raises(ValueError, match="Invalid matrix dtype"):
        load_artifacts(directory)


def test_invalid_matrix_dimensions(make_export):
    directory = make_export()

    path = directory / "matrix.npy"

    matrix = np.load(path, allow_pickle=False)

    np.save(path, matrix.ravel())

    refresh_checksum(directory, "matrix.npy")

    with pytest.raises(
        ValueError,
        match="Matrix must be two-dimensional",
    ):
        load_artifacts(directory)


# ---------------------------------------------------------
# Sparse matrix validation
# ---------------------------------------------------------


@pytest.mark.parametrize(
    "value",
    [-1.0, float("nan"), float("inf")],
)
def test_invalid_tfidf_values(make_export, value):
    directory = make_export("TF-IDF")

    path = directory / "matrix.npz"

    matrix = sparse.load_npz(path).tocsr()
    matrix.data[0] = value

    sparse.save_npz(path, matrix)

    refresh_checksum(directory, "matrix.npz")

    with pytest.raises(ValueError, match="Invalid TF-IDF values"):
        load_artifacts(directory)


def test_invalid_tfidf_norms(make_export):
    directory = make_export("TF-IDF")

    path = directory / "matrix.npz"

    matrix = sparse.load_npz(path).tocsr()
    matrix.data[0] *= 2

    sparse.save_npz(path, matrix)

    refresh_checksum(directory, "matrix.npz")

    with pytest.raises(
        ValueError,
        match="Invalid TF-IDF row norms",
    ):
        load_artifacts(directory)


# ---------------------------------------------------------
# Catalogue and index validation
# ---------------------------------------------------------


def test_duplicate_article_ids(make_export):
    directory = make_export()

    path = directory / "index.parquet"

    index = pd.read_parquet(path)
    index.loc[1, "arxiv_id"] = index.loc[0, "arxiv_id"]

    index.to_parquet(path, index=False)

    refresh_checksum(directory, "index.parquet")

    with pytest.raises(ValueError, match="Invalid article IDs"):
        load_artifacts(directory)


def test_null_article_id(make_export):
    directory = make_export()

    path = directory / "index.parquet"

    index = pd.read_parquet(path)
    index.loc[0, "arxiv_id"] = None

    index.to_parquet(path, index=False)

    refresh_checksum(directory, "index.parquet")

    with pytest.raises(ValueError, match="Invalid article IDs"):
        load_artifacts(directory)


def test_invalid_row_index(make_export):
    directory = make_export()

    path = directory / "index.parquet"

    index = pd.read_parquet(path)
    index.loc[0, "row"] = 999

    index.to_parquet(path, index=False)

    refresh_checksum(directory, "index.parquet")

    with pytest.raises(ValueError, match="Invalid row index"):
        load_artifacts(directory)


def test_catalogue_alignment_mismatch(make_export):
    directory = make_export()

    path = directory / "catalog.parquet"

    catalog = pd.read_parquet(path)
    catalog = catalog.iloc[::-1].reset_index(drop=True)

    catalog.to_parquet(path, index=False)

    refresh_checksum(directory, "catalog.parquet")

    with pytest.raises(
        ValueError,
        match="Catalogue alignment mismatch",
    ):
        load_artifacts(directory)


def test_catalogue_size_mismatch(make_export):
    directory = make_export()

    path = directory / "catalog.parquet"

    catalog = pd.read_parquet(path).iloc[:-1]

    catalog.to_parquet(path, index=False)

    refresh_checksum(directory, "catalog.parquet")

    with pytest.raises(ValueError, match="Catalogue size mismatch"):
        load_artifacts(directory)


@pytest.mark.parametrize("column", ["title", "abstract"])
def test_missing_metadata(make_export, column):
    directory = make_export()

    path = directory / "catalog.parquet"

    catalog = pd.read_parquet(path)
    catalog.loc[0, column] = None

    catalog.to_parquet(path, index=False)

    refresh_checksum(directory, "catalog.parquet")

    with pytest.raises(ValueError, match="Missing metadata"):
        load_artifacts(directory)


# ---------------------------------------------------------
# Prior and popularity validation
# ---------------------------------------------------------


@pytest.mark.parametrize(
    "theta",
    [
        [0, 0],
        [0, 0, 0, float("nan")],
        [0, 0, 0, float("inf")],
    ],
)
def test_invalid_prior(make_export, theta):
    directory = make_export()

    np.save(
        directory / "global_theta.npy",
        np.asarray(theta, dtype=np.float64),
    )

    refresh_checksum(directory, "global_theta.npy")

    with pytest.raises(ValueError, match="Invalid prior"):
        load_artifacts(directory)


@pytest.mark.parametrize(
    "popularity,message",
    [
        (
            [0, 1],
            "Invalid popularity",
        ),
        (
            [0, 0.5, 1, float("nan")],
            "Invalid popularity",
        ),
        (
            [0, 0.5, 1, float("inf")],
            "Invalid popularity",
        ),
        (
            [-0.1, 0.5, 0.75, 1],
            r"Popularity outside \[0, 1\]",
        ),
        (
            [0, 0.5, 0.75, 1.1],
            r"Popularity outside \[0, 1\]",
        ),
    ],
)
def test_invalid_popularity(make_export, popularity, message):
    directory = make_export()

    np.save(
        directory / "popularity.npy",
        np.asarray(popularity, dtype=np.float64),
    )

    refresh_checksum(directory, "popularity.npy")

    with pytest.raises(ValueError, match=message):
        load_artifacts(directory)
