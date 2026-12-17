import pandas as pd
import pytest

from research_model.metadata.normalization import extract_record, normalize_arxiv_id
from research_model.preprocessing.identifiers import preprocess_identifiers


@pytest.mark.parametrize("policy", ["preserve", "strip_suffix"])
@pytest.mark.parametrize("identifier", [" 2301.01234v2 ", " hep-th/9901001v1 ", " 2401.12345 "])
def test_matches_ds08(identifier, policy):
    frame = pd.DataFrame({"user_id": ["u"], "arxiv_id": [identifier]})
    normalized = preprocess_identifiers(frame, arxiv_version_policy=policy)[0]
    assert normalize_arxiv_id(identifier, policy) == normalized["arxiv_id_normalized"].iloc[0]


def test_text_and_categories_preserve_originals():
    record = extract_record(
        {
            "id": "  hep-th/9901001v1 ",
            "title": " A\n  title ",
            "abstract": " x\n y ",
            "categories": "hep-th  gr-qc hep-th",
        }
    )
    assert record["id"] == "  hep-th/9901001v1 "
    assert record["arxiv_id"] == "hep-th/9901001v1"
    assert record["title"] == " A\n  title "
    assert record["title_clean"] == "A title"
    assert record["abstract_clean"] == "x y"
    assert record["categories_list"] == ["hep-th", "gr-qc"]
    assert record["doi"] is None


def test_invalid_record():
    with pytest.raises(ValueError):
        extract_record({"id": "", "title": "x"})
    with pytest.raises(ValueError):
        extract_record({"id": "123", "title": ["not text"]})
