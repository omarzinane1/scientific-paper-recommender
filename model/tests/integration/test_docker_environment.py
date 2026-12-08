"""Opt-in checks of the running CPU container and its bind mounts."""

import os
import sys
import tempfile
from pathlib import Path

import pytest

pytestmark = [pytest.mark.integration, pytest.mark.docker]


def test_linux_python_and_non_root():
    assert sys.platform == "linux"
    assert sys.version_info[:2] == (3, 11)
    assert Path(sys.prefix).resolve() == Path("/opt/venv")
    assert os.geteuid() != 0


def test_raw_mount_is_read_only():
    raw = Path("/workspace/data/raw")
    assert raw.is_dir()
    entries = Path("/proc/self/mountinfo").read_text().splitlines()
    mount = [line for line in entries if line.split()[4] == str(raw)]
    assert len(mount) == 1, "raw data must be a separate mount"
    assert "ro" in mount[0].split()[5].split(",")


@pytest.mark.parametrize(
    "directory",
    ["/workspace/data/processed", "/workspace/data/embeddings", "/workspace/model/artifacts"],
)
def test_output_mount_is_writable(directory):
    path = Path(directory)
    assert path.is_dir()
    with tempfile.TemporaryFile(dir=path, mode="w+b") as handle:
        handle.write(b"synthetic smoke test")
        handle.flush()
