"""Pandera contracts for the two types of Scholar Inbox interaction."""

import pandas as pd
import pandera.pandas as pa


def _valid_id(series):
    return series.map(lambda value: isinstance(value, str) and bool(value.strip()))


def _valid_rating(series, allowed):
    return series.map(lambda value: isinstance(value, str) and value in allowed)


def _valid_time(series, fmt, nullable):
    missing = series.isna()
    strings = series.map(lambda value: isinstance(value, str))
    blank = strings & series.where(strings, "").str.strip().eq("")
    candidates = series.where(strings & ~blank, pd.NA)
    parsed = pd.to_datetime(candidates, format=fmt, errors="coerce", utc=True)
    return (missing | blank if nullable else pd.Series(False, index=series.index)) | (
        strings & ~blank & parsed.notna()
    )


def build_schema(explicit, config):
    """Construct a non-coercing schema; semantic sign mapping is deliberately unspecified."""
    identifier = lambda: pa.Column(  # noqa: E731
        None, checks=pa.Check(_valid_id, ignore_na=False), nullable=True, coerce=False
    )
    columns = {"arxiv_id": identifier(), "user_id": identifier()}
    if explicit:
        allowed = set(config["ratings"]["allowed"])
        columns["rating"] = pa.Column(
            None,
            checks=pa.Check(lambda s: _valid_rating(s, allowed), ignore_na=False),
            nullable=True,
            coerce=False,
        )
    timestamp = config["timestamps"]
    columns["time"] = pa.Column(
        None,
        checks=pa.Check(
            lambda s: _valid_time(s, timestamp["format"], timestamp["nullable"]), ignore_na=False
        ),
        nullable=True,
        coerce=False,
    )
    return pa.DataFrameSchema(columns, coerce=False, strict=False, unique_column_names=True)
