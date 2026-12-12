import pytest

from research_model.data.loading import file_metadata, load_interactions


def test_load_preserves_identifier_tokens(tmp_path):
    path = tmp_path / "fiction.csv"
    path.write_text("arxiv_id,user_id,rating,time\n0001,001,1,2020-01-01\n", encoding="utf-8")
    frame = load_interactions(path, explicit=True)
    assert frame.loc[0, "arxiv_id"] == "0001"
    assert frame.loc[0, "user_id"] == "001"
    assert len(file_metadata(path)["sha256"]) == 64


def test_missing_file_and_columns(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_interactions(tmp_path / "missing.csv")
    path = tmp_path / "invalid.csv"
    path.write_text("arxiv_id,user_id\na,b\n", encoding="utf-8")
    with pytest.raises(ValueError, match="time"):
        load_interactions(path)
