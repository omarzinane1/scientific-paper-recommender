import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from research_model.preprocessing.ratings import preprocess_ratings


def test_observed_tokens_are_preserved_without_unverified_binary_mapping():
    frame = pd.DataFrame({"rating": ["1", "-1"]}, dtype="string")
    before = frame.copy(deep=True)
    result, info = preprocess_ratings(frame)
    assert_frame_equal(frame, before)
    assert result.rating.tolist() == ["1", "-1"]
    assert "rating_binary" not in result
    assert info["binary_mapping"] is None


def test_unsupported_rating_and_unverified_mapping_fail():
    with pytest.raises(ValueError):
        preprocess_ratings(pd.DataFrame({"rating": ["bad"]}, dtype="string"))
    with pytest.raises(ValueError, match="disabled"):
        preprocess_ratings(pd.DataFrame({"rating": ["1"]}, dtype="string"), binary_mapping={"1": 1})
