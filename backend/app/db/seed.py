import json
from datetime import date
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.paper import Paper

SEED_PATH = Path(__file__).resolve().parents[2] / "data" / "seed_papers.json"


def load_seed_papers() -> list[dict]:
    if not SEED_PATH.exists():
        return []
    return json.loads(SEED_PATH.read_text(encoding="utf-8"))


def seed_papers(db: Session) -> int:
    existing = db.scalar(select(Paper.id).limit(1))
    if existing is not None:
        return 0
    papers = load_seed_papers()
    for item in papers:
        published = item["published_at"]
        if isinstance(published, str):
            published = date.fromisoformat(published)
        db.add(
            Paper(
                id=item["id"],
                title=item["title"],
                abstract=item["abstract"],
                authors=item.get("authors", []),
                categories=item.get("categories", []),
                published_at=published,
                source_url=item["source_url"],
                popularity=int(item.get("popularity", 0)),
            )
        )
    if papers:
        db.commit()
    return len(papers)
