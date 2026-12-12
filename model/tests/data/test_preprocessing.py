import copy
import json
from pathlib import Path

import pandas as pd
import pytest
import yaml
from pandas.testing import assert_frame_equal

from research_model.preprocessing import pipeline
from research_model.preprocessing.duplicates import apply_duplicate_policy
from research_model.validation.pipeline import load_config as load_validation_config

MODEL = Path(__file__).resolve().parents[2]


@pytest.fixture
def config():
    return yaml.safe_load((MODEL / "configs/data/preprocessing.yaml").read_text(encoding="utf-8"))


@pytest.fixture
def validation():
    return load_validation_config(MODEL / "configs/data/validation.yaml")


def test_duplicate_and_conflict_policies_preserve_events():
    frame = pd.DataFrame(
        {
            "user_id": ["u", "u", "u"],
            "arxiv_id": ["p", "p", "p"],
            "rating": ["1", "1", "-1"],
            "time": ["", "", "2020-01-01"],
        },
        dtype="string",
    )
    kept, info = apply_duplicate_policy(frame, True)
    assert len(kept) == 3 and info["contradictory_ratings"] == 1
    deduped, info = apply_duplicate_policy(frame, True, exact_policy="drop_exact")
    assert len(deduped) == 2 and info["exact_removed"] == 1
    with pytest.raises(ValueError, match="Contradictory"):
        apply_duplicate_policy(frame, True, contradictory_policy="error")
    assert len(frame) == 3


def test_transform_fails_on_blocking_validation(config, validation):
    frame = pd.DataFrame(
        {"user_id": ["u"], "arxiv_id": ["p"], "rating": ["2"], "time": [""]}, dtype="string"
    )
    with pytest.raises(ValueError, match="validation"):
        pipeline.transform_frame(frame, True, config, validation)


def test_conflicts_created_by_version_normalization_are_not_silenced(config, validation):
    frame = pd.DataFrame(
        {
            "user_id": ["u", "u"],
            "arxiv_id": ["2401.00001v1", "2401.00001v2"],
            "rating": ["1", "-1"],
            "time": ["", ""],
        },
        dtype="string",
    )
    config["identifiers"]["arxiv_version_policy"] = "strip_suffix"
    transformed, stats = pipeline.transform_frame(frame, True, config, validation)
    assert len(transformed) == 2
    assert stats["normalized_pair_conflicts"] == 1
    config["duplicates"]["contradictory"] = "error"
    with pytest.raises(ValueError, match="Conflicting"):
        pipeline.transform_frame(frame, True, config, validation)


def test_parquet_pipeline_is_deterministic_and_preserves_sources(tmp_path, monkeypatch, config):
    sources = tmp_path / "raw"
    sources.mkdir()
    explicit, implicit = sources / "explicit.csv", sources / "implicit.csv"
    explicit.write_text(
        "arxiv_id,user_id,rating,time\n 2401.00001v2 , 001 ,1,\n"
        "hep-th/9901001v1,002,-1,2022-01-01\n",
        encoding="utf-8",
    )
    implicit.write_text("arxiv_id,user_id,time\n2401.00001v2,001,\n", encoding="utf-8")
    before = (explicit.read_bytes(), implicit.read_bytes())
    out, reports = tmp_path / "processed", tmp_path / "reports"
    monkeypatch.setattr(pipeline, "OUTPUT_BASE", out.resolve())
    monkeypatch.setattr(pipeline, "REPORT_BASE", reports.resolve())
    config = copy.deepcopy(config)
    config["paths"]["output"] = str(out)
    config["paths"]["reports"] = str(reports)
    config["paths"]["validation_config"] = str(MODEL / "configs/data/validation.yaml")
    first = pipeline.run_preprocessing(config, explicit, implicit)
    second = pipeline.run_preprocessing(config, explicit, implicit)
    assert first["run_id"] != second["run_id"]
    assert (explicit.read_bytes(), implicit.read_bytes()) == before
    assert first["outputs"]["explicit"]["sha256"] == second["outputs"]["explicit"]["sha256"]
    assert first["outputs"]["implicit"]["sha256"] == second["outputs"]["implicit"]["sha256"]
    a = pd.read_parquet(Path(first["data_dir"]) / "explicit_interactions.parquet")
    b = pd.read_parquet(Path(second["data_dir"]) / "explicit_interactions.parquet")
    assert_frame_equal(a, b)
    assert a.user_id.tolist() == [" 001 ", "002"]
    assert a.user_id_normalized.tolist() == ["001", "002"]
    assert a.arxiv_id.tolist() == [" 2401.00001v2 ", "hep-th/9901001v1"]
    assert a.arxiv_id_normalized.tolist() == ["2401.00001v2", "hep-th/9901001v1"]
    assert a.rating.tolist() == ["1", "-1"]
    assert str(a.timestamp_utc.dtype) == "datetime64[ns, UTC]"
    implicit_table = pd.read_parquet(Path(first["data_dir"]) / "implicit_interactions.parquet")
    assert "rating" not in implicit_table
    manifest = json.loads(
        (Path(first["data_dir"]) / "run_manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["raw_inputs"]["explicit"]["sha256"]


def test_output_path_outside_authorized_root_fails(tmp_path, config):
    with pytest.raises(ValueError, match="authorized"):
        pipeline.safe_output_path(tmp_path, pipeline.OUTPUT_BASE)
