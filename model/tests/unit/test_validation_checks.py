import copy
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

from research_model.validation.checks import cross_dataset, duplicate_counts, timestamp_counts
from research_model.validation.pipeline import load_config, run_validation
from research_model.validation.reporting import public_result

MODEL_ROOT = Path(__file__).resolve().parents[2]


def test_repeated_pairs_distinguish_conflict_and_different_time():
    frame = pd.DataFrame(
        {
            "user_id": ["a", "a", "a"],
            "arxiv_id": ["p", "p", "p"],
            "rating": ["1", "1", "-1"],
            "time": ["2020-01-01", "2020-01-01", "2020-02-01"],
        },
        dtype="string",
    )
    assert duplicate_counts(frame, True) == {
        "exact": 1,
        "repeated_pairs": 1,
        "different_times": 1,
        "contradictory_ratings": 1,
    }


def test_timestamp_and_cross_overlap():
    times = timestamp_counts(pd.Series([None, "", "bad", "2020-01-01"], dtype="string"))
    assert (times["null"], times["empty_or_whitespace"], times["invalid_nonempty"]) == (1, 1, 1)
    a = pd.DataFrame({"user_id": ["u", "v"], "arxiv_id": ["p", "q"]})
    b = pd.DataFrame({"user_id": ["u", "w"], "arxiv_id": ["p", "q"]})
    assert cross_dataset(a, b) == {
        "total_users": 3,
        "shared_users": 1,
        "total_papers": 2,
        "shared_papers": 2,
        "shared_pairs": 1,
    }


def test_privacy_suppression_does_not_mutate():
    result = {
        "schema_status": "FAILED",
        "validation_status": "FAILED",
        "rows": 20,
        "issues": [{"code": "invalid", "severity": "ERROR", "count": 1}],
    }
    before = copy.deepcopy(result)
    public = public_result(result, 10)
    assert public["privacy_suppressed"]
    assert public["issues"][0]["count"] == "SUPPRESSED"
    assert result == before


@pytest.mark.parametrize("bad,expected", [(False, 0), (True, 1)])
def test_cli_warning_and_error_exit_codes(tmp_path, bad, expected):
    data = tmp_path / "data"
    data.mkdir()
    ratings = data / "ratings.csv"
    interactions = data / "interactions.csv"
    ratings.write_text(
        f"arxiv_id,user_id,rating,time\np,u,{'2' if bad else '1'},\n", encoding="utf-8"
    )
    interactions.write_text("arxiv_id,user_id,time\np,u,\n", encoding="utf-8")
    output = tmp_path / "reports"
    result = subprocess.run(
        [
            sys.executable,
            str(MODEL_ROOT / "scripts/validate_data.py"),
            "--explicit",
            str(ratings),
            "--implicit",
            str(interactions),
            "--output",
            str(output),
        ],
        cwd=MODEL_ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == expected, result.stderr
    summary = list(output.glob("*/validation_summary.json"))
    assert len(summary) == 1
    assert yaml.safe_load(summary[0].read_text(encoding="utf-8"))["status"] == (
        "FAILED" if bad else "WARNING"
    )


def test_duplicate_csv_header_is_blocking_and_fail_fast(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    explicit = data / "explicit.csv"
    implicit = data / "implicit.csv"
    explicit.write_text("arxiv_id,user_id,user_id,rating,time\np,u,u,1,\n", encoding="utf-8")
    implicit.write_text("arxiv_id,user_id,time\np,u,\n", encoding="utf-8")
    before = explicit.read_bytes()
    config = load_config(MODEL_ROOT / "configs/data/validation.yaml")
    result = run_validation(config, explicit, implicit, tmp_path / "reports", fail_fast=True)
    assert result["status"] == "FAILED"
    assert result["datasets"]["explicit"]["issues"][0]["code"] == "duplicate_column_names"
    assert result["datasets"]["implicit"]["validation_status"] == "NOT_EXECUTED"
    assert explicit.read_bytes() == before
