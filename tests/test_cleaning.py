import pandas as pd

from modules.data_cleaning import drop_missing_rows, fill_missing, remove_duplicates


def test_drop_missing_rows():
    df = pd.DataFrame({"a": [1, None, 3], "b": ["x", "y", "z"]})
    result, report = drop_missing_rows(df)
    assert len(result) == 2
    assert report["affected"] == 1


def test_fill_missing_mean():
    df = pd.DataFrame({"a": [10.0, None, 30.0]})
    result, report = fill_missing(df, "a", "Mean")
    assert result["a"].iloc[1] == 20.0
    assert report["affected"] == 1


def test_remove_duplicates():
    df = pd.DataFrame({"a": [1, 1, 2], "b": ["x", "x", "y"]})
    result, report = remove_duplicates(df)
    assert len(result) == 2
    assert report["affected"] == 1
