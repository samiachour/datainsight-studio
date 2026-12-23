import csv
import io
from pathlib import Path
from typing import BinaryIO, Literal

import pandas as pd


CsvEncoding = Literal["utf-8-sig", "utf-8", "latin-1", "cp1252"]


def detect_csv_separator(sample: str) -> str:
    """Detect the most likely delimiter from a CSV sample."""
    candidates = [",", ";", "\t", "|"]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters="".join(candidates))
        return dialect.delimiter
    except csv.Error:
        counts = {delimiter: sample.count(delimiter) for delimiter in candidates}
        return max(counts, key=counts.get)


def detect_csv_encoding(data: bytes) -> CsvEncoding:
    for encoding in ("utf-8-sig", "utf-8", "latin-1", "cp1252"):
        try:
            data.decode(encoding)
            return encoding
        except UnicodeDecodeError:
            continue
    return "cp1252"


def load_csv(uploaded_file: BinaryIO) -> tuple[pd.DataFrame, dict[str, str]]:
    data = uploaded_file.getvalue()
    encoding = detect_csv_encoding(data)
    sample = data[:65536].decode(encoding, errors="replace")
    separator = detect_csv_separator(sample)
    df = pd.read_csv(io.BytesIO(data), sep=separator, encoding=encoding)
    return df, {"encoding": encoding, "separator": separator}


def load_excel(uploaded_file: BinaryIO, sheet_name: str | int = 0) -> pd.DataFrame:
    return pd.read_excel(uploaded_file, sheet_name=sheet_name)


def excel_sheets(uploaded_file: BinaryIO) -> list[str]:
    return pd.ExcelFile(uploaded_file).sheet_names


def infer_types(df: pd.DataFrame) -> dict[str, str]:
    types: dict[str, str] = {}
    for column in df.columns:
        dtype = df[column].dtype
        if pd.api.types.is_numeric_dtype(dtype):
            types[str(column)] = "numeric"
        elif pd.api.types.is_datetime64_any_dtype(dtype):
            types[str(column)] = "datetime"
        elif pd.api.types.is_bool_dtype(dtype):
            types[str(column)] = "boolean"
        else:
            types[str(column)] = "categorical"
    return types

