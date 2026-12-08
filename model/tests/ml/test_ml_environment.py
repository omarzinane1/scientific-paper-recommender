"""Small library smoke tests, not recommendation or research evaluation."""

import numpy as np
import pytest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

pytestmark = [pytest.mark.ml, pytest.mark.smoke]


def test_logistic_regression_environment(features, seed):
    model = LogisticRegression(random_state=seed).fit(features, [0, 1, 0, 1])
    predictions = model.predict(features)
    probabilities = model.predict_proba(features)
    assert predictions.shape == (4,)
    assert probabilities.shape == (4, 2)
    assert np.isfinite(probabilities).all()
    np.testing.assert_allclose(probabilities.sum(axis=1), 1)


def test_tfidf_environment(papers):
    matrix = TfidfVectorizer().fit_transform(papers["abstract"])
    assert matrix.shape[0] == 3
    assert matrix.shape[1] > 0
    assert np.isfinite(matrix.data).all()
