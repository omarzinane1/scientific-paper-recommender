"""Validate recommendation parity between dense and sparse matrices."""

import numpy as np
import pytest
from scipy import sparse

from research_model.recommenders.engine import RecommendationEngine


@pytest.fixture
def matrix():
    rng = np.random.default_rng(42)

    X = rng.random((30, 8)).astype(np.float32)

    X /= np.linalg.norm(X, axis=1, keepdims=True)

    return X


@pytest.fixture
def engines(matrix):
    rng = np.random.default_rng(42)

    theta = rng.normal(size=9)
    popularity = np.linspace(0, 1, len(matrix))
    weights = [0.50, 0.25, 0.25]
    strength = 0.01

    dense = RecommendationEngine(
        matrix,
        theta,
        popularity,
        weights,
        strength,
    )

    csr = RecommendationEngine(
        sparse.csr_matrix(matrix),
        theta,
        popularity,
        weights,
        strength,
    )

    return dense, csr


@pytest.mark.parametrize(
    "answers",
    [
        {},
        {0: "like"},
        {0: "dislike"},
        {0: "skip"},
        {0: "like", 1: "dislike"},
        {0: "like", 1: "skip", 2: "dislike"},
    ],
)
def test_logits_parity(engines, answers):
    dense, csr = engines

    np.testing.assert_allclose(
        dense.logits(answers),
        csr.logits(answers),
        atol=1e-6,
        rtol=1e-6,
    )


@pytest.mark.parametrize(
    "answers",
    [
        {},
        {0: "like"},
        {0: "dislike"},
        {0: "skip"},
        {0: "like", 1: "dislike"},
    ],
)
def test_question_parity(engines, answers):
    dense, csr = engines

    assert dense.next_question(
        answers,
        excluded={10, 11},
    ) == csr.next_question(
        answers,
        excluded={10, 11},
    )


@pytest.mark.parametrize(
    "answers",
    [
        {},
        {0: "like"},
        {0: "dislike"},
        {0: "skip"},
        {0: "like", 1: "dislike"},
    ],
)
def test_ranking_parity(engines, answers):
    dense, csr = engines

    dense_ranked = dense.recommend(
        answers,
        k=10,
        excluded={10, 11},
    )

    csr_ranked = csr.recommend(
        answers,
        k=10,
        excluded={10, 11},
    )

    assert [r for r, _ in dense_ranked] == [r for r, _ in csr_ranked]

    np.testing.assert_allclose(
        [s for _, s in dense_ranked],
        [s for _, s in csr_ranked],
        atol=1e-6,
        rtol=1e-6,
    )


def test_negative_dense_embeddings():
    X = np.array(
        [
            [1, 0],
            [-1, 0],
            [0, 1],
            [0, -1],
        ],
        dtype=np.float32,
    )

    engine = RecommendationEngine(
        X,
        np.zeros(3),
        np.zeros(4),
        [0, 1, 0],
        0.01,
    )

    assert engine.next_question({0: "skip"}) == 1


def test_memmap_support(tmp_path, matrix):
    path = tmp_path / "matrix.npy"

    np.save(path, matrix)

    X = np.load(
        path,
        mmap_mode="r",
        allow_pickle=False,
    )

    engine = RecommendationEngine(
        X,
        np.zeros(matrix.shape[1] + 1),
        np.zeros(len(matrix)),
        [0.50, 0.25, 0.25],
        0.01,
    )

    assert engine.X is X
    assert not engine.X.flags.writeable
    assert len(engine.recommend({0: "like"}, k=10)) == 10


def test_skip_preserves_prior(engines):
    dense, _ = engines

    np.testing.assert_array_equal(
        dense.logits({0: "skip"}),
        dense.prior,
    )


def test_dense_feedback_direction(engines):
    dense, _ = engines

    assert dense.logits({0: "like"})[0] > dense.prior[0]

    assert dense.logits({0: "dislike"})[0] < dense.prior[0]


def test_dense_budget_and_exclusions(engines):
    dense, _ = engines

    answers = {
        0: "like",
        1: "dislike",
        2: "skip",
    }

    assert dense.next_question(answers, budget=3) is None

    excluded = {3, 4, 5}

    ranked = dense.recommend(
        answers,
        k=10,
        excluded=excluded,
    )

    assert len(ranked) == 10

    assert not ({row for row, _ in ranked} & (set(answers) | excluded))


def test_dense_all_candidates_excluded(engines):
    dense, _ = engines

    excluded = set(range(dense.X.shape[0]))

    assert dense.next_question({}, excluded=excluded) is None

    assert dense.recommend({}, excluded=excluded) == []
