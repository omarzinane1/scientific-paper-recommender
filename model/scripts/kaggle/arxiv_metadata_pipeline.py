"""Process only the mounted arXiv snapshot on Kaggle; no network or uploads."""

import argparse
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-root",
        type=Path,
        required=True,
        help="Code-only directory containing research_model",
    )
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument(
        "--input",
        type=Path,
        default=Path(
            "/kaggle/input/datasets/Cornell-University/arxiv/arxiv-metadata-oai-snapshot.json"
        ),
    )
    parser.add_argument("--output", type=Path, default=Path("/kaggle/working/arxiv_metadata"))
    parser.add_argument("--batch-size", type=int)
    args = parser.parse_args()
    source, output = args.input.resolve(), args.output.resolve()
    if (
        not source.is_relative_to(Path("/kaggle/input"))
        or source.name != "arxiv-metadata-oai-snapshot.json"
    ):
        parser.error("input must be the arXiv snapshot under /kaggle/input")
    if not output.is_relative_to(Path("/kaggle/working")):
        parser.error("output must be under /kaggle/working")
    sys.path.insert(0, str(args.source_root.resolve()))
    from research_model.metadata.pipeline import load_config, process_jsonl

    config = load_config(args.config)
    if args.batch_size is not None:
        if args.batch_size < 1:
            parser.error("batch size must be positive")
        config["batch_size"] = args.batch_size
    logging.basicConfig(level=getattr(logging, config["logging"].upper()))
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ_") + uuid4().hex[:12]
    result = process_jsonl(source, output / run_id, config)
    print(result["parquet"])


if __name__ == "__main__":
    main()
