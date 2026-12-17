"""Prepare a deduplicated, paper-only catalogue from local interactions."""

from pathlib import Path

import pyarrow.parquet as pq

from research_model.metadata.normalization import normalize_arxiv_id


def paper_ids_from_parquet(paths, version_policy="preserve", batch_size=10000):
    """Read only normalized paper IDs; no user or feedback columns are loaded."""
    if batch_size < 1:
        raise ValueError("Batch size must be positive")
    ids = set()
    for path in paths:
        parquet = pq.ParquetFile(Path(path))
        if "arxiv_id_normalized" not in parquet.schema_arrow.names:
            raise ValueError("Processed interactions lack arxiv_id_normalized")
        for batch in parquet.iter_batches(batch_size=batch_size, columns=["arxiv_id_normalized"]):
            for value in batch.column(0).to_pylist():
                paper_id = normalize_arxiv_id(value, version_policy)
                if paper_id is None:
                    raise ValueError("Processed interactions contain an empty paper identifier")
                ids.add(paper_id)
    return ids
