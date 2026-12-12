"""Determinism checks for synthetic operations, not the research pipeline."""

import numpy as np
import pytest
from sklearn.model_selection import train_test_split

pytestmark = [pytest.mark.unit, pytest.mark.reproducibility]


def test_seeded_generators_repeat(seed):
    first = np.random.default_rng(seed).normal(size=8)
    second = np.random.default_rng(seed).normal(size=8)
    np.testing.assert_array_equal(first, second)


def test_synthetic_generation_repeats(seed):
    def generate():
        rng = np.random.default_rng(seed)
        return rng.integers(0, 2, size=(5, 3))

    np.testing.assert_array_equal(generate(), generate())


def test_split_repeats(features, seed):
    first = train_test_split(features, test_size=0.5, random_state=seed)
    second = train_test_split(features, test_size=0.5, random_state=seed)
    for left, right in zip(first, second, strict=True):
        np.testing.assert_array_equal(left, right)
