import pandas as pd
import pandas.testing as pdt
import pytest

from research_model.metadata.joining import coverage, join_catalogue, match_metadata_stream


def test_left_join_coverage_and_no_mutation(tmp_path):
    metadata = pd.DataFrame(
        {
            "arxiv_id": ["2301.01234", "hep-th/9901001"],
            "title": ["Title", ""],
            "abstract": ["Abstract", None],
            "categories": ["cs.AI", "hep-th"],
            "user_id": ["x", "y"],
        }
    )
    original = metadata.copy(deep=True)
    ids = ["2301.01234", "missing", "2301.01234"]
    joined = join_catalogue(ids, metadata)
    assert set(joined.arxiv_id) == {"2301.01234", "missing"}
    assert "user_id" not in joined
    assert coverage(joined) == {
        "distinct_papers": 2,
        "matched": 1,
        "unmatched": 1,
        "metadata_coverage": 0.5,
        "metadata_coverage_percent": 50.0,
        "title_present": 1,
        "title_coverage": 0.5,
        "title_coverage_percent": 50.0,
        "abstract_present": 1,
        "abstract_coverage": 0.5,
        "abstract_coverage_percent": 50.0,
        "categories_present": 1,
        "categories_coverage": 0.5,
        "categories_coverage_percent": 50.0,
    }
    pdt.assert_frame_equal(metadata, original)
    path = tmp_path / "metadata.parquet"
    metadata.to_parquet(path)
    pdt.assert_frame_equal(match_metadata_stream(ids, path, batch_size=1), joined)
    missing = match_metadata_stream(["absent"], path, batch_size=1)
    assert coverage(missing)["matched"] == 0


def test_conflicting_metadata_rejected():
    with pytest.raises(ValueError):
        join_catalogue(["2301.00001"], pd.DataFrame({"arxiv_id": ["2301.00001", "2301.00001"]}))
