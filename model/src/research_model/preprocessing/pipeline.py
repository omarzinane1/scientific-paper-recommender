"""Validate and derive deterministic event-level Parquet tables."""

import json
import logging
import platform
import time
import uuid
from datetime import datetime, timezone
from importlib import metadata

import pandas as pd
import yaml

from research_model.data.loading import MODEL_ROOT, file_metadata, resolve_path
from research_model.preprocessing.duplicates import apply_duplicate_policy
from research_model.preprocessing.identifiers import preprocess_identifiers
from research_model.preprocessing.ratings import preprocess_ratings
from research_model.preprocessing.reporting import (
    safe_output_path,
    write_reports,
)
from research_model.preprocessing.timestamps import preprocess_timestamps
from research_model.validation.checks import validate_frame
from research_model.validation.pipeline import _load_raw
from research_model.validation.pipeline import load_config as load_validation_config

LOG = logging.getLogger(__name__)
OUTPUT_BASE = (MODEL_ROOT.parent / "data/processed/scholar_inbox").resolve()
REPORT_BASE = (MODEL_ROOT / "artifacts/reports/preprocessing").resolve()


def load_config(path):
    config = yaml.safe_load(resolve_path(path).read_text(encoding="utf-8"))
    if config["output_format"] != "parquet":
        raise ValueError("Only Parquet output is supported")
    if config["ratings"]["binary_mapping"] is not None:
        raise ValueError("Binary rating mapping requires verified semantics")
    if config["timestamps"]["timezone"] != "UTC":
        raise ValueError("Only the explicit UTC timestamp interpretation is supported")
    if not isinstance(config["identifiers"]["trim"], bool):
        raise ValueError("Identifier trimming must be boolean")
    if int(config["minimum_group_size"]) < 1:
        raise ValueError("Minimum group size must be positive")
    return config


def transform_frame(frame, explicit, config, validation_config):
    """Return new events and aggregate statistics; inputs are never mutated."""
    validation = validate_frame(frame, explicit, validation_config)
    if validation["validation_status"] == "FAILED":
        raise ValueError("Blocking DS-07 validation errors")
    retained, duplicates = apply_duplicate_policy(
        frame, explicit, config["duplicates"]["exact"], config["duplicates"]["contradictory"]
    )
    result, identifiers = preprocess_identifiers(
        retained, config["identifiers"]["trim"], config["identifiers"]["arxiv_version_policy"]
    )
    ratings = None
    normalized_conflicts = 0
    if explicit:
        result, ratings = preprocess_ratings(
            result, config["ratings"]["allowed"], config["ratings"]["binary_mapping"]
        )
        normalized_conflicts = int(
            (
                result.groupby(["user_id_normalized", "arxiv_id_normalized"]).rating.nunique() > 1
            ).sum()
        )
        if config["duplicates"]["contradictory"] == "error" and normalized_conflicts:
            raise ValueError("Conflicting ratings after identifier normalization require review")
    result, times = preprocess_timestamps(
        result, config["timestamps"]["format"], config["timestamps"]["timezone"]
    )
    if times["invalid_nonempty"]:
        raise ValueError("Invalid nonempty timestamps remain after validation")
    required = {
        "user_id",
        "user_id_raw",
        "user_id_normalized",
        "arxiv_id",
        "arxiv_id_normalized",
        "time",
        "timestamp_utc",
    }
    if explicit:
        required.add("rating")
    elif "rating" in result.columns:
        raise ValueError("Implicit data must not contain an explicit rating column")
    if (
        not required.issubset(result.columns)
        or str(result.timestamp_utc.dtype) != "datetime64[ns, UTC]"
    ):
        raise ValueError("Processed schema does not meet the event-level contract")
    for column in (
        "user_id",
        "user_id_raw",
        "user_id_normalized",
        "arxiv_id",
        "arxiv_id_normalized",
        "time",
    ):
        if str(result[column].dtype) != "string":
            raise ValueError("Processed text fields must use pandas string dtype")
    stats = {
        "raw_rows": len(frame),
        "processed_rows": len(result),
        "validation_status": validation["validation_status"],
        "identifiers": identifiers,
        "invalid_identifier_values": sum(
            counts["null"] + counts["empty_or_whitespace"] + counts["non_string"]
            for counts in validation["identifiers"].values()
        ),
        "timestamps": times,
        "duplicates": duplicates,
        "normalized_pair_conflicts": normalized_conflicts,
        "ratings": ratings if ratings is not None else {},
    }
    return result.reset_index(drop=True), stats


