"""Validate observed rating tokens while preserving unverified semantics."""


def preprocess_ratings(frame, allowed=("1", "-1"), binary_mapping=None):
    result = frame.copy(deep=True)
    ratings = result["rating"].astype("string")
    invalid = ratings.isna() | ~ratings.isin(allowed)
    if invalid.any():
        raise ValueError(f"Unsupported or missing ratings: {int(invalid.sum())} rows")
    result["rating"] = ratings
    if binary_mapping is not None:
        raise ValueError("Binary mapping is disabled until rating semantics are verified")
    return result, {
        "allowed_raw_codes": list(allowed),
        "raw_code_counts": {key: int(ratings.eq(key).sum()) for key in allowed},
        "unsupported_or_missing": int(invalid.sum()),
        "binary_mapping": None,
        "meaning": "Numeric sentiment mapping remains unverified.",
    }
