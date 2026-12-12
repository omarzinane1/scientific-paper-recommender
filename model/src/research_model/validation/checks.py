"""Aggregate checks that do not modify input data or export row-level values."""

import pandas as pd
import pandera.errors

from research_model.validation.schemas import build_schema


def identifier_counts(series):
    null = series.isna()
    string = series.map(lambda value: isinstance(value, str))
    empty = string & series.where(string, "").str.strip().eq("")
    return {
        "null": int(null.sum()),
        "empty_or_whitespace": int(empty.sum()),
        "non_string": int((~null & ~string).sum()),
    }


def timestamp_counts(series, fmt="mixed"):
    null = series.isna()
    string = series.map(lambda value: isinstance(value, str))
    blank = string & series.where(string, "").str.strip().eq("")
    candidates = series.where(string & ~blank, pd.NA)
    parsed = pd.to_datetime(candidates, format=fmt, errors="coerce", utc=True)
    invalid = (~null & ~blank) & parsed.isna()
    return {
        "null": int(null.sum()),
        "empty_or_whitespace": int(blank.sum()),
        "invalid_nonempty": int(invalid.sum()),
        "earliest": parsed.min().isoformat() if parsed.notna().any() else None,
        "latest": parsed.max().isoformat() if parsed.notna().any() else None,
    }


def duplicate_counts(frame, explicit, allowed=("1", "-1")):
    valid = frame.loc[
        frame.user_id.map(lambda x: isinstance(x, str) and bool(x.strip()))
        & frame.arxiv_id.map(lambda x: isinstance(x, str) and bool(x.strip()))
    ]
    groups = valid.groupby(["user_id", "arxiv_id"], sort=False, dropna=False)
    sizes = groups.size()
    result = {
        "exact": int(frame.duplicated().sum()),
        "repeated_pairs": int((sizes > 1).sum()),
        "different_times": int((groups.time.nunique(dropna=False) > 1).sum()),
    }
    if explicit:
        known = valid.loc[valid.rating.isin(allowed)]
        result["contradictory_ratings"] = int(
            (known.groupby(["user_id", "arxiv_id"]).rating.nunique() > 1).sum()
        )
    return result


def cross_dataset(explicit, implicit):
    def pairs(frame):
        mask = frame.user_id.map(
            lambda x: isinstance(x, str) and bool(x.strip())
        ) & frame.arxiv_id.map(lambda x: isinstance(x, str) and bool(x.strip()))
        return frame.loc[mask, ["user_id", "arxiv_id"]].drop_duplicates()

    a, b = pairs(explicit), pairs(implicit)
    ua, ub = set(a.user_id), set(b.user_id)
    ia, ib = set(a.arxiv_id), set(b.arxiv_id)
    pa = set(map(tuple, a.to_numpy()))
    pb = set(map(tuple, b.to_numpy()))
    return {
        "total_users": len(ua | ub),
        "shared_users": len(ua & ub),
        "total_papers": len(ia | ib),
        "shared_papers": len(ia & ib),
        "shared_pairs": len(pa & pb),
    }


def validate_frame(frame, explicit, config):
    """Return deterministic aggregate findings, leaving `frame` unchanged."""
    if not isinstance(frame, pd.DataFrame):
        return {
            "schema_status": "FAILED",
            "validation_status": "FAILED",
            "issues": [{"code": "invalid_structure", "severity": "ERROR", "count": 1}],
        }
    expected = config["columns"]["explicit" if explicit else "implicit"]
    issues = []

    def issue(code, severity, count):
        if count:
            issues.append({"code": code, "severity": severity, "count": int(count)})

    issue("duplicate_column_names", "ERROR", int(frame.columns.duplicated().sum()))
    missing_columns = [name for name in expected if name not in frame.columns]
    issue("missing_required_columns", "ERROR", len(missing_columns))
    issue(
        "unexpected_columns",
        config["columns"]["unexpected"],
        len(set(frame.columns) - set(expected)),
    )
    result = {
        "rows": len(frame),
        "column_count": len(frame.columns),
        "issues": issues,
        "identifiers": {},
        "timestamps": {},
        "duplicates": {},
        "ratings": {},
    }
    if missing_columns or frame.columns.duplicated().any():
        result.update(schema_status="FAILED", validation_status="FAILED")
        return result
    ids = {name: identifier_counts(frame[name]) for name in ("user_id", "arxiv_id")}
    result["identifiers"] = ids
    for name, counts in ids.items():
        for kind, count in counts.items():
            issue(f"{name}_{kind}", "ERROR", count)
    times = timestamp_counts(frame.time, config["timestamps"]["format"])
    result["timestamps"] = times
    issue("invalid_timestamps", "ERROR", times["invalid_nonempty"])
    absent = times["null"] + times["empty_or_whitespace"]
    time_issue = (
        absent
        if not config["timestamps"]["nullable"]
        or absent > config["warning_thresholds"]["missing_timestamps"]
        else 0
    )
    issue(
        "missing_timestamps", "WARNING" if config["timestamps"]["nullable"] else "ERROR", time_issue
    )
    if explicit:
        allowed = config["ratings"]["allowed"]
        null = frame.rating.isna()
        blank = frame.rating.map(lambda x: isinstance(x, str) and not x.strip())
        counts = {value: int(frame.rating.eq(value).fillna(False).sum()) for value in allowed}
        unsupported = int((~null & ~blank & ~frame.rating.isin(allowed)).sum())
        result["ratings"] = {
            "allowed": allowed,
            "counts": counts,
            "missing": int((null | blank).sum()),
            "unsupported": unsupported,
            "semantics": config["ratings"]["semantics"],
        }
        issue("missing_ratings", "ERROR", int((null | blank).sum()))
        issue("unsupported_ratings", "ERROR", unsupported)
    duplicates = duplicate_counts(frame, explicit, config["ratings"]["allowed"])
    result["duplicates"] = duplicates
    for name, count in duplicates.items():
        issue(name, config["duplicates"][name], count)
    try:
        build_schema(explicit, config).validate(frame, lazy=False)
        result["schema_status"] = "PASSED"
    except (pandera.errors.SchemaError, pandera.errors.SchemaErrors):
        result["schema_status"] = "FAILED"
        if not any(x["severity"] == "ERROR" for x in issues):
            issue("pandera_contract_failure", "ERROR", 1)
    result["validation_status"] = (
        "FAILED"
        if any(x["severity"] == "ERROR" for x in issues)
        else ("WARNING" if any(x["severity"] == "WARNING" for x in issues) else "PASSED")
    )
    result["blocking_errors"] = [item for item in issues if item["severity"] == "ERROR"]
    result["warnings"] = [item for item in issues if item["severity"] == "WARNING"]
    result["informational_findings"] = [item for item in issues if item["severity"] == "INFO"]
    result["missing_values"] = {
        "identifiers": ids,
        "timestamps": times["null"] + times["empty_or_whitespace"],
    }
    result["invalid_values"] = {
        "timestamps": times["invalid_nonempty"],
        "ratings": result["ratings"].get("unsupported", 0),
    }
    return result
