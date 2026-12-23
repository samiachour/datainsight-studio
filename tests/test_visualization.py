import pandas as pd

from modules.visualization import build_chart, build_seaborn_chart


def test_build_chart_aggregates_without_modifying_input():
    df = pd.DataFrame(
        {
            "category": ["A", "A", "B"],
            "value": [2, 4, 8],
        }
    )
    original = df.copy(deep=True)

    fig = build_chart(
        df,
        chart_type="Bar",
        x="category",
        y="value",
        color=None,
        aggregation="Average",
        title="",
    )

    pd.testing.assert_frame_equal(df, original)
    assert list(fig.data[0].y) == [3, 8]
    assert fig.layout.title.text == "Bar"


def test_build_seaborn_chart_creates_bar_chart_without_modifying_input():
    df = pd.DataFrame(
        {
            "category": ["A", "A", "B"],
            "value": [2, 4, 8],
        }
    )
    original = df.copy(deep=True)

    fig = build_seaborn_chart(
        df,
        chart_type="Bar",
        x="category",
        y="value",
        color=None,
        aggregation="Average",
        title="",
    )

    pd.testing.assert_frame_equal(df, original)
    assert fig.axes[0].get_title() == "Bar"
