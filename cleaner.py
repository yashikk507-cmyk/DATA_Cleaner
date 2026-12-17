"""DataPilot's deterministic data intelligence and cleaning engine."""
from __future__ import annotations
import re
from typing import Any
import numpy as np
import pandas as pd


def clean_column_names(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    seen, names = {}, []
    for raw in out.columns:
        base = re.sub(r"_+", "_", re.sub(r"[^0-9a-zA-Z]+", "_", str(raw).strip().lower())).strip("_") or "column"
        n = seen.get(base, 0)
        seen[base] = n + 1
        names.append(base if n == 0 else f"{base}_{n+1}")
    out.columns = names
    return out


def _clean_text(s: pd.Series, case: str | None = None) -> pd.Series:
    x = s.map(lambda v: re.sub(r"\s+", " ", v.strip()) if isinstance(v, str) else v)
    if case == "lower":
        return x.map(lambda v: v.lower() if isinstance(v, str) else v)
    if case == "title":
        return x.map(lambda v: v.title() if isinstance(v, str) else v)
    if case == "upper":
        return x.map(lambda v: v.upper() if isinstance(v, str) else v)
    return x


def _numeric(s: pd.Series) -> pd.Series:
    x = s.astype("string").str.strip()
    x = x.str.replace(r"[₹$€£,\s]", "", regex=True).str.replace(r"^\((.*)\)$", r"-\1", regex=True)
    return pd.to_numeric(x, errors="coerce")


def profile_dataset(df: pd.DataFrame) -> dict:
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")
    missing = df.isna().sum()
    missing_table = pd.DataFrame(
        [[str(k), int(v), round(float(v) / max(len(df), 1) * 100, 2)] for k, v in missing.items()],
        columns=["column", "missing", "missing_pct"],
    )
    numeric = df.select_dtypes(include="number").copy()
    # Profile numeric-looking text (including currency strings) as numeric too.
    for col in df.select_dtypes(include=["object", "string"]).columns:
        parsed = _numeric(df[col])
        valid = int(df[col].notna().sum())
        if valid and int(parsed.notna().sum()) >= 0.8 * valid:
            numeric[col] = parsed
    numeric_summary = numeric.describe().T.copy() if numeric.shape[1] > 0 else pd.DataFrame()
    if numeric_summary.shape[0] > 0:
        numeric_summary.index.name = "column"
        numeric_summary = numeric_summary.reset_index()
        numeric_summary["column"] = numeric_summary["column"].astype(str)
    else:
        numeric_summary = pd.DataFrame()
    duplicates = int(df.duplicated().sum())
    constant = [str(c) for c in df.columns if df[c].nunique(dropna=False) <= 1]
    unique_rows = []
    for c in df.columns:
        s = df[c]
        unique_rows.append({
            "column": str(c), "dtype": str(s.dtype),
            "non_null": int(s.notna().sum()), "missing": int(s.isna().sum()),
            "missing_%": round(float(s.isna().mean() * 100), 2),
            "unique": int(s.nunique(dropna=True)),
            "unique_%": round(float(s.nunique(dropna=True) / max(s.notna().sum(), 1) * 100), 2),
            "sample": ", ".join(map(str, s.dropna().astype(str).head(3).tolist()))[:100],
        })
    outlier_rows = []
    for c in numeric.columns:
        s = numeric[c].dropna()
        if len(s) < 4:
            continue
        q1, q3 = s.quantile([.25, .75])
        iqr = q3 - q1
        if pd.isna(iqr) or iqr == 0:
            count = 0
        else:
            count = int(((s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)).sum())
        outlier_rows.append({"column": str(c), "outliers": count, "outlier_%": round(count / max(len(s), 1) * 100, 2)})
    total = max(int(df.size), 1)
    completeness = round((1 - int(missing.sum()) / total) * 100, 2)
    return {
        "rows": int(df.shape[0]), "columns": int(df.shape[1]),
        "memory_mb": round(float(df.memory_usage(deep=True).sum()) / 1048576, 3),
        "missing_cells": int(missing.sum()), "duplicate_rows": duplicates,
        "completeness": completeness, "missing_by_column": missing_table,
        "numeric_summary": numeric_summary, "column_profile": pd.DataFrame(unique_rows),
        "outlier_summary": pd.DataFrame(outlier_rows), "constant_columns": constant,
    }


def clean_dataset(
    df: pd.DataFrame, text_case: str | None = None, drop_duplicates: bool = True,
    missing_strategy: str = "keep", fill_value: Any = "Unknown",
    convert_types: bool = True, remove_empty_rows: bool = True,
    outlier_strategy: str = "keep",
) -> tuple[pd.DataFrame, dict]:
    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame")
    out = clean_column_names(df)
    changes = []
    if list(out.columns) != list(df.columns):
        changes.append("Standardised column names and made duplicate names unique.")
    for col in out.select_dtypes(include=["object", "string"]).columns:
        out[col] = _clean_text(out[col], text_case)
    changes.append("Trimmed whitespace and normalised repeated spaces.")
    if text_case:
        changes.append(f"Applied {text_case} text casing.")
    duplicate_count = int(out.duplicated().sum())
    if drop_duplicates and duplicate_count:
        out = out.drop_duplicates().reset_index(drop=True)
        changes.append(f"Removed {duplicate_count} duplicate rows.")
    empty_count = int(out.isna().all(axis=1).sum()) if remove_empty_rows else 0
    if empty_count:
        out = out.dropna(how="all").reset_index(drop=True)
        changes.append(f"Removed {empty_count} fully empty rows.")
    converted = []
    if convert_types:
        for col in out.select_dtypes(include=["object", "string"]).columns:
            name = str(col).lower()
            if any(k in name for k in ("amount", "price", "cost", "revenue", "sales", "salary", "score", "quantity", "count", "age", "total", "profit", "income", "balance")):
                candidate = _numeric(out[col])
                valid = int(out[col].notna().sum())
                if valid and int(candidate.notna().sum()) >= .8 * valid:
                    out[col] = candidate
                    converted.append(str(col))
    if converted:
        changes.append("Converted numeric-like text: " + ", ".join(converted) + ".")
    missing_before = int(out.isna().sum().sum())
    if missing_strategy == "fill_mean":
        # Infer numeric-looking text before imputing so columns such as "score"\n        # use a mean rather than an arbitrary categorical mode.
        for col in out.select_dtypes(include=["object", "string"]).columns:
            candidate = _numeric(out[col])
            valid = int(out[col].notna().sum())
            if valid and int(candidate.notna().sum()) >= 0.8 * valid:
                out[col] = candidate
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
        changes.append(f"Handled {missing_before} missing cells using {missing_strategy}.")
    outlier_count = 0
    if outlier_strategy in ("clip", "remove"):
        row_mask = pd.Series(False, index=out.index)
        for col in out.select_dtypes(include="number").columns:
            s = out[col].dropna()
            if len(s) < 4:
                continue
            q1, q3 = s.quantile([.25, .75])
            iqr = q3 - q1
            if pd.isna(iqr) or iqr == 0:
                continue
            low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
            mask = (out[col] < low) | (out[col] > high)
            outlier_count += int(mask.sum())
            if outlier_strategy == "clip":
                out[col] = out[col].clip(low, high)
            else:
                row_mask |= mask.fillna(False)
        if outlier_strategy == "remove" and row_mask.any():
            out = out.loc[~row_mask].reset_index(drop=True)
        if outlier_count:
            changes.append(f"{'Clipped' if outlier_strategy == 'clip' else 'Removed rows containing'} {outlier_count} IQR outlier values.")
    if not changes:
        changes.append("No transformations were needed.")
    col_summary = profile_dataset(out)["column_profile"]
    quality = profile_dataset(out)["completeness"]
    report = {
        "rows_in": int(len(df)), "rows_out": int(len(out)),
        "columns_in": int(df.shape[1]), "columns_out": int(out.shape[1]),
        "duplicates_found": duplicate_count, "duplicates_removed": duplicate_count if drop_duplicates else 0,
        "empty_rows_removed": empty_count, "missing_before": missing_before,
        "missing_after": int(out.isna().sum().sum()), "outlier_values": outlier_count,
        "quality_score": quality, "changes": changes, "column_summary": col_summary,
    }
    return out, report


def answer_question(df: pd.DataFrame, question: str) -> str:
    """Answer a safe, useful subset of natural-language dataset questions locally."""
    q = question.lower().strip()
    if not q:
        return "Ask me about row counts, missing values, duplicates, columns, averages, totals, highest/lowest values, or category counts."
    # Include numeric-looking text fields (e.g. "₹1,200") in analysis.
    numeric = list(df.select_dtypes(include="number").columns)
    numeric_data = {col: pd.to_numeric(df[col], errors="coerce") for col in numeric}
    for col in df.columns:
        if col in numeric_data:
            continue
        # Pandas 3.x may infer plain text columns as StringDtype (shown as
        # "str"), not "object" or "string". Try parsing every non-numeric
        # column; dates/categories naturally fail the 80% numeric threshold.
        parsed = _numeric(df[col])
        valid = int(df[col].notna().sum())
        if valid and int(parsed.notna().sum()) >= 0.8 * valid:
            numeric.append(col)
            numeric_data[col] = parsed

    def choose_numeric_column():
        # Match explicit names first, then common business synonyms.
        named = [col for col in numeric if str(col).lower() in q]
        if named:
            return named[0]
        aliases = {
            "revenue": ("revenue", "amount", "sales", "income", "total"),
            "sales": ("sales", "revenue", "amount"),
            "amount": ("amount", "revenue", "sales"),
            "profit": ("profit", "earning", "income"),
            "income": ("income", "revenue", "salary"),
            "price": ("price", "amount", "cost"),
        }
        for term, candidates in aliases.items():
            if term in q:
                for col in numeric:
                    if any(candidate in str(col).lower() for candidate in candidates):
                        return col
        return numeric[0] if len(numeric) == 1 else None
    if any(w in q for w in ("how many rows", "row count", "number of rows", "records")):
        return f"Your dataset contains **{len(df):,} rows** and **{df.shape[1]:,} columns**."
    if any(w in q for w in ("how many columns", "column count", "number of columns")):
        return f"Your dataset has **{df.shape[1]:,} columns**: " + ", ".join(map(str, df.columns))
    if "duplicate" in q:
        return f"I found **{int(df.duplicated().sum()):,} exact duplicate rows**."
    if any(w in q for w in ("missing", "null", "blank", "empty")):
        m = df.isna().sum().sort_values(ascending=False)
        m = m[m > 0]
        if m.empty:
            return "Great news: no missing cells were detected."
        return "Missing values by column:\n" + "\n".join(f"- **{k}**: {int(v):,} ({v/max(len(df),1)*100:.1f}%)" for k, v in m.items())
    if any(w in q for w in ("average", "mean", "avg", "median", "total", "sum")):
        col = choose_numeric_column()
        metric = "median" if "median" in q else ("total" if any(w in q for w in ("total", "sum")) else "average")
        if col is None and metric == "average":
            if not numeric:
                return "This dataset has no numeric columns to analyse."
            results = []
            for name in numeric[:20]:
                values = numeric_data[name].dropna()
                if not values.empty:
                    results.append(f"- **{name}**: {values.mean():,.3f}")
            if not results:
                return "The numeric columns do not contain values to average."
            return "Average of each numeric column:\n" + "\n".join(results)
        if col is None:
            return "Which numeric column should I analyse? Available columns: " + ", ".join(map(str, numeric[:20]))
        s = numeric_data[col].dropna()
        if s.empty:
            return f"Column {col} has no numeric values to analyse."
        if metric == "median":
            return f"The median of **{col}** is **{s.median():,.3f}**."
        if metric == "total":
            return f"The total of **{col}** is **{s.sum():,.3f}**."
        return f"The average of **{col}** is **{s.mean():,.3f}**."
    if any(w in q for w in ("highest", "maximum", "max", "largest", "top")):
        col = choose_numeric_column()
        if col is None:
            return "Tell me which numeric column to rank. Available: " + ", ".join(map(str, numeric[:20]))
        values = numeric_data[col]
        valid_positions = values.notna().to_numpy().nonzero()[0]
        if len(valid_positions) == 0:
            return f"Column {col} has no numeric values to analyse."
        position = int(valid_positions[int(values.iloc[valid_positions].to_numpy().argmax())])
        highest = float(values.iloc[position])
        details = []
        for detail_col, detail_value in df.iloc[position].items():
            if detail_col == col or pd.isna(detail_value):
                continue
            label = str(detail_col).replace("_", " ").strip().title()
            details.append(f"**{label}:** {str(detail_value).strip()}")
            if len(details) == 4:
                break
        result = f"Highest **{col}** is **{highest:,.2f}**."
        if details:
            result += "\\n**Record details:** " + " · ".join(details)
        return result
    if any(w in q for w in ("lowest", "minimum", "min", "smallest")):
        col = choose_numeric_column()
        if col is None:
            return "Tell me which numeric column to inspect. Available: " + ", ".join(map(str, numeric[:20]))
        values = numeric_data[col]
        valid_positions = values.notna().to_numpy().nonzero()[0]
        if len(valid_positions) == 0:
            return f"Column {col} has no numeric values to analyse."
        position = int(valid_positions[int(values.iloc[valid_positions].to_numpy().argmin())])
        lowest = float(values.iloc[position])
        details = []
        for detail_col, detail_value in df.iloc[position].items():
            if detail_col == col or pd.isna(detail_value):
                continue
            label = str(detail_col).replace("_", " ").strip().title()
            details.append(f"**{label}:** {str(detail_value).strip()}")
            if len(details) == 4:
                break
        result = f"Lowest **{col}** is **{lowest:,.2f}**."
        if details:
            result += "\\n**Record details:** " + " · ".join(details)
        return result
    if "unique" in q or "distinct" in q:
        return "\n".join(f"- **{c}**: {df[c].nunique(dropna=True):,} unique values" for c in df.columns)
    if "correlation" in q or "correlate" in q:
        if len(numeric) < 2:
            return "At least two numeric columns are needed for correlation analysis."
        corr = pd.DataFrame(numeric_data).corr().abs()
        pairs = [(corr.iloc[i,j], corr.index[i], corr.columns[j]) for i in range(len(numeric)) for j in range(i+1,len(numeric))]
        pairs.sort(reverse=True)
        if not pairs:
            return "No numeric column pairs could be compared."
        val, a, b = pairs[0]
        return f"Strongest absolute correlation: **{a}** and **{b}** (r = {val:.3f}). Correlation does not prove causation."
    return "I can answer questions about row/column counts, missing values, duplicates, unique values, averages, totals, highest/lowest values and correlations. Try: “What is the average sales?”"
