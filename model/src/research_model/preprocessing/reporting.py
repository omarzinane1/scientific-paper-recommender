"""Write aggregate reports with conservative small-group suppression."""

import json
from pathlib import Path

import pandas as pd


def public_statistics(stats, minimum):
    counts = [stats["raw_rows"], stats["processed_rows"]]
    counts += list(stats["identifiers"].values())
    counts += [stats["timestamps"][key] for key in ("parsed", "missing", "invalid_nonempty")]
    counts += [
        stats["duplicates"][key]
        for key in ("exact", "repeated_pairs", "different_times", "exact_removed")
    ]
    counts += [stats["duplicates"].get("contradictory_ratings", 0)]
    counts += [stats.get("normalized_pair_conflicts", 0)]
    counts += list(stats.get("ratings", {}).get("raw_code_counts", {}).values())
    total = stats["raw_rows"]
    if any(0 < value < minimum or 0 < total - value < minimum for value in counts):
        return {"status": "SUPPRESSED_FOR_SMALL_GROUPS"}
    return stats


def write_reports(report_dir, statistics, minimum):
    public = {name: public_statistics(value, minimum) for name, value in statistics.items()}
    (report_dir / "preprocessing_summary.json").write_text(
        json.dumps(public, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    lines = [
        "# Scholar Inbox preprocessing",
        "",
        "Event-level outputs preserve raw fields. "
        "The sign-to-sentiment mapping is unverified: no binary label is generated. "
        "Timestamp interpretation assumes UTC for naive values, without changing `time`. "
        "Repeated events and contradictory labels are retained by default.",
        "",
    ]
    transformation_rows, quality_rows = [], []
    for name, data in public.items():
        lines += [f"## {name.title()}", ""]
        if data.get("status") == "SUPPRESSED_FOR_SMALL_GROUPS":
            lines += ["Detailed counts withheld for small-group privacy.", ""]
            transformation_rows.append({"dataset": name, "status": "SUPPRESSED"})
            quality_rows.append({"dataset": name, "status": "SUPPRESSED"})
            continue
        lines += [
            f"Raw rows: {data['raw_rows']}; processed rows: {data['processed_rows']}; "
            f"exact rows removed: {data['duplicates']['exact_removed']}.",
            "",
            f"Invalid identifier values: {data['invalid_identifier_values']}.",
            "",
            f"Identifier transformations: `{data['identifiers']}`",
            "",
            f"Timestamps: `{data['timestamps']}`",
            "",
            f"Duplicate findings and policy: `{data['duplicates']}`",
            "",
            f"Normalized-pair conflicts: {data['normalized_pair_conflicts']}.",
            "",
        ]
        transformation_rows.append(
            {
                "dataset": name,
                "raw_rows": data["raw_rows"],
                "processed_rows": data["processed_rows"],
                "exact_removed": data["duplicates"]["exact_removed"],
                **data["identifiers"],
                **data["timestamps"],
            }
        )
        quality_rows.append(
            {
                "dataset": name,
                **data["duplicates"],
                "normalized_pair_conflicts": data["normalized_pair_conflicts"],
                "invalid_identifier_values": data["invalid_identifier_values"],
                "validation_status": data["validation_status"],
            }
        )
    lines += [
        "## Limitations",
        "",
        "Neither missing interactions nor implicit actions become "
        "explicit negative or positive labels. No evaluation split or metadata join has "
        "been performed. Small-group suppression is not a complete disclosure-control "
        "guarantee; review outputs before sharing.",
        "",
    ]
    (report_dir / "preprocessing_report.md").write_text("\n".join(lines), encoding="utf-8")
    pd.DataFrame(transformation_rows).to_csv(report_dir / "transformation_summary.csv", index=False)
    pd.DataFrame(quality_rows).to_csv(report_dir / "quality_summary.csv", index=False)
    return public


def safe_output_path(output, allowed):
    path, base = Path(output).resolve(), Path(allowed).resolve()
    if path != base and base not in path.parents:
        raise ValueError("Output path must remain inside the authorized output root")
    return path
