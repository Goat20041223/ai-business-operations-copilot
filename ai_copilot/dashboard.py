"""Build business-friendly matplotlib charts and summary metrics.

`build_dashboard` returns a dict:
    {
        "metrics": {...},                 # numbers for st.metric tiles
        "charts": [(title, figure), ...], # matplotlib figures for st.pyplot
    }

It picks charts based on what the data looks like, and deliberately AVOIDS
charting ID-style columns (like order_id), which are not meaningful to plot.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")  # headless backend - no display needed
import matplotlib.pyplot as plt
import pandas as pd
from pandas.api.types import is_numeric_dtype

# Calm palette that matches a dark-navy / green portfolio theme.
GREEN = "#1faf6d"
BLUE = "#3b6ea5"
GREY = "#9aa7b4"

# Column-name hints used to recognise common business fields.
AMOUNT_HINTS = ("amount", "revenue", "sales", "price", "total", "value",
                "cost", "spend", "income")
REGION_HINTS = ("region", "area", "location", "market", "zone", "territory",
                "country", "city")
STATUS_HINTS = ("status", "state", "stage", "category", "type", "segment")


# --------------------------------------------------------------------------- #
# Column detection helpers
# --------------------------------------------------------------------------- #
def _is_id_like(df: pd.DataFrame, col) -> bool:
    """True for columns that look like identifiers (not worth charting)."""
    name = str(col).lower()
    if "id" in name or "code" in name or "number" in name:
        return True
    # All-unique columns behave like identifiers.
    if len(df) and df[col].nunique(dropna=True) == len(df):
        return True
    return False


def _find_by_hint(df: pd.DataFrame, hints, want_numeric=None):
    for col in df.columns:
        name = str(col).lower()
        if any(h in name for h in hints):
            if want_numeric is True and not is_numeric_dtype(df[col]):
                continue
            if want_numeric is False and is_numeric_dtype(df[col]):
                continue
            return col
    return None


def find_value_column(df: pd.DataFrame):
    """A numeric money/quantity column to sum (e.g. amount). Skips IDs."""
    col = _find_by_hint(df, AMOUNT_HINTS, want_numeric=True)
    if col is not None:
        return col
    for col in df.select_dtypes(include="number").columns:
        if not _is_id_like(df, col):
            return col
    return None


def find_category_column(df: pd.DataFrame, hints):
    """A text/categorical column (e.g. region or status). Skips IDs."""
    col = _find_by_hint(df, hints, want_numeric=False)
    if col is not None:
        return col
    # Fallback: any non-ID column with a small number of distinct values.
    candidates = []
    for col in df.columns:
        if _is_id_like(df, col) or is_numeric_dtype(df[col]):
            continue
        uniques = df[col].nunique(dropna=True)
        if 1 < uniques <= 15:
            candidates.append((uniques, col))
    candidates.sort()
    return candidates[0][1] if candidates else None


# --------------------------------------------------------------------------- #
# Chart builders
# --------------------------------------------------------------------------- #
def _style(ax, title: str):
    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", linestyle="--", alpha=0.3)


def amount_by_category(df: pd.DataFrame, value_col, cat_col, title: str):
    grouped = (df.groupby(cat_col)[value_col].sum()
                 .sort_values(ascending=True))
    fig, ax = plt.subplots(figsize=(6, 4))
    grouped.plot(kind="barh", ax=ax, color=GREEN)
    ax.set_xlabel(f"Total {value_col}")
    ax.set_ylabel(cat_col)
    _style(ax, title)
    fig.tight_layout()
    return fig


def count_by_category(df: pd.DataFrame, cat_col, title: str):
    counts = df[cat_col].astype(str).value_counts().sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(6, 4))
    counts.plot(kind="barh", ax=ax, color=BLUE)
    ax.set_xlabel("Count")
    ax.set_ylabel(cat_col)
    _style(ax, title)
    fig.tight_layout()
    return fig


def missing_values(df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(6, 4))
    missing = df.isna().sum()
    missing = missing[missing > 0].sort_values(ascending=True)
    if missing.empty:
        ax.text(0.5, 0.5, "No missing values 🎉", ha="center", va="center",
                color=GREY, fontsize=12)
        ax.axis("off")
    else:
        missing.plot(kind="barh", ax=ax, color=GREY)
        ax.set_xlabel("Missing cells")
        _style(ax, "Missing values by column")
    fig.tight_layout()
    return fig


# --------------------------------------------------------------------------- #
# Summary metrics
# --------------------------------------------------------------------------- #
def summary_metrics(df: pd.DataFrame, context: dict | None = None) -> dict:
    """Headline numbers for the dashboard tiles."""
    context = context or {}
    value_col = find_value_column(df)

    total_revenue = None
    if value_col is not None:
        total_revenue = float(df[value_col].sum(skipna=True))

    return {
        "total_rows": int(len(df)),
        "total_columns": int(df.shape[1]),
        "total_revenue": total_revenue,        # None if no money column
        "revenue_column": value_col,           # name, for labelling
        "missing_cells": int(df.isna().sum().sum()),
        "duplicates_removed": context.get("duplicates_removed"),  # None if N/A
    }


# --------------------------------------------------------------------------- #
# Main entry point
# --------------------------------------------------------------------------- #
def build_dashboard(df: pd.DataFrame, context: dict | None = None) -> dict:
    """Return {'metrics': {...}, 'charts': [(title, fig), ...]}."""
    charts: list[tuple[str, "matplotlib.figure.Figure"]] = []

    value_col = find_value_column(df)
    region_col = find_category_column(df, REGION_HINTS)
    status_col = find_category_column(df, STATUS_HINTS)

    # 1) Sales amount by region (or, if no amount, order count by region).
    if region_col is not None and value_col is not None:
        charts.append((f"{value_col} by {region_col}",
                       amount_by_category(df, value_col, region_col,
                                          f"Sales amount by {region_col}")))
    elif region_col is not None:
        charts.append((f"Orders by {region_col}",
                       count_by_category(df, region_col,
                                         f"Order count by {region_col}")))

    # 2) Order count by status (only if it is a different column than region).
    if status_col is not None and status_col != region_col:
        charts.append((f"Orders by {status_col}",
                       count_by_category(df, status_col,
                                         f"Order count by {status_col}")))

    # 3) Missing values by column (always useful for data quality).
    charts.append(("Missing values", missing_values(df)))

    return {"metrics": summary_metrics(df, context), "charts": charts}
