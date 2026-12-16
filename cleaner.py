"""Reusable data-cleaning and profiling engine for Data Cleaner."""
from __future__ import annotations

import re
from typing import Any

import numpy as np
import pandas as pd


def clean_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """Normalise column labels and make duplicate labels unique."""
    out = df.copy()
    names = []
    seen = {}
    for raw in out.columns:
        name = re.sub(r"_+", "_", re.sub(r"[^0-9a-zA-Z]+", "_", str(raw).strip().lower())).strip("_")
        name = name or "column"
        count = seen.get(name, 0)
        seen[name] = count + 1
        names.append(name if count == 0 else f"{name}_{count + 1}")
    out.columns = names
    return out


def _clean_text(series: pd.Series, text_case: str | None = None) -> pd.Series:
    result = series.map(lambda value: value.strip() if isinstance(value, str) else value)
    result = result.map(lambda value: re.sub(r"\s+", " ", value) if isinstance(value, str) else value)
    if text_case == "lower":
        result = result.map(lambda value: value.lower() if isinstance(value, str) else value)
    elif text_case == "title":
        result = result.map(lambda value: value.title() if isinstance(value, str) else value)
    elif text_case == "upper":
        result = result.map(lambda value: value.upper() if isinstance(value, str) else value)
    return result


def _to_number(series: pd.Series) -> pd.Series:
    text = series.astype("string").str.strip()
    text = text.str.replace(r"[₹$€£,\s]", "", regex=True)
    text = text.str.replace(r"^\((.*)\)$", r"-\1", regex=True)
    return pd.to_numeric(text, errors="coerce")


def _to_date(series: pd.Series) -> pd.Series:
    if pd.api.types.is_datetime64_any_dtype(series):
        return series
    text = series.astype("string").str.strip()
    parsed = pd.to_datetime(text, errors="coerce", dayfirst=True, format="mixed")
    return parsed


