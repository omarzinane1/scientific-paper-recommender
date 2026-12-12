"""Orchestrate raw input checks without cleaning or exporting interaction rows."""

import csv
import logging
import platform
import time
import uuid
from datetime import datetime, timezone
from importlib import metadata as package_metadata

import pandas as pd
import yaml

from research_model.data.loading import file_metadata, resolve_path
from research_model.validation.checks import cross_dataset, validate_frame
from research_model.validation.reporting import write_reports

LOG = logging.getLogger(__name__)


def load_config(path):
    config = yaml.safe_load(resolve_path(path).read_text(encoding="utf-8"))
    if config["columns"]["unexpected"] not in {"ERROR", "WARNING"}:
        raise ValueError("Unexpected-column severity must be ERROR or WARNING")
    if any(v not in {"ERROR", "WARNING", "INFO"} for v in config["duplicates"].values()):
        raise ValueError("Duplicate severity must be ERROR, WARNING or INFO")
    if config["timestamps"]["timezone"] != "UTC" or not config["identifiers"]["require_string"]:
        raise ValueError("Only UTC checking and string identifiers are supported")
    if int(config["minimum_group_size"]) < 1:
        raise ValueError("Minimum group size must be positive")
    return config


def _load_raw(path):
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        header = next(csv.reader(stream), [])
    if len(header) != len(set(header)):
        raise ValueError("duplicate_column_names")
    return pd.read_csv(path, dtype="string", keep_default_na=False, encoding="utf-8-sig")


def run_validation(config, explicit_path=None, implicit_path=None, output=None, fail_fast=False):
    start = time.monotonic()
    timestamp = datetime.now(timezone.utc)
    run_id = timestamp.strftime("%Y%m%dT%H%M%S%fZ_") + uuid.uuid4().hex[:10]
    paths = {
        "explicit": resolve_path(explicit_path or config["paths"]["explicit"]),
        "implicit": resolve_path(implicit_path or config["paths"]["implicit"]),
    }
    output_root = resolve_path(output or config["paths"]["output"])
    if any(output_root == p.parent or p.parent in output_root.parents for p in paths.values()):
        raise ValueError("Validation outputs must not be written inside a raw input directory")
    results, frames, metadata = {}, {}, {}
    stop = False
    for name, path in paths.items():
        began = time.monotonic()
        if stop:
            result = {
                "schema_status": "NOT_EXECUTED",
                "validation_status": "NOT_EXECUTED",
                "issues": [{"code": "skipped_fail_fast", "severity": "INFO", "count": 0}],
            }
        else:
            LOG.info("Validating %s dataset", name)
            try:
                before = file_metadata(path)
                frame = _load_raw(path)
                result = validate_frame(frame, name == "explicit", config)
                after = file_metadata(path)
                if before != after:
                    raise RuntimeError("source_changed_during_validation")
                metadata[name] = before
                if result.get("rows") is not None and not any(
                    item["code"] in {"duplicate_column_names", "missing_required_columns"}
                    for item in result.get("issues", [])
                ):
                    frames[name] = frame
            except (OSError, ValueError, pd.errors.ParserError, UnicodeError, RuntimeError) as exc:
                code = (
                    str(exc)
                    if str(exc) in {"duplicate_column_names", "source_changed_during_validation"}
                    else "unreadable_input"
                )
                LOG.error("%s input failed: %s", name, code)
                result = {
                    "schema_status": "FAILED",
                    "validation_status": "FAILED",
                    "issues": [{"code": code, "severity": "ERROR", "count": 1}],
                }
            if result["validation_status"] == "FAILED" and (fail_fast or config["fail_fast"]):
                stop = True
        result.update(
            dataset=name,
            run_id=run_id,
            timestamp_utc=timestamp.isoformat(),
            source_file=path.name,
            file_metadata=metadata.get(name),
            duration_seconds=time.monotonic() - began,
        )
        for key, severity in (
            ("blocking_errors", "ERROR"),
            ("warnings", "WARNING"),
            ("informational_findings", "INFO"),
        ):
            result.setdefault(
                key, [item for item in result["issues"] if item["severity"] == severity]
            )
        result.setdefault("missing_values", {})
        result.setdefault("invalid_values", {})
        if result["validation_status"] == "WARNING":
            LOG.warning("%s dataset has non-blocking quality warnings", name)
        elif result["validation_status"] == "FAILED":
            LOG.error("%s dataset has blocking validation errors", name)
        results[name] = result
    cross = cross_dataset(frames["explicit"], frames["implicit"]) if len(frames) == 2 else None
    run_dir = output_root / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    manifest = {
        "run_id": run_id,
        "timestamp_utc": timestamp.isoformat(),
        "sources": config["sources"],
        "source_files": metadata,
        "configuration": config,
        "python_version": platform.python_version(),
        "pandera_version": package_metadata.version("pandera"),
        "duration_seconds": time.monotonic() - start,
    }
    status = write_reports(run_dir, results, cross, manifest, int(config["minimum_group_size"]))
    LOG.info("Validation status %s; reports: %s", status, run_dir)
    return {
        "run_id": run_id,
        "status": status,
        "run_dir": str(run_dir),
        "datasets": results,
        "cross_dataset": cross,
    }
