"""Preserve events by default; optionally remove exact raw duplicates."""

from research_model.validation.checks import duplicate_counts


def apply_duplicate_policy(frame, explicit, exact_policy="keep", contradictory_policy="keep"):
    if exact_policy not in {"keep", "drop_exact"}:
        raise ValueError("Unsupported exact duplicate policy")
    if contradictory_policy not in {"keep", "error"}:
        raise ValueError("Unsupported contradictory rating policy")
    findings = duplicate_counts(frame, explicit)
    if contradictory_policy == "error" and findings.get("contradictory_ratings", 0):
        raise ValueError("Contradictory ratings require review")
    result = (
        frame.drop_duplicates().copy() if exact_policy == "drop_exact" else frame.copy(deep=True)
    )
    return result, {
        **findings,
        "exact_removed": len(frame) - len(result),
        "exact_policy": exact_policy,
        "contradictory_policy": contradictory_policy,
    }
