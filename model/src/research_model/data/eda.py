"""Aggregate-only exploratory statistics, with no dense interaction matrix."""

import math

import numpy as np
import pandas as pd


def valid_mask(frame):
    return (
        frame["user_id"].notna()
        & frame["arxiv_id"].notna()
        & frame["user_id"].str.strip().ne("")
        & frame["arxiv_id"].str.strip().ne("")
    )


def unique_pairs(frame):
    return frame.loc[valid_mask(frame), ["user_id", "arxiv_id"]].drop_duplicates()


def sparsity(frame):
    pairs = unique_pairs(frame)
    users, items, observed = pairs.user_id.nunique(), pairs.arxiv_id.nunique(), len(pairs)
    possible = users * items
    density = observed / possible if possible else None
    return {
        "users": users,
        "papers": items,
        "observed_pairs": observed,
        "possible_pairs": possible,
        "density": density,
        "sparsity": 1 - density if density is not None else None,
    }


def distribution(values):
    values = pd.Series(values, dtype=float)
    if values.empty:
        return {
            key: None
            for key in ("min", "max", "mean", "median", "std", "q25", "q75", "q90", "q95", "q99")
        }
    return {
        "min": float(values.min()),
        "max": float(values.max()),
        "mean": float(values.mean()),
        "median": float(values.median()),
        "std": float(values.std()) if len(values) > 1 else 0.0,
        **{f"q{int(q * 100)}": float(values.quantile(q)) for q in (0.25, 0.75, 0.90, 0.95, 0.99)},
    }


def counts(frame, column, distinct=False):
    valid = frame.loc[valid_mask(frame)]
    if distinct:
        valid = valid.drop_duplicates(["user_id", "arxiv_id"])
    return valid.groupby(column, sort=False).size()


def activity(frame):
    return {
        "events": distribution(counts(frame, "user_id")),
        "unique_papers": distribution(counts(frame, "user_id", True)),
    }


def cold_start(frame, thresholds):
    result = []
    for measure, values in (
        ("events", counts(frame, "user_id")),
        ("unique_papers", counts(frame, "user_id", True)),
    ):
        for threshold in thresholds:
            count = int((values <= threshold).sum())
            result.append(
                {
                    "measure": measure,
                    "threshold": threshold,
                    "users": count,
                    "denominator": len(values),
                    "proportion": count / len(values) if len(values) else None,
                }
            )
    return result


def onboarding(frame, budgets, holds, positive="1", negative="-1"):
    valid = frame.loc[valid_mask(frame) & frame.rating.isin([positive, negative])]
    distinct = valid.groupby("user_id").arxiv_id.nunique()
    classes = valid.groupby("user_id").rating.nunique().reindex(distinct.index).eq(2)
    result = []
    for budget in budgets:
        for hold in holds:
            eligible = distinct >= budget + hold
            n = int(eligible.sum())
            result.append(
                {
                    "budget": budget,
                    "hold": hold,
                    "eligible_users": n,
                    "both_classes_users": int((eligible & classes).sum()),
                    "denominator": len(distinct),
                    "proportion": n / len(distinct) if len(distinct) else None,
                }
            )
    return result


def overlap(left, right):
    left_pairs, right_pairs = unique_pairs(left), unique_pairs(right)
    result = {}
    for name, a, b in (
        ("users", set(left_pairs.user_id), set(right_pairs.user_id)),
        ("papers", set(left_pairs.arxiv_id), set(right_pairs.arxiv_id)),
        ("pairs", set(map(tuple, left_pairs.to_numpy())), set(map(tuple, right_pairs.to_numpy()))),
    ):
        shared = len(a & b)
        result[name] = {
            "explicit": len(a),
            "implicit": len(b),
            "shared": shared,
            "explicit_only": len(a - b),
            "implicit_only": len(b - a),
            "jaccard": shared / len(a | b) if a | b else None,
            "shared_over_explicit": shared / len(a) if a else None,
            "shared_over_implicit": shared / len(b) if b else None,
        }
    return result


def popularity(frame, thresholds=(1, 3, 5, 10, 20)):
    events = counts(frame, "arxiv_id")
    unique = counts(frame, "arxiv_id", True)
    ordered = np.sort(events.to_numpy())[::-1]
    total = int(ordered.sum())
    concentration = {
        str(p): float(ordered[: math.ceil(len(ordered) * p / 100)].sum() / total) if total else None
        for p in (1, 5, 10)
    }
    return {
        "events": distribution(events),
        "unique_users": distribution(unique),
        "concentration": concentration,
        "papers": len(events),
        "thresholds": [
            {
                "threshold": threshold,
                "papers_at_most": int((events <= threshold).sum()),
                "denominator": len(events),
            }
            for threshold in thresholds
        ],
    }


