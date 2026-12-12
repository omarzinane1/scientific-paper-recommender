"""Run read-only, aggregate Scholar Inbox exploration."""

import argparse
import json
import logging
import platform
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

import pandas as pd
import yaml

MODEL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODEL_ROOT / "src"))

from research_model.data.eda import analyze, overlap, sparsity  # noqa: E402
from research_model.data.loading import file_metadata, load_interactions, resolve_path  # noqa: E402
from research_model.data.visualization import make_figures  # noqa: E402

LOG = logging.getLogger("research_eda")


def render_report(summary):
    """Describe computed aggregate observations without exposing identifiers."""
    exp, imp = summary["explicit"], summary["implicit"]
    lines = [
        "# Scholar Inbox exploratory analysis",
        "",
        "## Context, provenance and methodology",
        "",
        "Research concerns new-user cold start in scientific-paper recommendation. "
        "This report summarizes the supplied Scholar Inbox interactions without imputing, "
        "deduplicating or constructing a dense matrix. "
        "Source: https://github.com/avg-dev/scholar_inbox_datasets; "
        "publication: https://aclanthology.org/2025.acl-demo.30/.",
        "",
        "The source describes thumbs-up and thumbs-down feedback but does not explicitly "
        "document the numeric mapping: +1 positive and -1 negative are assumptions. "
        "Naive timestamps are interpreted as UTC for analysis; the source timezone is unverified. "
        "Empty CSV fields are retained as empty strings; blanks and in-memory nulls are reported "
        "separately and need further validation.",
    ]
    for name, data in (("Explicit", exp), ("Implicit", imp)):
        overview, quality, pop = data["overview"], data["duplicates"], data["popularity"]
        lines += [
            "",
            f"## {name} data: observations",
            "",
            f"Rows: {overview['rows']:,}; valid observed users: {overview['users']:,}; "
            f"observed papers: {overview['papers']:,}; unique pairs: "
            f"{overview['observed_pairs']:,}. Density: {overview['density']}; "
            f"sparsity: {overview['sparsity']} within the observed user × paper universe.",
            f"Blank time values: {data['missing']['time']['empty']:,}; "
            f"invalid nonblank times: {data['temporal']['invalid_nonempty']:,}; "
            f"exact duplicate rows: {quality['exact_duplicate_rows']:,}; "
            f"repeated pairs: {quality['repeated_pairs']:,}.",
            f"Interactions per user: median {data['activity']['events']['median']}, "
            f"mean {data['activity']['events']['mean']:.2f}; interactions per paper: "
            f"median {pop['events']['median']}. Top 1%, 5%, and 10% of papers account for "
            f"{pop['concentration']['1']:.2%}, {pop['concentration']['5']:.2%}, and "
            f"{pop['concentration']['10']:.2%} of events, respectively. "
            "Ties have equal counts; the top group size is rounded up.",
            f"Valid timestamps span {data['temporal']['earliest']} "
            f"to {data['temporal']['latest']}; "
            "see temporal_summary.csv for monthly aggregates.",
        ]
    r = exp["ratings"]
    lines += [
        "",
        "## Feedback and low-activity users",
        "",
        f"Under the sign assumption, {r['positive_assumed']:,} ratings are positive and "
        f"{r['negative_assumed']:,} negative; {r['unknown']:,} are unrecognized. "
        f"Among all explicit events, the positive share is "
        f"{r['positive_assumed'] / exp['overview']['rows']:.2%} and the negative share is "
        f"{r['negative_assumed'] / exp['overview']['rows']:.2%}. "
        f"Users with only positive, only negative, and both classes: "
        f"{r['only_positive_users']:,}, {r['only_negative_users']:,}, "
        f"{r['both_class_users']:,} of {r['class_user_denominator']:,}.",
        "Historical low-activity users are only a cold-start proxy; neither unobserved users "
        "nor actual registration or onboarding events are present.",
        "",
        "| Maximum distinct rated papers | Users | Share of explicit users |",
        "| ---: | ---: | ---: |",
    ]
    for row in exp["cold_start"]:
        if row["measure"] == "unique_papers":
            lines.append(f"| {row['threshold']} | {row['users']:,} | {row['proportion']:.2%} |")
    lines += [
        "",
        "## Onboarding feasibility",
        "",
        "Counts require at least K + H distinct explicitly rated papers. The both-classes "
        "count refers to the whole eligible history, not a simulated split. These are optimistic "
        "historical-label bounds, not observed response rates or actual question selections.",
        "",
        "| Budget K | Held-out minimum H | Eligible users | Share | Both classes |",
        "| ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in exp["onboarding"]:
        lines.append(
            f"| {row['budget']} | {row['hold']} | {row['eligible_users']:,} | "
            f"{row['proportion']:.2%} | {row['both_classes_users']:,} |"
        )
    lines += ["", "## Explicit and implicit overlap", ""]
    for kind, group in summary["overlap"].items():
        lines.append(
            f"- {kind.title()}: {group['shared']:,} shared; "
            f"Jaccard {group['jaccard']:.4f}; {group['shared_over_explicit']:.2%} "
            f"of explicit and {group['shared_over_implicit']:.2%} of implicit."
        )
    combined = summary["combined_sparsity"]
    lines += [
        "",
        f"The union has {combined['users']:,} observed users, {combined['papers']:,} observed "
        f"papers and {combined['observed_pairs']:,} unique pairs; density is "
        f"{combined['density']:.8f} and sparsity is {combined['sparsity']:.8f}.",
        "",
        "## Limitations, hypotheses and DS-07",
        "",
        "Unobserved pairs are not negative ratings, and implicit events are distinct from "
        "explicit likes. Selection, exposure and popularity bias, missing-not-at-random "
        "feedback, historical-label availability and missing onboarding exposure/skip logs "
        "constrain conclusions. Future experiments may investigate uncertainty, semantic diversity "
        "and answerability, but these observations do not establish hybrid strategy effectiveness. "
        "DS-07 should verify schemas, rating semantics, timezones, privacy and leakage controls "
        "before experimental splits. No causal claim follows from this exploratory analysis.",
    ]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/data/eda.yaml")
    parser.add_argument("--explicit", help="Override explicit CSV path")
    parser.add_argument("--implicit", help="Override implicit CSV path")
    parser.add_argument("--output", help="Override output directory")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    start = time.monotonic()
    try:
        cfg = yaml.safe_load(resolve_path(args.config).read_text(encoding="utf-8"))
        LOG.setLevel(getattr(logging, str(cfg["logging"]).upper()))
        explicit_path = resolve_path(args.explicit or cfg["paths"]["explicit"])
        implicit_path = resolve_path(args.implicit or cfg["paths"]["implicit"])
        out = resolve_path(args.output or cfg["paths"]["output"])
        allowed = (MODEL_ROOT / "artifacts" / "reports" / "eda").resolve()
        if out != allowed and allowed not in out.parents:
            raise ValueError("Real-data outputs must remain under model/artifacts/reports/eda")
        before = {
            "explicit": file_metadata(explicit_path),
            "implicit": file_metadata(implicit_path),
        }
        LOG.info("Loading input datasets")
        explicit = load_interactions(explicit_path, explicit=True)
        implicit = load_interactions(implicit_path)
        options = {
            "thresholds": cfg["user_activity_thresholds"],
            "budgets": cfg["onboarding_budgets"],
            "holds": cfg["evaluation_holds"],
            "positive": str(cfg["rating_encoding"]["positive"]),
            "negative": str(cfg["rating_encoding"]["negative"]),
            "timestamp_format": cfg["timestamps"]["format"],
            "timezone": cfg["timestamps"]["timezone"],
            "item_thresholds": cfg["item_popularity_thresholds"],
        }
        summary = {
            "explicit": analyze(explicit, explicit=True, **options),
            "implicit": analyze(implicit, **options),
            "overlap": overlap(explicit, implicit),
            "combined_sparsity": sparsity(
                pd.concat(
                    [explicit[["user_id", "arxiv_id"]], implicit[["user_id", "arxiv_id"]]],
                    ignore_index=True,
                )
            ),
        }
        if (
            not summary["explicit"]["overview"]["observed_pairs"]
            or not summary["implicit"]["overview"]["observed_pairs"]
        ):
            raise ValueError("Both datasets must contain at least one valid user-paper pair")
        if any(
            result["temporal"]["missing"] or result["temporal"]["invalid_nonempty"]
            for result in (summary["explicit"], summary["implicit"])
        ):
            LOG.warning("Some timestamps are missing or invalid; see aggregate quality results")
        if before != {
            "explicit": file_metadata(explicit_path),
            "implicit": file_metadata(implicit_path),
        }:
            raise RuntimeError("Source file changed during analysis; no output written")
        minimum = int(cfg["minimum_group_size"])
        # Suppression is applied to all exported statistics, including totals and proportions
        # that could otherwise reveal a small category by subtraction.
        sensitive = []
        for group in ("explicit", "implicit"):
            result = summary[group]
            sensitive.extend(v for v in result["duplicates"].values() if 0 < v < minimum)
            sensitive.extend(
                item[k]
                for item in result["missing"].values()
                for k in ("missing", "empty")
                if 0 < item[k] < minimum
            )
            sensitive.extend(
                v
                for row in result["temporal"]["monthly"]
                for v in (row["events"], row["users"], row["papers"])
                if 0 < v < minimum
            )
            sensitive.extend(
                v for v in result["ratings"].values() if isinstance(v, int) and 0 < v < minimum
            )
            sensitive.extend(
                row["users"] for row in result["cold_start"] if 0 < row["users"] < minimum
            )
            sensitive.extend(
                row["denominator"] - row["users"]
                for row in result["cold_start"]
                if 0 < row["denominator"] - row["users"] < minimum
            )
            sensitive.extend(
                value
                for row in result["popularity"]["thresholds"]
                for value in (row["papers_at_most"], row["denominator"] - row["papers_at_most"])
                if 0 < value < minimum
            )
            sensitive.extend(
                v
                for row in result["onboarding"]
                for v in (row["eligible_users"], row["both_classes_users"])
                if 0 < v < minimum
            )
            sensitive.extend(
                value
                for row in result["onboarding"]
                for value in (
                    row["denominator"] - row["eligible_users"],
                    row["eligible_users"] - row["both_classes_users"],
                )
                if 0 < value < minimum
            )
        sensitive.extend(
            v
            for group in summary["overlap"].values()
            for v in group.values()
            if isinstance(v, int) and 0 < v < minimum
        )
        if sensitive:
            LOG.warning(
                "Small aggregate groups detected: withholding exports pending privacy review"
            )
            raise ValueError(
                "Small-group disclosure protection prevents exporting this run; no output written"
            )
        run = out / (
            datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ_") + uuid.uuid4().hex[:10]
        )
        run.mkdir(parents=True, exist_ok=False)
        figures = make_figures(
            summary, run / "figures", cfg["plot_dpi"], cfg["figure_format"], minimum
        )
        (run / "eda_summary.json").write_text(
            json.dumps(summary, indent=2, allow_nan=False), encoding="utf-8"
        )
        for name, rows in {
            "dataset_overview": [
                {"dataset": k, **summary[k]["overview"]} for k in ("explicit", "implicit")
            ],
            "missing_values": [
                {"dataset": k, "column": col, **v}
                for k in ("explicit", "implicit")
                for col, v in summary[k]["missing"].items()
            ],
            "duplicate_summary": [
                {"dataset": k, **summary[k]["duplicates"]} for k in ("explicit", "implicit")
            ],
            "rating_summary": [summary["explicit"]["ratings"]],
            "user_activity_summary": [
                {"dataset": k, "measure": m, **v}
                for k in ("explicit", "implicit")
                for m, v in summary[k]["activity"].items()
            ],
            "item_popularity_summary": [
                {"dataset": k, "measure": m, **summary[k]["popularity"][m]}
                for k in ("explicit", "implicit")
                for m in ("events", "unique_users")
            ],
            "sparsity_summary": [
                {
                    "dataset": k,
                    **(summary["combined_sparsity"] if k == "combined" else summary[k]["overview"]),
                }
                for k in ("explicit", "implicit", "combined")
            ],
            "cold_start_summary": [
                {"dataset": k, **v}
                for k in ("explicit", "implicit")
                for v in summary[k]["cold_start"]
            ],
            "onboarding_feasibility": summary["explicit"]["onboarding"],
            "overlap_summary": [{"kind": k, **v} for k, v in summary["overlap"].items()],
            "temporal_summary": [
                {"dataset": k, **v}
                for k in ("explicit", "implicit")
                for v in summary[k]["temporal"]["monthly"]
            ],
        }.items():
            pd.DataFrame(rows).to_csv(run / f"{name}.csv", index=False)
        try:
            commit = subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=MODEL_ROOT, text=True, stderr=subprocess.DEVNULL
            ).strip()
            dirty = bool(
                subprocess.check_output(
                    ["git", "status", "--porcelain"],
                    cwd=MODEL_ROOT,
                    text=True,
                    stderr=subprocess.DEVNULL,
                ).strip()
            )
        except (OSError, subprocess.CalledProcessError):
            commit, dirty = None, None
        manifest = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "git_commit": commit,
            "dirty_worktree": dirty,
            "source_files": before,
            "sources": cfg["sources"],
            "python": platform.python_version(),
            "dependencies": {
                name: metadata.version(name)
                for name in ("pandas", "numpy", "scipy", "matplotlib", "seaborn", "pyyaml")
            },
            "configuration": cfg,
            "duration_seconds": time.monotonic() - start,
            "figures": figures,
            "warnings": [cfg["rating_encoding"]["assumption"], cfg["timestamps"]["assumption"]],
        }
        (run / "run_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        (run / "eda_report.md").write_text(render_report(summary), encoding="utf-8")
        LOG.info("Analysis complete: %s", run)
        return 0
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        LOG.error("Analysis failed: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
