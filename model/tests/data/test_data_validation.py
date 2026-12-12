from pathlib import Path

import pandas as pd
import pytest
import yaml
from pandas.testing import assert_frame_equal

from research_model.validation.checks import validate_frame

CONFIG = Path(__file__).resolve().parents[2] / "configs/data/validation.yaml"


@pytest.fixture
def config():
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8"))


@pytest.fixture
def explicit():
    return pd.DataFrame(
        {
            "arxiv_id": ["hep-th/9901001", "2401.00001v2"],
            "user_id": ["001", "002"],
            "rating": ["1", "-1"],
            "time": ["2022-01-01 12:00:00", "2022-01-02 12:00:00.123456"],
        },
        dtype="string",
    )


def codes(result):
    return {item["code"]: item["severity"] for item in result["issues"]}


def test_valid_explicit_and_implicit_do_not_mutate(explicit, config):
    before = explicit.copy(deep=True)
    assert validate_frame(explicit, True, config)["validation_status"] == "PASSED"
    assert (
        validate_frame(explicit.drop(columns="rating"), False, config)["schema_status"] == "PASSED"
    )
    assert_frame_equal(explicit, before)
    assert validate_frame(explicit, True, config) == validate_frame(explicit, True, config)


@pytest.mark.parametrize(
    "column,value,expected",
    [
        ("user_id", None, "user_id_null"),
        ("arxiv_id", None, "arxiv_id_null"),
        ("user_id", "   ", "user_id_empty_or_whitespace"),
        ("arxiv_id", "", "arxiv_id_empty_or_whitespace"),
        ("rating", "2", "unsupported_ratings"),
        ("rating", "", "missing_ratings"),
        ("time", "not-a-date", "invalid_timestamps"),
    ],
)
def test_invalid_values_are_blocking(explicit, config, column, value, expected):
    explicit.loc[0, column] = value
    result = validate_frame(explicit, True, config)
    assert result["validation_status"] == "FAILED"
    assert codes(result)[expected] == "ERROR"


def test_missing_and_blank_timestamps_are_warnings(explicit, config):
    explicit.loc[0, "time"] = pd.NA
    explicit.loc[1, "time"] = " "
    result = validate_frame(explicit, True, config)
    assert result["schema_status"] == "PASSED"
    assert result["validation_status"] == "WARNING"
    assert result["timestamps"]["null"] == 1
    assert result["timestamps"]["empty_or_whitespace"] == 1
    assert result["timestamps"]["invalid_nonempty"] == 0


def test_missing_extra_and_duplicate_columns(explicit, config):
    assert (
        codes(validate_frame(explicit.drop(columns="rating"), True, config))[
            "missing_required_columns"
        ]
        == "ERROR"
    )
    extra = explicit.assign(extra="x")
    assert codes(validate_frame(extra, True, config))["unexpected_columns"] == "WARNING"
    config["columns"]["unexpected"] = "ERROR"
    assert validate_frame(extra, True, config)["validation_status"] == "FAILED"
    duplicate = pd.concat([explicit, explicit[["user_id"]]], axis=1)
    assert codes(validate_frame(duplicate, True, config))["duplicate_column_names"] == "ERROR"


def test_duplicate_policy_and_conflicting_ratings(explicit, config):
    repeated = pd.concat([explicit, explicit.iloc[[0]], explicit.iloc[[0]]], ignore_index=True)
    repeated.loc[3, "rating"] = "-1"
    repeated.loc[3, "time"] = "2023-01-01"
    result = validate_frame(repeated, True, config)
    assert result["validation_status"] == "WARNING"
    assert result["duplicates"] == {
        "exact": 1,
        "repeated_pairs": 1,
        "different_times": 1,
        "contradictory_ratings": 1,
    }
    assert codes(result)["contradictory_ratings"] == "WARNING"
    config["duplicates"]["contradictory_ratings"] = "ERROR"
    assert validate_frame(repeated, True, config)["validation_status"] == "FAILED"


def test_invalid_structure_and_non_string_identifier(explicit, config):
    assert validate_frame([], True, config)["validation_status"] == "FAILED"
    changed = explicit.astype(object)
    changed.loc[0, "user_id"] = 12
    assert codes(validate_frame(changed, True, config))["user_id_non_string"] == "ERROR"


def test_required_timestamp_is_blocking_even_below_warning_threshold(explicit, config):
    explicit.loc[0, "time"] = ""
    config["timestamps"]["nullable"] = False
    config["warning_thresholds"]["missing_timestamps"] = 50
    assert codes(validate_frame(explicit, True, config))["missing_timestamps"] == "ERROR"
