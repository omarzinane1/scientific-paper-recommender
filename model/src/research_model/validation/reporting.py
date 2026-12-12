"""Privacy-aware aggregate output and severity handling."""

import json

import pandas as pd


def has_small_group(result, minimum):
    """Withhold detailed dataset metrics if a selected count or complement is small."""
    rows = result.get("rows", 0)
    values = [item["count"] for item in result.get("issues", [])]
    for counts in result.get("identifiers", {}).values():
        values.extend(counts.values())
    values.extend(v for v in result.get("duplicates", {}).values() if isinstance(v, int))
    times = result.get("timestamps", {})
    values.extend(times.get(k, 0) for k in ("null", "empty_or_whitespace", "invalid_nonempty"))
    ratings = result.get("ratings", {})
    values.extend(ratings.get("counts", {}).values())
    values.extend(ratings.get(k, 0) for k in ("missing", "unsupported"))
    return any(0 < count < minimum or 0 < rows - count < minimum for count in values) or (
        0 < rows < minimum
    )


def public_result(result, minimum):
    """Fail closed for small groups rather than publishing identifying counts."""
    if not has_small_group(result, minimum):
        return result
    return {
        "dataset": result.get("dataset"),
        "run_id": result.get("run_id"),
        "timestamp_utc": result.get("timestamp_utc"),
        "schema_status": result["schema_status"],
        "validation_status": result["validation_status"],
        "privacy_suppressed": True,
        "issues": [
            {"code": item["code"], "severity": item["severity"], "count": "SUPPRESSED"}
            for item in result.get("issues", [])
        ],
    }


def write_reports(run_dir, results, cross, manifest, minimum):
    public = {name: public_result(result, minimum) for name, result in results.items()}
    suppressed = any(item.get("privacy_suppressed") for item in public.values())
    complements = (
        [
            cross["total_users"] - cross["shared_users"],
            cross["total_papers"] - cross["shared_papers"],
        ]
        if cross
        else []
    )
    if cross and (
        suppressed or any(0 < value < minimum for value in [*cross.values(), *complements])
    ):
        cross = {"status": "SUPPRESSED_FOR_PRIVACY"}
    status = (
        "FAILED"
        if any(x["validation_status"] == "FAILED" for x in results.values())
        else (
            "WARNING"
            if any(x["validation_status"] == "WARNING" for x in results.values())
            else "PASSED"
        )
    )
    summary = {
        "run_id": manifest["run_id"],
        "status": status,
        "datasets": {
            name: {
                "schema_status": item["schema_status"],
                "validation_status": item["validation_status"],
                "privacy_suppressed": item.get("privacy_suppressed", False),
            }
            for name, item in public.items()
        },
        "cross_dataset": cross,
    }

    def write_json(name, data):
        (run_dir / name).write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    write_json("validation_summary.json", summary)
    for name, result in public.items():
        write_json(f"{name}_validation.json", result)
    issue_rows = [
        {"dataset": name, **issue}
        for name, result in public.items()
        for issue in result.get("issues", [])
    ]
    pd.DataFrame(issue_rows, columns=["dataset", "code", "severity", "count"]).to_csv(
        run_dir / "validation_issues.csv", index=False
    )
    lines = [
        "# Scholar Inbox data validation",
        "",
        f"Overall status: **{status}**.",
        "",
        "Checks are non-mutating; warnings do not necessarily block processing. "
        "The numeric meaning of the observed rating signs is not independently verified. "
        "Naive timestamps are interpreted as UTC for parsing only; the source timezone "
        "is not verified. Blank CSV fields are preserved as empty strings.",
        "",
    ]
    for name, result in public.items():
        lines.extend(
            [
                f"## {name.title()}",
                "",
                f"Schema: {result['schema_status']}; overall: {result['validation_status']}.",
                "",
            ]
        )
        if result.get("privacy_suppressed"):
            lines.extend(["Detailed aggregate values withheld for small-group privacy.", ""])
        else:
            lines.extend(
                [
                    f"Rows: {result.get('rows', 'unavailable')}; "
                    f"columns: {result.get('column_count', 'unavailable')}.",
                    "",
                    f"Identifiers: `{result.get('identifiers', {})}`",
                    "",
                    f"Timestamps: `{result.get('timestamps', {})}`",
                    "",
                    f"Duplicates: `{result.get('duplicates', {})}`",
                    "",
                    f"Ratings: `{result.get('ratings', {})}`",
                    "",
                ]
            )
        for item in result.get("issues", []):
            lines.append(f"- {item['severity']}: {item['code']} ({item['count']})")
        lines.append("")
    lines.extend(
        [
            "## Cross-dataset context",
            "",
            f"`{cross}`",
            "",
            "Repeated events can be legitimate. Missing timestamps are not imputed; "
            "temporal experiments need a separate policy. Explicit and implicit observations "
            "remain distinct. DS-08 should address preprocessing decisions separately.",
            "",
        ]
    )
    (run_dir / "validation_report.md").write_text("\n".join(lines), encoding="utf-8")
    write_json("run_manifest.json", manifest)
    return status
