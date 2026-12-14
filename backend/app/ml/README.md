# ML mock contract

This package defines the interface used by the API. The other developer can
replace `MockRecommenderEngine` with the real engine without changing routes or
schemas.

## Interface

`RecommenderEngine` (`base.py`):

- `select_next(candidates, asked_ids, feedback) -> paper_id | None`
- `recommend(candidates, feedback, limit) -> list[RankedCandidate]`
- `model_version: str`

`Feedback.value` is only `like` or `dislike`. Skipped onboarding questions are
not feedback.

## Current mock

`MockRecommenderEngine` (`mock.py`, `model_version="mock-v1"`):

- `select_next`: popularity order, excludes asked IDs.
- `recommend`: popularity plus category affinity from explicit feedback.

The mock is deterministic and uses no trained artifact.

## Expected real engine

- Load a validated artifact from `model/artifacts/` (or configured path).
- Keep the same method signatures.
- Return `model_version` matching the artifact manifest.
- Exclude rated and asked papers before ranking.
- Handle zero feedback and single-class feedback.
