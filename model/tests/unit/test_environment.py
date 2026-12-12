"""Check the Python and scientific dependency environment."""

import importlib
import sys

import pytest

pytestmark = [pytest.mark.unit, pytest.mark.smoke]


def test_supported_python():
    assert sys.version_info[:2] == (3, 11)


@pytest.mark.parametrize(
    "module",
    [
        "pandas",
        "numpy",
        "scipy",
        "matplotlib",
        "seaborn",
        "pyarrow",
        "pandera.pandas",
        "sklearn",
        "yaml",
    ],
)
def test_core_imports(module):
    assert importlib.import_module(module) is not None


def test_basic_scientific_operations():
    import numpy as np
    from scipy.special import expit

    assert np.isclose(expit(0), 0.5)
