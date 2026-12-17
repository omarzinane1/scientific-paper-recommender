"""Join local processed Scholar Inbox paper IDs to a local arXiv artifact."""

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

MODEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODEL / "src"))
from research_model.metadata.filtering import paper_ids_from_parquet  # noqa: E402
from research_model.metadata.joining import coverage, match_metadata_stream  # noqa: E402
from research_model.metadata.pipeline import load_config  # noqa: E402
from research_model.metadata.reporting import write_reports  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interactions", type=Path, nargs="+", required=True)
    parser.add_argument("--metadata", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=MODEL / "configs/data/arxiv_metadata.yaml")
    args = parser.parse_args()
    config = load_config(args.config)
    policy, size = config["arxiv_version_policy"], config["batch_size"]
    output_root = (MODEL / config["local"]["output"]).resolve()
    report_root = (MODEL / config["local"]["reports"]).resolve()
    if not output_root.is_relative_to((MODEL.parent / "data/processed/arxiv").resolve()):
        parser.error("local output must be under data/processed/arxiv")
    if not report_root.is_relative_to((MODEL / "artifacts/reports/metadata").resolve()):
        parser.error("reports must be under model/artifacts/reports/metadata")
    ids = paper_ids_from_parquet(args.interactions, policy, size)
    joined = match_metadata_stream(ids, args.metadata, policy, size)
    stats = coverage(joined)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ_") + uuid4().hex[:12]
    write_reports(
        joined,
        stats,
        output_root / "joins" / run_id,
        report_root / run_id,
        {"version_policy": policy, "metadata_path": str(args.metadata), "run_id": run_id},
    )
    print(f"Local join complete: {stats}")


if __name__ == "__main__":
    main()
