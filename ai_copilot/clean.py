"""Clean messy spreadsheets with pandas.

`clean_dataframe` runs a set of safe, common cleaning steps and returns BOTH
the cleaned table and a plain-English report of what changed, so the app can
show the user exactly what happened.

Each step can be turned on or off through the `options` dictionary, which the
Streamlit app wires up to checkboxes.
"""

from __future__ import annotations

import re

import pandas as pd

DEFAULT_OPTIONS = {
    "standardize_columns": True,    # tidy column names -> snake_case
    "strip_whitespace": True,       # trim spaces in text cells
    "standardize_categories": True, # title-case category values (region/status)
    "drop_empty": True,             # drop fully empty rows and columns
    "drop_duplicates": True,        # remove duplicate rows
    "fix_numbers": True,            # convert number-like text to numbers
    "fill_missing": False,          # fill blanks ("" / "mean") - off by default
    "fill_strategy": "blank",       # "blank" or "mean"
}

# Column-name hints (matched after snake_case) for "category" columns whose
# text values should be standardized to a consistent Title Case, so values
# like "north"/"North" and "paid"/"Paid" group together in the dashboard.
CATEGORY_HINTS = (
    "region", "status", "state", "stage", "category", "type", "segment",
    "department", "area", "location", "market", "zone", "territory",
    "country", "city", "priority", "tier", "level", "group",
)


def _is_category_column(name: str) -> bool:
    name = str(name).lower()
    return any(hint in name for hint in CATEGORY_HINTS)


def _title_case(value):
    """Trim, collapse inner spaces, and Title Case a string; leave others as-is."""
    if isinstance(value, str):
        cleaned = " ".join(value.split())   # trim + collapse internal spaces
        return cleaned.title() if cleaned else cleaned
    return value


def _snake_case(name: str) -> str:
    name = str(name).strip()
    name = re.sub(r"[^\w\s]", "", name)          # drop punctuation
    name = re.sub(r"\s+", "_", name)             # spaces -> underscore
    name = re.sub(r"_+", "_", name)              # collapse repeats
    return name.lower().strip("_") or "column"


def clean_dataframe(df: pd.DataFrame, options: dict | None = None):
    """Return (cleaned_df, report) where report is a list of strings."""
    opts = {**DEFAULT_OPTIONS, **(options or {})}
    out = df.copy()
    report: list[str] = []

    start_rows, start_cols = out.shape

    if opts["standardize_columns"]:
        new_cols = [_snake_case(c) for c in out.columns]
        # de-duplicate any names that collide after cleaning
        seen: dict[str, int] = {}
        unique_cols = []
        for col in new_cols:
            if col in seen:
                seen[col] += 1
                unique_cols.append(f"{col}_{seen[col]}")
            else:
                seen[col] = 0
                unique_cols.append(col)
        out.columns = unique_cols
        report.append("Standardized column names to snake_case.")

    if opts["strip_whitespace"]:
        text_cols = out.select_dtypes(include="object").columns
        for col in text_cols:
            out[col] = out[col].map(
                lambda v: v.strip() if isinstance(v, str) else v
            )
        if len(text_cols):
            report.append(f"Trimmed whitespace in {len(text_cols)} text column(s).")

    if opts["standardize_categories"]:
        # Title-case values in category columns (region, status, ...) so that
        # "north"/"North" and "paid"/"Paid" become a single consistent value.
        # Runs before de-duplication so case-only duplicates also collapse.
        changed = []
        for col in out.select_dtypes(include="object").columns:
            if _is_category_column(col):
                out[col] = out[col].map(_title_case)
                changed.append(col)
        if changed:
            report.append("Standardized text values in: " + ", ".join(changed) + ".")

    if opts["drop_empty"]:
        before = out.shape
        out = out.dropna(axis=1, how="all")   # empty columns
        out = out.dropna(axis=0, how="all")   # empty rows
        removed_cols = before[1] - out.shape[1]
        removed_rows = before[0] - out.shape[0]
        if removed_rows or removed_cols:
            report.append(
                f"Removed {removed_rows} empty row(s) and {removed_cols} empty column(s)."
            )

    if opts["drop_duplicates"]:
        before = len(out)
        out = out.drop_duplicates().reset_index(drop=True)
        removed = before - len(out)
        if removed:
            report.append(f"Removed {removed} duplicate row(s).")

    if opts["fix_numbers"]:
        converted = []
        for col in out.select_dtypes(include="object").columns:
            cleaned = (
                out[col]
                .astype(str)
                .str.replace(",", "", regex=False)
                .str.replace("$", "", regex=False)
                .str.strip()
            )
            numeric = pd.to_numeric(cleaned, errors="coerce")
            # Only convert if most non-empty values look numeric.
            non_empty = cleaned.replace({"": None, "nan": None}).notna().sum()
            if non_empty and numeric.notna().sum() >= 0.8 * non_empty:
                out[col] = numeric
                converted.append(col)
        if converted:
            report.append("Converted to numbers: " + ", ".join(converted) + ".")

    if opts["fill_missing"]:
        missing_before = int(out.isna().sum().sum())
        if opts["fill_strategy"] == "mean":
            for col in out.select_dtypes(include="number").columns:
                out[col] = out[col].fillna(out[col].mean())
            for col in out.select_dtypes(include="object").columns:
                out[col] = out[col].fillna("")
            report.append("Filled missing numbers with the column average.")
        else:
            out = out.fillna("")
            report.append("Filled missing values with blanks.")
        missing_after = int(out.isna().sum().sum())
        report.append(f"Missing cells: {missing_before} -> {missing_after}.")

    if not report:
        report.append("No changes were needed - the data already looked clean.")

    report.insert(
        0,
        f"Input: {start_rows} rows x {start_cols} cols  ->  "
        f"Output: {out.shape[0]} rows x {out.shape[1]} cols.",
    )
    return out, report


def quick_profile(df: pd.DataFrame) -> pd.DataFrame:
    """A small per-column summary used by the dashboard / data preview."""
    rows = []
    for col in df.columns:
        series = df[col]
        rows.append({
            "column": col,
            "dtype": str(series.dtype),
            "missing": int(series.isna().sum()),
            "unique": int(series.nunique(dropna=True)),
        })
    return pd.DataFrame(rows)
