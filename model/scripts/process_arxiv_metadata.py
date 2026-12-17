"""Process a locally available arXiv JSONL snapshot into an isolated run."""

import argparse
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

MODEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODEL / "src"))
from research_model.metadata.pipeline import load_config, process_jsonl  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--config", type=Path, default=MODEL / "configs/data/arxiv_metadata.yaml")
    parser.add_argument("--batch-size", type=int)
    args = parser.parse_args()
    config = load_config(args.config)
    if args.batch_size is not None:
        if args.batch_size < 1:
            parser.error("batch size must be positive")
        config["batch_size"] = args.batch_size
    logging.basicConfig(level=getattr(logging, config["logging"].upper()))
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ_") + uuid4().hex[:12]
    output_root = (MODEL / config["local"]["output"]).resolve()
    if not output_root.is_relative_to((MODEL.parent / "data/processed/arxiv").resolve()):
        parser.error("local output must be under data/processed/arxiv")
    output = output_root / run_id
    result = process_jsonl(args.source, output, config)
    print(result["parquet"])


if __name__ == "__main__":
    main()
