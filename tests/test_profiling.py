import pandas as pd

from modules.data_profiling import quality_report


def test_quality_report():
    df = pd.DataFrame({"a": [1, None], "b": ["x", "y"]})
    report = quality_report(df)
    assert report["rows"] == 2
    assert report["columns"] == 2
    assert report["missing"] == 1
