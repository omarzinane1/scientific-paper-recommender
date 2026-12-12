"""Validate Scholar Inbox datasets and write aggregate-only reports."""

import argparse
import logging
import sys
from pathlib import Path

MODEL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODEL_ROOT / "src"))

from research_model.validation.pipeline import load_config, run_validation  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/data/validation.yaml")
    parser.add_argument("--explicit", help="Override explicit CSV path")
    parser.add_argument("--implicit", help="Override implicit CSV path")
    parser.add_argument("--output", help="Override report output root")
    parser.add_argument("--fail-fast", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    try:
        config = load_config(args.config)
        level = getattr(logging, str(config["logging"]).upper(), None)
        if not isinstance(level, int):
            raise ValueError("Invalid logging level")
        logging.getLogger().setLevel(level)
        result = run_validation(config, args.explicit, args.implicit, args.output, args.fail_fast)
        return 1 if result["status"] == "FAILED" else 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        logging.error("Validation could not start: %s", type(exc).__name__)
        return 1


if __name__ == "__main__":
    sys.exit(main())
