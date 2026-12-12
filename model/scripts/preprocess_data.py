"""Build reproducible, validated event-level Scholar Inbox data."""

import argparse
import logging
import sys
from pathlib import Path

MODEL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODEL_ROOT / "src"))

from research_model.preprocessing.pipeline import load_config, run_preprocessing  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/data/preprocessing.yaml")
    parser.add_argument("--explicit", help="Override explicit input CSV")
    parser.add_argument("--implicit", help="Override implicit input CSV")
    parser.add_argument("--output", help="Override directory within the processed-data root")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    try:
        config = load_config(args.config)
        level = getattr(logging, str(config["logging"]).upper(), None)
        if not isinstance(level, int):
            raise ValueError("Invalid logging level")
        logging.getLogger().setLevel(level)
        run_preprocessing(config, args.explicit, args.implicit, args.output)
        return 0
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, AssertionError) as exc:
        logging.error(
            "Preprocessing failed (%s); review the configuration and validation.",
            type(exc).__name__,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
