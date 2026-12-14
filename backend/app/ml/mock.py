from app.ml.base import CandidatePaper, Feedback, RankedCandidate


class MockRecommenderEngine:
    model_version = "mock-v1"

    def _affinity(self, feedback: list[Feedback]) -> dict[str, int]:
        scores: dict[str, int] = {}
        for item in feedback:
            delta = 1 if item.value == "like" else -1
            for category in item.categories:
                scores[category] = scores.get(category, 0) + delta
        return scores

    def select_next(
        self,
        *,
        candidates: list[CandidatePaper],
        asked_ids: set[str],
        feedback: list[Feedback],
    ) -> str | None:
        remaining = [paper for paper in candidates if paper.paper_id not in asked_ids]
        if not remaining:
            return None
        # shortcut: popularity-first selection; replace with hybrid score (I+D+A).
        remaining.sort(key=lambda paper: (-paper.popularity, paper.paper_id))
        return remaining[0].paper_id

    def recommend(
        self,
        *,
        candidates: list[CandidatePaper],
        feedback: list[Feedback],
        limit: int,
    ) -> list[RankedCandidate]:
        affinity = self._affinity(feedback)
        rated_ids = {item.paper_id for item in feedback}
        pool = [paper for paper in candidates if paper.paper_id not in rated_ids]
        if not pool:
            return []
        lo = min(p.popularity for p in pool)
        hi = max(p.popularity for p in pool)
        span = hi - lo or 1

        ranked: list[RankedCandidate] = []
        for paper in pool:
            aff = sum(affinity.get(category, 0) for category in paper.categories)
            semantic = max(-1.0, min(1.0, aff / 2))
            score = 0.62 * ((paper.popularity - lo) / span) + 0.28 * semantic + 0.1
            ranked.append(
                RankedCandidate(
                    paper_id=paper.paper_id,
                    score=max(0.0, min(1.0, score)),
                    explanation=self._explain(
                        paper.categories, affinity, bool(feedback)
                    ),
                )
            )
        ranked.sort(key=lambda item: (-item.score, item.paper_id))
        return ranked[:limit]

    def _explain(
        self, categories: list[str], affinity: dict[str, int], has_feedback: bool
    ) -> str:
        if not has_feedback:
            return "Sélection fondée sur la popularité du catalogue, avant tout retour."
        liked = [category for category in categories if affinity.get(category, 0) > 0]
        if liked:
            return (
                "Proche des catégories que vous avez jugées pertinentes : "
                + ", ".join(liked)
                + "."
            )
        return "Sélection équilibrée à partir de vos évaluations."
