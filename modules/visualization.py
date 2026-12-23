from typing import TYPE_CHECKING

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

if TYPE_CHECKING:
    from matplotlib.figure import Figure


AGGREGATION_MAP = {
    "Count": "count",
    "Sum": "sum",
    "Average": "mean",
    "Min": "min",
    "Max": "max",
}


def _prepare_plot_data(
    df: pd.DataFrame,
    x: str | None,
    y: str | None,
    color: str | None,
    aggregation: str,
) -> pd.DataFrame:
    if y and aggregation != "Count" and y in df.columns:
        group_columns = [column for column in (x, color) if column]
        if group_columns:
            return (
                df.groupby(group_columns, dropna=False)[y]
                .agg(AGGREGATION_MAP[aggregation])
                .reset_index()
            )
    return df


def build_chart(
    df: pd.DataFrame,
    chart_type: str,
    x: str | None,
    y: str | None,
    color: str | None,
    aggregation: str,
    title: str,
) -> go.Figure:
    plot_df = _prepare_plot_data(df, x, y, color, aggregation)

    if chart_type == "Bar":
        fig = px.bar(plot_df, x=x, y=y, color=color)
    elif chart_type == "Line":
        fig = px.line(plot_df, x=x, y=y, color=color, markers=True)
    elif chart_type == "Pie":
        fig = px.pie(plot_df, names=x, values=y, color=color)
    elif chart_type == "Donut":
        fig = px.pie(plot_df, names=x, values=y, hole=0.45, color=color)
    elif chart_type == "Histogram":
        fig = px.histogram(plot_df, x=x, color=color)
    elif chart_type == "Scatter":
        fig = px.scatter(plot_df, x=x, y=y, color=color)
    elif chart_type == "Box":
        fig = px.box(plot_df, x=x, y=y, color=color)
    elif chart_type == "Violin":
        fig = px.violin(plot_df, x=x, y=y, color=color, box=True)
    elif chart_type == "Heatmap":
        numeric = plot_df.select_dtypes(include="number")
        fig = px.imshow(numeric.corr(), text_auto=".2f", aspect="auto", color_continuous_scale="RdBu_r")
    elif chart_type == "Area":
        fig = px.area(plot_df, x=x, y=y, color=color)
    else:
        fig = px.treemap(plot_df, path=[x] if x else None, values=y, color=color)
    fig.update_layout(title=title or chart_type, template="plotly_white")
    return fig


def build_seaborn_chart(
    df: pd.DataFrame,
    chart_type: str,
    x: str | None,
    y: str | None,
    color: str | None,
    aggregation: str,
    title: str,
) -> "Figure":
    import matplotlib.pyplot as plt
    import seaborn as sns

    plot_df = _prepare_plot_data(df, x, y, color, aggregation)
    fig, ax = plt.subplots()
    aggregation_functions = {
        "Count": len,
        "Sum": np.sum,
        "Average": np.mean,
        "Min": np.min,
        "Max": np.max,
    }

    if chart_type == "Heatmap":
        numeric = plot_df.select_dtypes(include="number")
        if len(numeric.columns) < 2:
            ax.text(0.5, 0.5, "Au moins deux variables numériques sont nécessaires.", ha="center", va="center")
            ax.set_axis_off()
        else:
            sns.heatmap(numeric.corr(), annot=True, fmt=".2f", cmap="RdBu_r", ax=ax)
    elif chart_type == "Bar":
        if y:
            sns.barplot(
                data=plot_df,
                x=x,
                y=y,
                hue=color,
                estimator=aggregation_functions[aggregation],
                ax=ax,
            )
        else:
            sns.countplot(data=plot_df, x=x, hue=color, ax=ax)
    elif chart_type == "Line":
        sns.lineplot(
            data=plot_df,
            x=x,
            y=y,
            hue=color,
            estimator=None if aggregation == "Count" else aggregation_functions[aggregation],
            marker="o",
            ax=ax,
        )
    elif chart_type == "Histogram":
        sns.histplot(data=plot_df, x=x, hue=color, ax=ax)
    elif chart_type == "Scatter":
        sns.scatterplot(data=plot_df, x=x, y=y, hue=color, ax=ax)
    elif chart_type == "Box":
        sns.boxplot(data=plot_df, x=x, y=y, hue=color, ax=ax)
    elif chart_type == "Violin":
        sns.violinplot(data=plot_df, x=x, y=y, hue=color, ax=ax)

    ax.set_title(title or chart_type)
    fig.tight_layout()
    return fig
