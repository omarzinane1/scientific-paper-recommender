"""Small fictional fixtures shared by environment smoke tests."""

import numpy as np
import pandas as pd
import pytest


def pytest_addoption(parser):
    parser.addoption("--run-docker", action="store_true", help="Run container-specific checks")


def pytest_collection_modifyitems(config, items):
    if not config.getoption("--run-docker"):
        skip = pytest.mark.skip(reason="requires --run-docker inside the CPU container")
        for item in items:
            if "docker" in item.keywords:
                item.add_marker(skip)


@pytest.fixture
def seed():
    return 42


@pytest.fixture
def paper_ids():
    return ["paper-a", "paper-b", "paper-c"]


@pytest.fixture
def user_ids():
    return ["user-a", "user-b"]


@pytest.fixture
def papers(paper_ids):
    return pd.DataFrame(
        {
            "paper_id": paper_ids,
            "title": ["Blue stars", "Green leaves", "Red planets"],
            "abstract": ["Fictional sky", "Fictional forest", "Fictional orbit"],
        }
    )


@pytest.fixture
def interactions(paper_ids, user_ids):
    return pd.DataFrame(
        {
            "user_id": [user_ids[0], user_ids[0], user_ids[1]],
            "paper_id": paper_ids,
            "rating": pd.Series([1, 0, pd.NA], dtype="Int64"),
        }
    )


@pytest.fixture
def features():
    return np.array([[0.0, 1.0], [1.0, 0.0], [0.2, 0.8], [0.8, 0.2]])
