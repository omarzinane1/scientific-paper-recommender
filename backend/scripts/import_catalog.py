import argparse
from pathlib import Path
from time import perf_counter

import pyarrow.parquet as pq
from sqlalchemy import create_engine, func, select
from sqlalchemy.dialects.postgresql import insert

from app.models.paper import Paper


def import_catalog(path: Path, database_url: str) -> None:
    engine = create_engine(database_url)
    parquet = pq.ParquetFile(path)

    imported = 0
    start = perf_counter()

    columns = [
        "arxiv_id",
        "title",
        "abstract",
        "authors",
        "categories_list",
        "eligible_nlp",
    ]

    table = Paper.__table__

    try:
        with engine.begin() as connection:
            for batch in parquet.iter_batches(
                batch_size=5000,
                columns=columns,
            ):
                records = []

                for row in batch.to_pylist():
                    if not row["eligible_nlp"]:
                        continue

                    paper_id = row["arxiv_id"]

                    authors = [
                        name.strip()
                        for name in (row["authors"] or "").split(",")
                        if name.strip()
                    ]

                    records.append(
                        {
                            "id": paper_id,
                            "title": row["title"],
                            "abstract": row["abstract"],
                            "authors": authors,
                            "categories": row["categories_list"] or [],
                            "published_at": None,
                            "source_url": f"https://arxiv.org/abs/{paper_id}",
                            "popularity": 0,
                        }
                    )

                if not records:
                    continue

                statement = insert(table)

                statement = statement.on_conflict_do_update(
                    index_elements=["id"],
                    set_={
                        "title": statement.excluded.title,
                        "abstract": statement.excluded.abstract,
                        "authors": statement.excluded.authors,
                        "categories": statement.excluded.categories,
                        "source_url": statement.excluded.source_url,
                    },
                )

                connection.execute(statement, records)
                imported += len(records)

                print(f"Processed: {imported:,}", flush=True)

            if imported != 354613:
                raise RuntimeError(
                    f"Unexpected eligible count: {imported}"
                )

            total = connection.scalar(
                select(func.count()).select_from(table)
            )

        print("Imported eligible articles:", imported)
        print("Total database articles:", total)
        print("Elapsed seconds:", round(perf_counter() - start, 2))
        print("CATALOG IMPORT OK")

    finally:
        engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", type=Path, required=True)
    args = parser.parse_args()

    from app.core.config import get_settings

    import_catalog(args.catalog, get_settings().database_url)
