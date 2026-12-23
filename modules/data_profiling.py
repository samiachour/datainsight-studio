import numpy as np
import pandas as pd


def quality_report(df: pd.DataFrame) -> dict[str, float | int]:
    total_cells = df.size
    missing = int(df.isna().sum().sum())
    duplicate_count = int(df.duplicated().sum())
    numeric_columns = int(len(df.select_dtypes(include=[np.number]).columns))
    categorical_columns = int(len(df.select_dtypes(exclude=[np.number, "datetime"]).columns))
    missing_pct = (missing / total_cells * 100) if total_cells else 0.0
    quality = max(0.0, 100.0 - missing_pct - (duplicate_count / len(df) * 100 if len(df) else 0))
    return {
        "rows": len(df),
        "columns": len(df.columns),
        "missing": missing,
        "missing_pct": missing_pct,
        "duplicates": duplicate_count,
        "numeric_columns": numeric_columns,
        "categorical_columns": categorical_columns,
        "empty_columns": int(df.columns[df.isna().all()].size),
        "quality_score": quality,
    }


def missing_table(df: pd.DataFrame) -> pd.DataFrame:
    missing = df.isna().sum()
    return pd.DataFrame({
        "Column": missing.index,
        "Missing": missing.values,
        "Percent": (missing.values / len(df) * 100 if len(df) else 0),
    }).query("Missing > 0").sort_values("Percent", ascending=False)


def outlier_mask(series: pd.Series, method: str = "IQR", threshold: float = 1.5) -> pd.Series:
    values = pd.to_numeric(series, errors="coerce")
    if method == "Z-score":
        std = values.std(ddof=0)
        if not std or np.isnan(std):
            return pd.Series(False, index=series.index)
        zscores = (values - values.mean()) / std
        return zscores.abs() > threshold
    q1 = values.quantile(0.25)
    q3 = values.quantile(0.75)
    iqr = q3 - q1
    return (values < q1 - threshold * iqr) | (values > q3 + threshold * iqr)