def run_preprocessing(config, explicit_path=None, implicit_path=None, output=None):
    start = time.monotonic()
    now = datetime.now(timezone.utc)
    run_id = now.strftime("%Y%m%dT%H%M%S%fZ_") + uuid.uuid4().hex[:10]
    paths = {
        "explicit": resolve_path(explicit_path or config["paths"]["explicit"]),
        "implicit": resolve_path(implicit_path or config["paths"]["implicit"]),
    }
    output_root = safe_output_path(resolve_path(output or config["paths"]["output"]), OUTPUT_BASE)
    report_root = safe_output_path(resolve_path(config["paths"]["reports"]), REPORT_BASE)
    for source in paths.values():
        for destination in (output_root, report_root):
            if (
                destination == source.parent
                or source.parent in destination.parents
                or destination in source.parents
            ):
                raise ValueError("Output directories must not overlap source directories")
    validation_config = load_validation_config(config["paths"]["validation_config"])
    if set(config["ratings"]["allowed"]) != set(validation_config["ratings"]["allowed"]):
        raise ValueError("Preprocessing and validation rating domains differ")
    source_info = {name: file_metadata(path) for name, path in paths.items()}
    processed, statistics = {}, {}
    for name, path in paths.items():
        LOG.info("Validating and processing %s events", name)
        raw = _load_raw(path)
        processed[name], statistics[name] = transform_frame(
            raw, name == "explicit", config, validation_config
        )
    if source_info != {name: file_metadata(path) for name, path in paths.items()}:
        raise RuntimeError("Source file changed during processing; no outputs written")
    data_dir, report_dir = output_root / run_id, report_root / run_id
    data_dir.mkdir(parents=True, exist_ok=False)
    report_dir.mkdir(parents=True, exist_ok=False)
    outputs = {}
    for name, table in processed.items():
        path = data_dir / f"{name}_interactions.parquet"
        table.to_parquet(path, engine="pyarrow", index=False)
        restored = pd.read_parquet(path, engine="pyarrow")
        pd.testing.assert_frame_equal(table, restored)
        outputs[name] = {
            **file_metadata(path),
            "schema": {col: str(dtype) for col, dtype in table.dtypes.items()},
        }
    public = write_reports(report_dir, statistics, int(config["minimum_group_size"]))
    (data_dir / "preprocessing_summary.json").write_text(
        json.dumps(public, indent=2), encoding="utf-8"
    )
    manifest = {
        "run_id": run_id,
        "timestamp_utc": now.isoformat(),
        "raw_inputs": source_info,
        "outputs": outputs,
        "configuration": config,
        "validation_configuration": validation_config,
        "python": platform.python_version(),
        "dependencies": {
            name: metadata.version(name) for name in ("pandas", "pyarrow", "pandera", "pyyaml")
        },
        "ordering": (
            "source order retained; first occurrence retained if exact duplicates removed"
        ),
        "duration_seconds": time.monotonic() - start,
    }
    (data_dir / "run_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    LOG.info("Preprocessing complete; run ID %s", run_id)
    return {
        "run_id": run_id,
        "data_dir": str(data_dir),
        "report_dir": str(report_dir),
        "statistics": public,
        "outputs": outputs,
    }
