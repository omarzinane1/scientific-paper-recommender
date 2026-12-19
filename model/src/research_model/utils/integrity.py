"""Integrity checks for local model artifacts."""

import hashlib
from pathlib import Path


def sha256_file(path: Path) -> str:
    """Compute a digest without loading the entire file into memory."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_file(path: Path, record: dict) -> None:
    """Reject missing or altered artifacts."""
    if not path.is_file() or path.stat().st_size != record["bytes"]:
        raise ValueError(f"Missing artifact or invalid size: {path.name}")
    if sha256_file(path) != record["sha256"]:
        raise ValueError(f"Invalid SHA-256: {path.name}")
