import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from research_model.preprocessing.identifiers import preprocess_identifiers


def test_preserves_raw_ids_and_trims_separate_fields():
    frame = pd.DataFrame(
        {"user_id": [" 001 ", "002"], "arxiv_id": [" 2401.00001v2 ", "hep-th/9901001v1"]},
        dtype="string",
    )
    before = frame.copy(deep=True)
    result, stats = preprocess_identifiers(frame)
    assert_frame_equal(frame, before)
    assert result.user_id.tolist() == [" 001 ", "002"]
    assert result.user_id_normalized.tolist() == ["001", "002"]
    assert result.arxiv_id.tolist() == [" 2401.00001v2 ", "hep-th/9901001v1"]
    assert result.arxiv_id_normalized.tolist() == ["2401.00001v2", "hep-th/9901001v1"]
    assert stats["arxiv_ids_changed"] == 1


def test_optional_suffix_removal_keeps_legacy_prefix():
    frame = pd.DataFrame(
        {"user_id": ["x", "y"], "arxiv_id": ["2401.00001v2", "hep-th/9901001v1"]}, dtype="string"
    )
    result, _ = preprocess_identifiers(frame, arxiv_version_policy="strip_suffix")
    assert result.arxiv_id_normalized.tolist() == ["2401.00001", "hep-th/9901001"]
    assert result.arxiv_id.tolist() == frame.arxiv_id.tolist()


def test_invalid_id_and_unsupported_policy():
    frame = pd.DataFrame({"user_id": [" "], "arxiv_id": ["paper"]}, dtype="string")
    with pytest.raises(ValueError):
        preprocess_identifiers(frame)
    with pytest.raises(ValueError):
        preprocess_identifiers(frame, arxiv_version_policy="unknown")
