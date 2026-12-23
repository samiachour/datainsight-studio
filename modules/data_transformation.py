import pandas as pd


def convert_column(df: pd.DataFrame, column: str, target: str) -> pd.DataFrame:
    result = df.copy()
    if target == "Numeric":
        result[column] = pd.to_numeric(result[column], errors="coerce")
    elif target == "Datetime":
        result[column] = pd.to_datetime(result[column], errors="coerce")
    elif target == "Boolean":
        result[column] = result[column].astype(str).str.lower().map({"true": True, "1": True, "yes": True, "false": False, "0": False, "no": False})
    elif target == "String":
        result[column] = result[column].astype("string")
    elif target == "Category":
        result[column] = result[column].astype("category")
    return result


def clean_text(df: pd.DataFrame, columns: list[str], trim: bool = True, case: str = "Conserver") -> pd.DataFrame:
    result = df.copy()
    for column in columns:
        values = result[column].astype("string")
        if trim:
            values = values.str.strip()
        if case == "Majuscules":
            values = values.str.upper()
        elif case == "Minuscules":
            values = values.str.lower()
        elif case == "Titre":
            values = values.str.title()
        result[column] = values
    return result