def clean_dataset(
    df: pd.DataFrame,
    text_case: str | None = None,
    drop_duplicates: bool = True,
    missing_strategy: str = "keep",
    fill_value: Any = "",
    convert_types: bool = True,
    remove_empty_rows: bool = True,
    outlier_strategy: str = "keep",
) -> tuple[pd.DataFrame, dict]:
    """Clean a dataframe and return (cleaned dataframe, transparent report)."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame")
    out = df.copy()
    changes: list[str] = []
    rows_in, columns_in = out.shape

    original_columns = list(out.columns)
    out = clean_column_names(out)
    if list(out.columns) != original_columns:
        changes.append("Standardised column names and made duplicate names unique.")

    for col in out.select_dtypes(include=["object", "string"]).columns:
        out[col] = _clean_text(out[col], text_case)
    changes.append("Trimmed leading/trailing whitespace and collapsed repeated spaces.")
    if text_case:
        changes.append(f"Converted text values to {text_case} case.")

    duplicate_count = int(out.duplicated().sum())
    if drop_duplicates and duplicate_count:
        out = out.drop_duplicates().reset_index(drop=True)
        changes.append(f"Removed {duplicate_count:,} duplicate rows.")

    if remove_empty_rows:
        empty_count = int(out.isna().all(axis=1).sum())
        if empty_count:
            out = out.dropna(how="all").reset_index(drop=True)
            changes.append(f"Removed {empty_count:,} completely empty rows.")
    else:
        empty_count = 0

    converted_dates, converted_numbers = [], []
    if convert_types:
        for col in out.columns:
            name = str(col).lower()
            if any(token in name for token in ("date", "time")):
                parsed = _to_date(out[col])
                if parsed.notna().sum() and parsed.notna().sum() >= out[col].notna().sum() * 0.6:
                    out[col] = parsed
                    converted_dates.append(col)
            elif pd.api.types.is_object_dtype(out[col]) or pd.api.types.is_string_dtype(out[col]):
                parsed = _to_number(out[col])
                non_missing = int(out[col].notna().sum())
                if non_missing and parsed.notna().sum() >= non_missing * 0.8:
                    out[col] = parsed
                    converted_numbers.append(col)
    if converted_dates:
        changes.append("Detected date/time columns: " + ", ".join(converted_dates) + ".")
    if converted_numbers:
        changes.append("Converted numeric-looking text columns: " + ", ".join(converted_numbers) + ".")

    missing_before = int(out.isna().sum().sum())
    if missing_strategy == "drop_rows":
        out = out.dropna().reset_index(drop=True)
    elif missing_strategy == "drop_columns":
        out = out.dropna(axis=1)
    elif missing_strategy == "fill_value":
        out = out.fillna(fill_value)
    elif missing_strategy == "fill_mean":
        for col in out.select_dtypes(include="number").columns:
            if out[col].isna().any():
                out[col] = out[col].fillna(out[col].mean())
        for col in out.select_dtypes(exclude="number").columns:
            if out[col].isna().any():
                mode = out[col].mode(dropna=True)
                if not mode.empty:
                    out[col] = out[col].fillna(mode.iloc[0])
    elif missing_strategy != "keep":
        raise ValueError(f"Unknown missing strategy: {missing_strategy}")
    if missing_strategy != "keep" and missing_before:
        changes.append(f"Handled {missing_before:,} missing cells using '{missing_strategy}'.")

    outlier_count = 0
    if outlier_strategy in {"clip", "remove"}:
        numeric = out.select_dtypes(include="number").columns
        mask = pd.Series(False, index=out.index)
        for col in numeric:
            q1, q3 = out[col].quantile([0.25, 0.75])
            iqr = q3 - q1
            if pd.isna(iqr) or iqr == 0:
                continue
            low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
            col_mask = (out[col] < low) | (out[col] > high)
            outlier_count += int(col_mask.sum())
            if outlier_strategy == "clip":
                out[col] = out[col].clip(low, high)
            else:
                mask |= col_mask
        if outlier_strategy == "remove" and mask.any():
            out = out.loc[~mask].reset_index(drop=True)
        if outlier_count:
            changes.append(f"{'Clipped' if outlier_strategy == 'clip' else 'Removed rows containing'} {outlier_count:,} IQR outlier values.")

    if not changes:
        changes.append("No cleaning transformations were required.")
    column_summary = pd.DataFrame({
        "column": out.columns.astype(str),
        "type": [str(dtype) for dtype in out.dtypes],
        "missing": out.isna().sum().values,
        "missing_%": (out.isna().mean().values * 100).round(2),
        "unique": out.nunique(dropna=True).values,
    })
    total_cells = max(out.shape[0] * out.shape[1], 1)
    completeness = round((1 - out.isna().sum().sum() / total_cells) * 100, 2)
    report = {
        "rows_in": rows_in, "rows_out": len(out),
        "columns_in": columns_in, "columns_out": out.shape[1],
        "duplicates_found": duplicate_count,
        "duplicates_removed": duplicate_count if drop_duplicates else 0,
        "empty_rows_removed": empty_count,
        "missing_before": missing_before,
        "missing_after": int(out.isna().sum().sum()),
        "outlier_values": outlier_count,
        "quality_score": completeness,
        "changes": changes,
        "column_summary": column_summary,
    }
    return out, report


def profile_dataset(df: pd.DataFrame) -> dict:
    """Return useful profiling information using pandas-version-safe operations."""
    numeric = df.select_dtypes(include="number")

    # Build these tables explicitly rather than relying on reset_index(names=...),
    # which can behave differently across pandas versions.
    missing_series = df.isna().sum()
    missing_rows = [
        [str(column), int(count)]
        for column, count in missing_series.items()
    ]
    missing_by_column = pd.DataFrame(
        missing_rows,
        columns=["column", "missing"],
    )

    if numeric.empty:
        numeric_summary = pd.DataFrame()
    else:
        numeric_summary = numeric.describe().T
        numeric_summary.index.name = "column"
        numeric_summary = numeric_summary.reset_index()
        numeric_summary["column"] = numeric_summary["column"].astype(str)

    return {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "memory_mb": round(float(df.memory_usage(deep=True).sum()) / (1024 ** 2), 3),
        "missing_cells": int(missing_series.sum()),
        "duplicate_rows": int(df.duplicated().sum()),
        "numeric_summary": numeric_summary,
        "missing_by_column": missing_by_column,
    }
