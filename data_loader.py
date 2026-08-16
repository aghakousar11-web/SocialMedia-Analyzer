"""
data_loader.py
Handles reading uploaded CSV/XLSX files and normalizing them into a
common schema: ['username', 'comment_text', 'timestamp' (optional)].

Real-world Instagram/Facebook comment exports use varying column names
depending on the tool that produced them, so we auto-detect the most
likely username/comment columns instead of hardcoding one schema.
"""

from __future__ import annotations
import io
from dataclasses import dataclass

import pandas as pd

# Candidate column names, most-likely first, matched case-insensitively.
USERNAME_CANDIDATES = [
    "username", "user_name", "user", "commenter", "commenter_name",
    "from_name", "author", "name", "owner_username", "user_id",
]
COMMENT_CANDIDATES = [
    "comment_text", "comment", "text", "message", "content",
    "comment_message", "body",
]
TIMESTAMP_CANDIDATES = [
    "timestamp", "created_time", "date", "comment_date", "time",
]


@dataclass
class LoadedFile:
    """A single uploaded file, normalized and ready for analysis."""
    filename: str
    platform: str
    df: pd.DataFrame          # normalized columns: username, comment_text, timestamp
    raw_columns: list[str]    # original columns, for transparency in the UI


def _find_column(columns: list[str], candidates: list[str]) -> str | None:
    lower_map = {c.lower().strip(): c for c in columns}
    for cand in candidates:
        if cand in lower_map:
            return lower_map[cand]
    # fallback: substring match
    for cand in candidates:
        for col_lower, original in lower_map.items():
            if cand in col_lower:
                return original
    return None


def _read_raw(file) -> pd.DataFrame:
    """Read a Streamlit UploadedFile (csv or xlsx) into a DataFrame."""
    name = file.name.lower()
    data = file.read()
    buf = io.BytesIO(data)
    if name.endswith(".csv"):
        try:
            return pd.read_csv(buf, encoding="utf-8", on_bad_lines="skip")
        except UnicodeDecodeError:
            buf.seek(0)
            return pd.read_csv(buf, encoding="latin-1", on_bad_lines="skip")
    elif name.endswith(".xlsx") or name.endswith(".xls"):
        return pd.read_excel(buf)
    else:
        raise ValueError(f"Unsupported file type: {file.name}")


def load_file(file, platform: str) -> LoadedFile:
    """
    Load one uploaded file and normalize it.
    Raises ValueError with a friendly message if required columns
    can't be detected.
    """
    raw_df = _read_raw(file)
    raw_df.columns = [str(c).strip() for c in raw_df.columns]
    cols = list(raw_df.columns)

    username_col = _find_column(cols, USERNAME_CANDIDATES)
    comment_col = _find_column(cols, COMMENT_CANDIDATES)
    timestamp_col = _find_column(cols, TIMESTAMP_CANDIDATES)

    if comment_col is None:
        raise ValueError(
            f"Couldn't find a comment/text column in '{file.name}'. "
            f"Available columns: {cols}"
        )
    if username_col is None:
        # Some exports only have a numeric user_id; fall back gracefully.
        raw_df["username"] = "unknown_user"
        username_col = "username"

    norm = pd.DataFrame({
        "username": raw_df[username_col].astype(str).str.strip(),
        "comment_text": raw_df[comment_col].astype(str).fillna(""),
    })
    if timestamp_col:
        norm["timestamp"] = pd.to_datetime(raw_df[timestamp_col], errors="coerce")
    else:
        norm["timestamp"] = pd.NaT

    # Drop fully empty / NaN comments
    norm = norm[norm["comment_text"].str.strip().ne("")]
    norm = norm[norm["comment_text"].str.lower().ne("nan")]
    norm = norm.reset_index(drop=True)

    return LoadedFile(
        filename=file.name,
        platform=platform,
        df=norm,
        raw_columns=cols,
    )


def load_files(files, platform: str) -> list[LoadedFile]:
    loaded = []
    for f in files:
        loaded.append(load_file(f, platform))
    return loaded
