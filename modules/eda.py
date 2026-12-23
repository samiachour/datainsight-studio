import pandas as pd


def descriptive_statistics(df: pd.DataFrame) -> pd.DataFrame:
    numeric = df.select_dtypes(include="number")
    if numeric.empty:
        return pd.DataFrame()
    result = numeric.describe().T
    result["variance"] = numeric.var()
    result["missing"] = numeric.isna().sum()
    return result


def categorical_profile(df: pd.DataFrame) -> pd.DataFrame:
    categorical = df.select_dtypes(exclude="number")
    rows = []
    for column in categorical.columns:
        series = categorical[column]
        rows.append({
            "Column": column,
            "Distinct": int(series.nunique(dropna=True)),
            "Missing": int(series.isna().sum()),
            "Most frequent": str(series.mode(dropna=True).iloc[0]) if not series.mode(dropna=True).empty else "",
        })
    return pd.DataFrame(rows)
