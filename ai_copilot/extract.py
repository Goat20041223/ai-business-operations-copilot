"""Read uploaded files and turn them into text or pandas DataFrames.

Supported formats:
    - .pdf            -> text (via pdfplumber)
    - .txt            -> text
    - .csv            -> text preview AND a DataFrame
    - .xlsx / .xls    -> text preview AND a DataFrame

Every function accepts either a file path (string) or a file-like object
(such as the object Streamlit gives you from st.file_uploader), so the same
code works in the app and in tests.
"""

from __future__ import annotations

import io
import os

import pandas as pd
import pdfplumber

TEXT_EXTENSIONS = {".pdf", ".txt"}
TABLE_EXTENSIONS = {".csv", ".xlsx", ".xls"}
SUPPORTED_EXTENSIONS = TEXT_EXTENSIONS | TABLE_EXTENSIONS


def get_extension(filename: str) -> str:
    """Return the lowercased file extension, e.g. '.csv'."""
    return os.path.splitext(filename)[1].lower()


def is_supported(filename: str) -> bool:
    return get_extension(filename) in SUPPORTED_EXTENSIONS


def is_table(filename: str) -> bool:
    return get_extension(filename) in TABLE_EXTENSIONS


def _to_bytes(file_obj) -> bytes:
    """Read raw bytes from a path or a file-like object."""
    if isinstance(file_obj, (str, os.PathLike)):
        with open(file_obj, "rb") as fh:
            return fh.read()
    # Streamlit / open() file objects: rewind first so re-reads work.
    try:
        file_obj.seek(0)
    except Exception:
        pass
    return file_obj.read()


# --------------------------------------------------------------------------- #
# Text extraction
# --------------------------------------------------------------------------- #
def extract_text_from_pdf(file_obj) -> str:
    """Pull text out of every page of a PDF."""
    raw = _to_bytes(file_obj)
    pages = []
    with pdfplumber.open(io.BytesIO(raw)) as pdf:
        for page in pdf.pages:
            pages.append(page.extract_text() or "")
    return "\n\n".join(pages).strip()


def extract_text_from_txt(file_obj) -> str:
    raw = _to_bytes(file_obj)
    # utf-8 first, fall back to latin-1 so we never crash on odd bytes.
    try:
        return raw.decode("utf-8").strip()
    except UnicodeDecodeError:
        return raw.decode("latin-1").strip()


def extract_text(file_obj, filename: str) -> str:
    """Dispatch to the right text extractor based on the file name.

    For tables (.csv/.xlsx) we return a small readable preview so the AI
    summary / Q&A features still work on spreadsheets.
    """
    ext = get_extension(filename)
    if ext == ".pdf":
        return extract_text_from_pdf(file_obj)
    if ext == ".txt":
        return extract_text_from_txt(file_obj)
    if ext in TABLE_EXTENSIONS:
        df = load_dataframe(file_obj, filename)
        return dataframe_to_text(df)
    raise ValueError(f"Unsupported file type for text extraction: {ext}")


# --------------------------------------------------------------------------- #
# Tabular data
# --------------------------------------------------------------------------- #
def load_dataframe(file_obj, filename: str) -> pd.DataFrame:
    """Load a .csv / .xlsx / .xls file into a pandas DataFrame."""
    ext = get_extension(filename)
    raw = _to_bytes(file_obj)
    if ext == ".csv":
        # Try utf-8, fall back to latin-1 for exports from older tools.
        try:
            return pd.read_csv(io.BytesIO(raw))
        except UnicodeDecodeError:
            return pd.read_csv(io.BytesIO(raw), encoding="latin-1")
    if ext in {".xlsx", ".xls"}:
        return pd.read_excel(io.BytesIO(raw))  # uses openpyxl for .xlsx
    raise ValueError(f"Not a tabular file: {ext}")


def dataframe_to_text(df: pd.DataFrame, max_rows: int = 30) -> str:
    """Create a compact text preview of a table for the AI features."""
    lines = [
        f"Table with {len(df)} rows and {len(df.columns)} columns.",
        "Columns: " + ", ".join(str(c) for c in df.columns),
        "",
        "First rows:",
        df.head(max_rows).to_string(index=False),
    ]
    return "\n".join(lines)
