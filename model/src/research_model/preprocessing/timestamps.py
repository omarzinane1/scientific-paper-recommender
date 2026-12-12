"""Parse timestamps into a separate UTC-aware field."""

import pandas as pd


def preprocess_timestamps(frame, fmt="mixed", timezone="UTC"):
    if timezone != "UTC":
        raise ValueError("Only the explicit UTC interpretation is supported")
    result = frame.copy(deep=True)
    raw = result["time"].astype("string")
    missing = raw.isna() | raw.str.strip().eq("").fillna(False)
    parsed = pd.to_datetime(raw.mask(missing), format=fmt, errors="coerce", utc=True)
    invalid = ~missing & parsed.isna()
    result["timestamp_utc"] = parsed
    return result, {
        "parsed": int(parsed.notna().sum()),
        "missing": int(missing.sum()),
        "invalid_nonempty": int(invalid.sum()),
    }
