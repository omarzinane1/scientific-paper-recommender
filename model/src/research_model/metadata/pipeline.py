"""Stream a snapshot to Parquet with disk-backed duplicate detection."""

import hashlib
import json
import logging
import os
import platform
import sqlite3
import tempfile
import time
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import yaml

from research_model.metadata.arxiv_reader import new_digest, read_batches
from research_model.metadata.normalization import extract_record

LOG = logging.getLogger(__name__)
SCHEMA = pa.schema(
    [
        (name, pa.list_(pa.string()) if name == "categories_list" else pa.string())
        for name in (
            "id",
            "arxiv_id",
            "title",
            "abstract",
            "authors",
            "categories",
            "doi",
            "update_date",
            "title_clean",
            "abstract_clean",
            "categories_list",
        )
    ]
)
FIELDS = ("title", "abstract", "authors", "categories", "doi", "update_date")


def load_config(path):
    with Path(path).open(encoding="utf-8") as stream:
        config = yaml.safe_load(stream)
    expected = {"id", *FIELDS}
    if set(config["selected_fields"]) != expected or config["required_fields"] != ["id"]:
        raise ValueError("Selected or required fields do not match the supported schema")
    if config["duplicate_policy"] != "skip_identical_error_conflicting":
        raise ValueError("Unsupported duplicate policy")
    if config["arxiv_version_policy"] not in {"preserve", "strip_suffix"}:
        raise ValueError("Unsupported identifier policy")
    if config["text_policy"] != "collapse_whitespace":
        raise ValueError("Unsupported text policy")
    if not isinstance(config["batch_size"], int) or config["batch_size"] < 1:
        raise ValueError("Batch size must be a positive integer")
    if config["parquet_compression"] not in {"zstd", "snappy", "gzip"}:
        raise ValueError("Unsupported compression")
    return config


def _digest_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def process_jsonl(source, output_dir, config):
    """Read once, retain at most one batch in memory, and never overwrite outputs."""
    started = time.monotonic()
    source, output_dir = Path(source).resolve(), Path(output_dir).resolve()
    if not source.is_file():
        raise FileNotFoundError("Input snapshot is unavailable")
    if output_dir == source.parent or source.parent in output_dir.parents:
        raise ValueError("Output must not be inside the snapshot directory")
    output_dir.mkdir(parents=True, exist_ok=True)
    final = {
        name: output_dir / name
        for name in (
            "arxiv_metadata.parquet",
            "arxiv_metadata_summary.json",
            "arxiv_metadata_manifest.json",
        )
    }
    if any(path.exists() for path in final.values()):
        raise FileExistsError("Output files already exist; choose a new run directory")
    snapshot = source.stat()
    counters = {
        "total_lines": 0,
        "malformed_json": 0,
        "invalid_records": 0,
        "valid_records": 0,
        "records_written": 0,
        "duplicate_ids": 0,
        "identical_duplicates": 0,
        "conflicting_duplicates": 0,
        "missing": {field: 0 for field in FIELDS},
        "empty": {field: 0 for field in FIELDS},
    }
    digest = new_digest()
    with tempfile.TemporaryDirectory(prefix="arxiv-stage-", dir=output_dir) as temporary:
        stage = Path(temporary)
        database = sqlite3.connect(stage / "seen.sqlite")
        try:
            database.execute(
                "CREATE TABLE seen (id TEXT PRIMARY KEY, digest TEXT NOT NULL, "
                "duplicated INTEGER NOT NULL DEFAULT 0)"
            )
            database.execute("CREATE TABLE categories (code TEXT PRIMARY KEY)")
            staged_parquet = stage / "metadata.parquet"
            writer = pq.ParquetWriter(
                staged_parquet, SCHEMA, compression=config["parquet_compression"]
            )
            try:
                for batch in read_batches(source, config["batch_size"], counters, digest):
                    normalized = []
                    for raw in batch:
                        try:
                            record = extract_record(raw, config["arxiv_version_policy"])
                        except ValueError:
                            counters["invalid_records"] += 1
                            continue
                        counters["valid_records"] += 1
                        fingerprint = hashlib.sha256(
                            json.dumps(record, sort_keys=True, ensure_ascii=False).encode("utf-8")
                        ).hexdigest()
                        existing = database.execute(
                            "SELECT digest, duplicated FROM seen WHERE id = ?",
                            (record["arxiv_id"],),
                        ).fetchone()
                        if existing is not None:
                            if not existing[1]:
                                counters["duplicate_ids"] += 1
                                database.execute(
                                    "UPDATE seen SET duplicated = 1 WHERE id = ?",
                                    (record["arxiv_id"],),
                                )
                            counters[
                                "identical_duplicates"
                                if existing[0] == fingerprint
                                else "conflicting_duplicates"
                            ] += 1
                            continue
                        database.execute(
                            "INSERT INTO seen (id, digest) VALUES (?, ?)",
                            (record["arxiv_id"], fingerprint),
                        )
                        for field in FIELDS:
                            value = record[field]
                            if value is None:
                                counters["missing"][field] += 1
                            elif not value.strip():
                                counters["empty"][field] += 1
                        database.executemany(
                            "INSERT OR IGNORE INTO categories (code) VALUES (?)",
                            ((category,) for category in record["categories_list"]),
                        )
                        normalized.append(record)
                    if normalized:
                        writer.write_table(pa.Table.from_pylist(normalized, schema=SCHEMA))
                        counters["records_written"] += len(normalized)
                    database.commit()
                    LOG.info(
                        "Read %s lines; wrote %s unique records",
                        counters["total_lines"],
                        counters["records_written"],
                    )
            finally:
                writer.close()
            categories = database.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
        finally:
            database.close()
        after = source.stat()
        if (snapshot.st_size, snapshot.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise RuntimeError("Snapshot changed during streaming; output was not published")
        if counters["conflicting_duplicates"]:
            raise ValueError(
                "Conflicting normalized IDs; output not published. "
                f"Aggregate counts: {json.dumps(counters)}"
            )
        counters["distinct_category_codes"] = categories
        counters["papers_with_categories"] = (
            counters["records_written"]
            - counters["missing"]["categories"]
            - counters["empty"]["categories"]
        )
        manifest = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "source_path": str(source),
            "source_size_bytes": snapshot.st_size,
            "source_sha256": digest.hexdigest(),
            "output_size_bytes": staged_parquet.stat().st_size,
            "output_sha256": _digest_file(staged_parquet),
            "output_schema": str(SCHEMA),
            "configuration": config,
            "python_version": platform.python_version(),
            "dependencies": {name: metadata.version(name) for name in ("pyarrow", "pyyaml")},
            "duration_seconds": time.monotonic() - started,
            "summary": counters,
            "counting_scope": (
                "quality counts are per unique accepted record; excluded malformed, invalid "
                "and duplicate lines are reported separately"
            ),
        }
        staged_summary, staged_manifest = stage / "summary.json", stage / "manifest.json"
        staged_summary.write_text(json.dumps(counters, indent=2), encoding="utf-8")
        staged_manifest.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        # Hard links provide atomic no-overwrite publication on the same filesystem.
        for staged, name in (
            (staged_parquet, "arxiv_metadata.parquet"),
            (staged_summary, "arxiv_metadata_summary.json"),
            (staged_manifest, "arxiv_metadata_manifest.json"),
        ):
            os.link(staged, final[name])
    return {
        "summary": counters,
        "manifest": manifest,
        "parquet": str(final["arxiv_metadata.parquet"]),
    }
