"""Read-only CSV loading and provenance for Scholar Inbox interaction data."""

import hashlib
from pathlib import Path

import pandas as pd

MODEL_ROOT = Path(__file__).resolve().parents[3]


def resolve_path(path, base=MODEL_ROOT):
    """Resolve configured paths relative to model/, independent of current directory."""
    value = Path(path).expanduser()
    return (value if value.is_absolute() else base / value).resolve()


def file_metadata(path):
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Dataset file not found: {path}")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return {"name": path.name, "size_bytes": path.stat().st_size, "sha256": digest.hexdigest()}


def load_interactions(path, explicit=False):
    """Preserve CSV tokens as strings; never filter or alter source rows."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Dataset file not found: {path}")
    frame = pd.read_csv(path, dtype="string", keep_default_na=False)
    required = {"arxiv_id", "user_id", "time"} | ({"rating"} if explicit else set())
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns in {path.name}: {sorted(missing)}")
    return frame
