"""Local paper-only left join with duplicate-key rejection."""

import pandas as pd
import pyarrow.parquet as pq

from research_model.metadata.normalization import normalize_arxiv_id

FIELDS = [
    "arxiv_id",
    "id",
    "title",
    "title_clean",
    "abstract",
    "abstract_clean",
    "authors",
    "categories",
    "categories_list",
    "doi",
    "update_date",
]


def join_catalogue(paper_ids, metadata, version_policy="preserve"):
    """Join synthetic or already-filtered metadata without modifying caller inputs."""
    ids = [normalize_arxiv_id(value, version_policy) for value in paper_ids]
    if any(value is None for value in ids):
        raise ValueError("Paper catalogue contains an invalid ID")
    catalogue = pd.DataFrame({"arxiv_id": sorted(set(ids))}, dtype="string")
    if "arxiv_id" not in metadata.columns:
        raise ValueError("Metadata lacks arxiv_id")
    safe = metadata.loc[:, [name for name in FIELDS if name in metadata.columns]].copy(deep=True)
    safe["arxiv_id"] = safe["arxiv_id"].map(lambda x: normalize_arxiv_id(x, version_policy))
    if safe.arxiv_id.isna().any() or safe.arxiv_id.duplicated().any():
        raise ValueError("Metadata has invalid or duplicate normalized IDs")
    merged = catalogue.merge(safe, how="left", on="arxiv_id", validate="one_to_one", indicator=True)
    merged["metadata_matched"] = merged.pop("_merge").eq("both")
    return merged


def match_metadata_stream(paper_ids, path, version_policy="preserve", batch_size=10000):
    """Scan metadata in bounded batches and retain only rows matching the local catalogue."""
    ids = {normalize_arxiv_id(x, version_policy) for x in paper_ids}
    if None in ids:
        raise ValueError("Paper catalogue contains an invalid ID")
    parquet = pq.ParquetFile(path)
    fields = [field for field in FIELDS if field in parquet.schema_arrow.names]
    if "arxiv_id" not in fields:
        raise ValueError("Metadata lacks arxiv_id")
    found = {}
    for batch in parquet.iter_batches(batch_size=batch_size, columns=fields):
        for row in batch.to_pylist():
            key = normalize_arxiv_id(row["arxiv_id"], version_policy)
            if key in ids:
                if key in found:
                    raise ValueError("Matched metadata has duplicate normalized IDs")
                row["arxiv_id"] = key
                found[key] = row
    metadata = pd.DataFrame.from_records(list(found.values()), columns=fields)
    return join_catalogue(ids, metadata, version_policy)


def coverage(joined):
    total = len(joined)
    matched = int(joined.metadata_matched.sum())
    result = {
        "distinct_papers": total,
        "matched": matched,
        "unmatched": total - matched,
        "metadata_coverage": matched / total if total else None,
        "metadata_coverage_percent": 100 * matched / total if total else None,
    }
    for field in ("title", "abstract", "categories"):
        count = (
            int(joined[field].fillna("").astype(str).str.strip().ne("").sum())
            if field in joined
            else 0
        )
        result[f"{field}_present"] = count
        result[f"{field}_coverage"] = count / total if total else None
        result[f"{field}_coverage_percent"] = 100 * count / total if total else None
    return result
