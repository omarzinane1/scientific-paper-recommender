"""One-pass JSONL parsing with streaming SHA-256 and bounded record batches."""

import hashlib
import json
from pathlib import Path


def read_batches(path, batch_size, counters, digest):
    """Yield parsed JSON objects, with malformed lines counted and never logged."""
    if not isinstance(batch_size, int) or batch_size < 1:
        raise ValueError("Batch size must be a positive integer")
    batch = []
    with Path(path).open("rb") as stream:
        for line in stream:
            digest.update(line)
            counters["total_lines"] += 1
            try:
                record = json.loads(line)
            except (ValueError, UnicodeDecodeError):
                counters["malformed_json"] += 1
                continue
            if not isinstance(record, dict):
                counters["invalid_records"] += 1
                continue
            batch.append(record)
            if len(batch) >= batch_size:
                yield batch
                batch = []
        if batch:
            yield batch


def new_digest():
    return hashlib.sha256()
