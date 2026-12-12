import pandas as pd
from pandas.testing import assert_frame_equal

from research_model.preprocessing.timestamps import preprocess_timestamps


def test_mixed_time_formats_missing_invalid_and_raw_preservation():
    frame = pd.DataFrame(
        {"time": ["2022-01-01 10:00:00", "2022-01-01T11:00:00+01:00", "", None, "invalid"]},
        dtype="string",
    )
    before = frame.copy(deep=True)
    result, stats = preprocess_timestamps(frame)
    assert_frame_equal(frame, before)
    assert result.time.equals(frame.time)
    assert result.timestamp_utc.iloc[0] == result.timestamp_utc.iloc[1]
    assert str(result.timestamp_utc.dtype) == "datetime64[ns, UTC]"
    assert stats == {"parsed": 2, "missing": 2, "invalid_nonempty": 1}
