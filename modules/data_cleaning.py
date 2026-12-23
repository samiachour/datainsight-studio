from typing import Any

import pandas as pd

from modules.data_profiling import outlier_mask


def remove_empty_rows(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    before = len(df)
    result = df.dropna(how="all")
    return result, {"operation": "Remove empty rows", "affected": before - len(result)}


def drop_missing_rows(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    before = len(df)
    result = df.dropna()
    return result, {"operation": "Drop missing rows", "affected": before - len(result)}


def drop_missing_columns(df: pd.DataFrame, threshold: float) -> tuple[pd.DataFrame, dict[str, Any]]:
    ratio = df.isna().mean()
    columns = ratio[ratio > threshold / 100].index.tolist()
    result = df.drop(columns=columns)
    return result, {"operation": "Drop sparse columns", "column": ", ".join(map(str, columns)), "affected": len(columns)}


def fill_missing(df: pd.DataFrame, column: str, method: str, custom: str = "") -> tuple[pd.DataFrame, dict[str, Any]]:
    result = df.copy()
    before = int(result[column].isna().sum())
    if not before:
        return result, {"operation": "Fill missing", "column": column, "affected": 0}
    if method == "Mean":
        value = pd.to_numeric(result[column], errors="coerce").mean()
    elif method == "Median":
        value = pd.to_numeric(result[column], errors="coerce").median()
    elif method == "Mode":
        modes = result[column].mode(dropna=True)
        value = modes.iloc[0] if not modes.empty else custom
    else:
        value = custom
    result[column] = result[column].fillna(value)
    return result, {"operation": "Fill missing", "column": column, "parameters": method, "affected": before}


def remove_duplicates(df: pd.DataFrame, columns: list[str] | None = None) -> tuple[pd.DataFrame, dict[str, Any]]:
    before = len(df)
    result = df.drop_duplicates(subset=columns or None)
    return result, {"operation": "Remove duplicates", "column": ", ".join(columns or []), "affected": before - len(result)}


def handle_outliers(df: pd.DataFrame, column: str, method: str, action: str, threshold: float) -> tuple[pd.DataFrame, dict[str, Any]]:
    result = df.copy()
    mask = outlier_mask(result[column], method, threshold)
    affected = int(mask.sum())
    if action == "Supprimer":
        result = result.loc[~mask]
    elif action == "Plafonner":
        values = pd.to_numeric(result[column], errors="coerce")
        q1, q3 = values.quantile(0.25), values.quantile(0.75)
        iqr = q3 - q1
        lower, upper = q1 - threshold * iqr, q3 + threshold * iqr
        if method == "Z-score":
            std = values.std(ddof=0)
            lower, upper = values.mean() - threshold * std, values.mean() + threshold * std
        result[column] = values.clip(lower=lower, upper=upper)
    return result, {"operation": "Handle outliers", "column": column, "parameters": f"{method}/{action}", "affected": affected}

