"""Write local, paper-only joining results and aggregate reports."""

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


def write_reports(joined, stats, output_dir, report_dir, provenance):
    output_dir, report_dir = Path(output_dir), Path(report_dir)
    output_dir.mkdir(parents=True, exist_ok=False)
    report_dir.mkdir(parents=True, exist_ok=False)
    joined.to_parquet(output_dir / "joined_papers.parquet", index=False)
    pd.DataFrame([stats]).to_csv(report_dir / "join_coverage_summary.csv", index=False)
    pd.DataFrame(
        [{k: v for k, v in stats.items() if k.endswith("_present") or "_coverage" in k}]
    ).to_csv(report_dir / "metadata_quality_summary.csv", index=False)
    (report_dir / "run_manifest.json").write_text(
        json.dumps(
            {
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                **provenance,
                "coverage": stats,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (report_dir / "metadata_report.md").write_text(
        "# Jointure locale des métadonnées\n\n"
        "La jointure gauche conserve tous les articles distincts, même sans correspondance. "
        "Les couvertures utilisent tous les articles distincts comme dénominateur. "
        "Aucune colonne d'utilisateur ou d'interaction n'est exportée.\n\n"
        + "\n".join(f"- {key}: {value}" for key, value in stats.items())
        + "\n",
        encoding="utf-8",
    )