def analyze(
    frame,
    explicit=False,
    thresholds=(1, 3, 5, 10, 20),
    budgets=(0, 3, 5, 10, 20),
    holds=(1, 5),
    positive="1",
    negative="-1",
    timestamp_format="mixed",
    timezone="UTC",
    item_thresholds=(1, 3, 5, 10, 20),
):
    if timezone != "UTC":
        raise ValueError("Only UTC analytical timestamp interpretation is supported")
    valid = frame.loc[valid_mask(frame)].copy()
    ts = pd.to_datetime(
        frame.time.replace("", pd.NA), format=timestamp_format, errors="coerce", utc=True
    )
    temporal = frame.loc[ts.notna(), ["user_id", "arxiv_id"]].copy()
    temporal["month"] = ts[ts.notna()].dt.strftime("%Y-%m")
    temporal = temporal.loc[valid_mask(temporal)]
    monthly = (
        temporal.groupby("month")
        .agg(
            events=("user_id", "size"), users=("user_id", "nunique"), papers=("arxiv_id", "nunique")
        )
        .reset_index()
        .to_dict("records")
    )
    missing = {
        c: {
            "missing": int(frame[c].isna().sum()),
            "empty": int(frame[c].fillna("").str.strip().eq("").sum()),
            "empty_percent": float(frame[c].fillna("").str.strip().eq("").mean() * 100)
            if len(frame)
            else None,
        }
        for c in frame.columns
    }
    pair_groups = valid.groupby(["user_id", "arxiv_id"], sort=False, dropna=False)
    sizes = pair_groups.size()
    duplicates = {
        "exact_duplicate_rows": int(frame.duplicated().sum()),
        "repeated_pairs": int((sizes > 1).sum()),
        "extra_pair_events": int((sizes - 1).clip(lower=0).sum()),
        "pairs_multiple_times": int((pair_groups.time.nunique(dropna=False) > 1).sum()),
    }
    ratings = {}
    if explicit:
        rating_counts = frame.rating.value_counts(dropna=False).to_dict()
        per_user = (
            valid.loc[valid.rating.isin([positive, negative])]
            .groupby("user_id")
            .rating.agg(lambda s: frozenset(s))
        )
        ratings = {
            "positive_assumed": int(rating_counts.get(positive, 0)),
            "negative_assumed": int(rating_counts.get(negative, 0)),
            "unknown": int(
                len(frame) - rating_counts.get(positive, 0) - rating_counts.get(negative, 0)
            ),
            "only_positive_users": int((per_user == frozenset([positive])).sum()),
            "only_negative_users": int((per_user == frozenset([negative])).sum()),
            "both_class_users": int((per_user == frozenset([positive, negative])).sum()),
            "class_user_denominator": len(per_user),
        }
        user_counts = valid.loc[valid.rating.isin([positive, negative])].groupby("user_id")
        rating_totals = user_counts.rating.value_counts().unstack(fill_value=0)
        ratings["per_user_positive_events"] = distribution(
            rating_totals[positive] if positive in rating_totals else [0] * len(rating_totals)
        )
        ratings["per_user_negative_events"] = distribution(
            rating_totals[negative] if negative in rating_totals else [0] * len(rating_totals)
        )
        known = valid.loc[valid.rating.isin([positive, negative])]
        duplicates["contradictory_pairs"] = int(
            (known.groupby(["user_id", "arxiv_id"]).rating.nunique() > 1).sum()
        )
        duplicates["repeated_identical_rating_events"] = int(
            valid.duplicated(["user_id", "arxiv_id", "rating"]).sum()
        )
    return {
        "overview": {
            "rows": len(frame),
            "columns": list(frame.columns),
            "column_count": len(frame.columns),
            "dtypes": {c: str(t) for c, t in frame.dtypes.items()},
            "memory_bytes": int(frame.memory_usage(deep=True).sum()),
            "valid_pair_rows": len(valid),
            "invalid_identifier_rows": len(frame) - len(valid),
            **sparsity(frame),
        },
        "missing": missing,
        "duplicates": duplicates,
        "ratings": ratings,
        "activity": activity(frame),
        "popularity": popularity(frame, item_thresholds),
        "cold_start": cold_start(frame, thresholds),
        "onboarding": onboarding(frame, budgets, holds, positive, negative) if explicit else [],
        "temporal": {
            "earliest": ts.min().isoformat() if ts.notna().any() else None,
            "latest": ts.max().isoformat() if ts.notna().any() else None,
            "invalid_nonempty": int(
                (ts.isna() & frame.time.notna() & frame.time.str.strip().ne("")).sum()
            ),
            "missing": int((frame.time.isna() | frame.time.str.strip().eq("")).sum()),
            "monthly": monthly,
        },
    }
