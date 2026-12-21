"""Tests for the hybrid recommendation engine."""

import numpy as np
import pytest
from scipy.sparse import csr_matrix
from scipy.special import expit

from research_model.recommenders.engine import RecommendationEngine


@pytest.fixture
def engine():
    matrix = np.array(
        [
            [1, 0, 0],
            [0, 1, 0],
            [0, 0, 1],
            [1, 1, 0],
            [1, 0, 1],
            [0, 1, 1],
        ],
        dtype=np.float32,
    )
    matrix /= np.linalg.norm(matrix, axis=1, keepdims=True)

    return RecommendationEngine(
        csr_matrix(matrix),
        np.array([0.2, -0.1, 0.3, 0.0]),
        np.array([0.8, 0.5, 0.2, 1.0, 0.4, 0.6]),
        np.array([0.25, 0.25, 0.5]),
        0.01,
    )


def test_global_prior(engine):
    expected = engine.X @ engine.theta[:-1] + engine.theta[-1]
    np.testing.assert_allclose(engine.logits({}), expected)


def test_skip_preserves_prior(engine):
    np.testing.assert_allclose(
        engine.logits({0: "skip"}),
        engine.logits({}),
    )


def test_like_increases_score(engine):
    assert engine.logits({0: "like"})[0] > engine.prior[0]


def test_dislike_decreases_score(engine):
    assert engine.logits({0: "dislike"})[0] < engine.prior[0]


def test_single_class_feedback(engine):
    for value in ("like", "dislike"):
        logits = engine.logits({0: value, 1: value})
        assert np.isfinite(logits).all()


def test_no_repeated_questions(engine):
    answers = {}
    for _ in range(5):
        row = engine.next_question(answers, budget=5)
        assert row is not None
        assert row not in answers
        answers[row] = "skip"

    assert engine.next_question(answers, budget=5) is None


def test_zero_budget(engine):
    assert engine.next_question({}, budget=0) is None


def test_exhausted_catalog(engine):
    answers = dict.fromkeys(range(6), "skip")
    assert engine.next_question(answers, budget=20) is None
    assert engine.recommend(answers, k=10) == []


def test_ranking(engine):
    answers = {0: "like", 1: "dislike", 2: "skip"}
    ranked = engine.recommend(answers, k=3)

    assert len(ranked) == 3
    rows = [row for row, _ in ranked]
    scores = [score for _, score in ranked]

    assert len(set(rows)) == 3
    assert not set(rows).intersection(answers)
    assert scores == sorted(scores, reverse=True)
    assert all(0 <= score <= 1 for score in scores)


def test_ranking_matches_logits(engine):
    answers = {0: "like", 1: "dislike"}
    logits = engine.logits(answers)

    for row, score in engine.recommend(answers):
        assert score == pytest.approx(expit(logits[row]))


def test_zero_k(engine):
    assert engine.recommend({}, k=0) == []


def test_determinism(engine):
    answers = {0: "like", 1: "skip"}

    assert engine.next_question(answers) == engine.next_question(answers)
    assert engine.recommend(answers) == engine.recommend(answers)


def test_user_isolation(engine):
    initial = engine.recommend({})
    engine.recommend({0: "like", 1: "dislike"})

    assert engine.recommend({}) == initial


@pytest.mark.parametrize(
    "answers",
    [
        {-1: "like"},
        {6: "like"},
        {0: "unknown"},
        {"0": "like"},
    ],
)
def test_invalid_feedback(engine, answers):
    with pytest.raises(ValueError):
        engine.next_question(answers)

    with pytest.raises(ValueError):
        engine.recommend(answers)


@pytest.mark.parametrize("budget", [-1, 21, 1.5])
def test_invalid_budget(engine, budget):
    with pytest.raises(ValueError):
        engine.next_question({}, budget=budget)


@pytest.mark.parametrize("k", [-1, 1.5])
def test_invalid_k(engine, k):
    with pytest.raises(ValueError):
        engine.recommend({}, k=k)


def test_exclusion_does_not_consume_budget(engine):
    row = engine.next_question(
        {},
        budget=1,
        excluded={0, 1},
    )
    assert row is not None
    assert row not in {0, 1}


def test_all_candidates_excluded(engine):
    excluded = set(range(engine.X.shape[0]))

    assert engine.next_question({}, excluded=excluded) is None
    assert engine.recommend({}, excluded=excluded) == []


def test_recommendation_historical_exclusions(engine):
    ranked = engine.recommend(
        {2: "like"},
        k=10,
        excluded={0, 1},
    )

    assert len(ranked) == engine.X.shape[0] - 3
    assert all(row not in {0, 1, 2} for row, _ in ranked)


def test_overlapping_exclusions(engine):
    ranked = engine.recommend(
        {0: "like"},
        k=10,
        excluded={0, 1},
    )

    assert len(ranked) == engine.X.shape[0] - 2
