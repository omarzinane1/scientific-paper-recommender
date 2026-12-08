"""Synthetic environment checks; these do not validate real datasets."""

import pandas as pd
import pandera.pandas as pa
import pytest
from pandas.testing import assert_frame_equal

pytestmark = [pytest.mark.data, pytest.mark.smoke]


def test_fictional_frames(papers, interactions):
    assert len(papers) == 3
    assert interactions["rating"].tolist()[:2] == [1, 0]
    assert pd.isna(interactions.loc[2, "rating"])


def test_parquet_round_trip(interactions, tmp_path):
    path = tmp_path / "synthetic.parquet"
    interactions.to_parquet(path, engine="pyarrow", index=False)
    assert_frame_equal(interactions, pd.read_parquet(path, engine="pyarrow"))


def test_synthetic_schema_accepts_and_rejects(interactions):
    schema = pa.DataFrameSchema(
        {"rating": pa.Column(pd.Int64Dtype(), pa.Check.isin([0, 1]), nullable=True)}
    )
    schema.validate(interactions)
    invalid = interactions.copy()
    invalid.loc[0, "rating"] = 2
    with pytest.raises(pa.errors.SchemaError):
        schema.validate(invalid)
