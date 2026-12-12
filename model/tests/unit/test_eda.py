import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from research_model.data.eda import (
    activity,
    analyze,
    cold_start,
    onboarding,
    overlap,
    popularity,
    sparsity,
)


@pytest.fixture
def frame():
    return pd.DataFrame(
        {
            "user_id": ["a", "a", "a", "a", "b", ""],
            "arxiv_id": ["x", "x", "y", "z", "x", "q"],
            "rating": ["1", "1", "-1", "1", "-1", "1"],
            "time": ["2020-01-01", "2020-01-01", "bad", "", "2020-02-01", ""],
        },
        dtype="string",
    )


def test_analysis_counts_and_does_not_mutate(frame):
    old = frame.copy(deep=True)
    report = analyze(frame, explicit=True)
    assert report["overview"]["rows"] == 6
    assert report["overview"]["observed_pairs"] == 4
    assert report["overview"]["invalid_identifier_rows"] == 1
    assert report["duplicates"]["exact_duplicate_rows"] == 1
    assert report["ratings"]["positive_assumed"] == 4
    assert report["temporal"]["invalid_nonempty"] == 1
    assert_frame_equal(frame, old)
    assert report == analyze(frame, explicit=True)


def test_sparsity_overlap_and_empty(frame):
    result = sparsity(frame)
    assert result["observed_pairs"] == 4
    assert result["possible_pairs"] == 6
    assert result["density"] == pytest.approx(4 / 6)
    assert result["sparsity"] == pytest.approx(2 / 6)
    empty = frame.iloc[0:0]
    assert sparsity(empty)["density"] is None
    assert overlap(empty, empty)["pairs"]["jaccard"] is None
    assert overlap(frame, frame)["pairs"]["jaccard"] == 1


def test_onboarding_uses_distinct_papers_at_boundary(frame):
    results = onboarding(frame, [2, 3], [1])
    assert results[0]["eligible_users"] == 1
    assert results[1]["eligible_users"] == 0
    assert cold_start(frame, [1])[0]["users"] == 1


def test_missing_empty_and_rating_classes(frame):
    data = frame.copy()
    data.loc[0, "user_id"] = pd.NA
    report = analyze(data, explicit=True)
    assert report["missing"]["user_id"]["missing"] == 1
    assert report["missing"]["user_id"]["empty"] == 2
    assert report["missing"]["time"]["empty"] == 2
    assert report["ratings"]["only_negative_users"] == 1


def test_activity_and_popularity_are_event_and_pair_specific(frame):
    result = activity(frame)
    assert result["events"]["max"] == 4
    assert result["unique_papers"]["max"] == 3
    paper = popularity(frame)
    assert paper["events"]["max"] == 3
    assert paper["unique_users"]["max"] == 2
    assert paper["thresholds"][0]["papers_at_most"] == 2
    ratings = analyze(frame, explicit=True)["ratings"]
    assert ratings["per_user_positive_events"]["max"] == 3
    assert ratings["per_user_negative_events"]["median"] == 1


def test_union_and_conditional_overlap(frame):
    left = frame.iloc[:3]
    right = frame.iloc[2:5]
    info = overlap(left, right)
    assert info["pairs"]["shared"] == 1
    assert info["pairs"]["jaccard"] == pytest.approx(1 / 4)
    assert info["pairs"]["shared_over_explicit"] == pytest.approx(1 / 2)
    combined = pd.concat([left, right], ignore_index=True)
    assert sparsity(combined)["observed_pairs"] == 4


def test_conflicting_ratings_distinct_timestamps_and_unknown(frame):
    extra = pd.DataFrame(
        {
            "user_id": ["a", "b"],
            "arxiv_id": ["x", "y"],
            "rating": ["-1", "unexpected"],
            "time": ["2020-03-01", ""],
        },
        dtype="string",
    )
    report = analyze(pd.concat([frame, extra], ignore_index=True), explicit=True)
    assert report["duplicates"]["contradictory_pairs"] == 1
    assert report["duplicates"]["pairs_multiple_times"] == 1
    assert report["ratings"]["unknown"] == 1


def test_onboarding_ignores_unknown_ratings(frame):
    altered = frame.copy()
    altered.loc[3, "rating"] = "unknown"
    assert onboarding(altered, [2], [1])[0]["eligible_users"] == 0
