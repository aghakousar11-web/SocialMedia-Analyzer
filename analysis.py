"""
analysis.py
All pure-computation logic lives here, kept independent of Streamlit
so it can be unit-tested / reused without a UI.
"""

from __future__ import annotations
import re
from collections import Counter

import pandas as pd
import emoji as emoji_lib

from .stopwords import ENGLISH_STOPWORDS

WORD_RE = re.compile(r"[A-Za-z']+")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def extract_emojis(text: str) -> str:
    if not isinstance(text, str):
        return ""
    return "".join(ch for ch in text if ch in emoji_lib.EMOJI_DATA)


def strip_emojis(text: str) -> str:
    if not isinstance(text, str):
        return ""
    return "".join(ch for ch in text if ch not in emoji_lib.EMOJI_DATA)


def is_emoji_only(text: str) -> bool:
    """True if the comment has emojis and no other visible characters."""
    if not isinstance(text, str) or not text.strip():
        return False
    stripped = strip_emojis(text)
    return stripped.strip() == "" and extract_emojis(text) != ""


def is_text_only(text: str) -> bool:
    """True if the comment has no emojis at all."""
    if not isinstance(text, str) or not text.strip():
        return False
    return extract_emojis(text) == ""


def enrich_comments(df: pd.DataFrame) -> pd.DataFrame:
    """Add derived per-comment columns used across the app."""
    out = df.copy()
    out["emojis"] = out["comment_text"].apply(extract_emojis)
    out["emoji_count"] = out["emojis"].apply(len)
    out["char_count"] = out["comment_text"].apply(lambda t: len(str(t)))
    out["word_count"] = out["comment_text"].apply(lambda t: len(str(t).split()))
    out["is_emoji_only"] = out["comment_text"].apply(is_emoji_only)
    out["is_text_only"] = out["comment_text"].apply(is_text_only)
    return out


# ---------------------------------------------------------------------------
# 2. Dashboard summary
# ---------------------------------------------------------------------------

def dashboard_stats(df: pd.DataFrame) -> dict:
    """df must already be enriched (see enrich_comments)."""
    if df.empty:
        return {
            "total_comments": 0, "unique_users": 0, "most_active_user": "-",
            "avg_comment_length": 0, "total_emojis": 0,
        }
    top_user = df["username"].value_counts().idxmax()
    return {
        "total_comments": len(df),
        "unique_users": df["username"].nunique(),
        "most_active_user": top_user,
        "avg_comment_length": round(df["char_count"].mean(), 1),
        "total_emojis": int(df["emoji_count"].sum()),
    }


# ---------------------------------------------------------------------------
# 3. User analysis
# ---------------------------------------------------------------------------

def user_analysis(df: pd.DataFrame) -> pd.DataFrame:
    total = len(df)
    counts = df["username"].value_counts().rename_axis("Username").reset_index(name="Comments")
    counts["Percentage"] = (counts["Comments"] / total * 100).round(2) if total else 0
    counts.insert(0, "Rank", range(1, len(counts) + 1))
    return counts[["Rank", "Username", "Comments", "Percentage"]]


# ---------------------------------------------------------------------------
# 4. Emoji analysis
# ---------------------------------------------------------------------------

def emoji_analysis(df: pd.DataFrame) -> pd.DataFrame:
    all_emojis = "".join(df["emojis"].tolist())
    total = len(all_emojis)
    counter = Counter(all_emojis)
    rows = counter.most_common()
    data = pd.DataFrame(rows, columns=["Emoji", "Count"])
    if not data.empty:
        data["Percentage"] = (data["Count"] / total * 100).round(2)
    return data


# ---------------------------------------------------------------------------
# 5. Comment analysis
# ---------------------------------------------------------------------------

def comment_analysis(df: pd.DataFrame, top_n: int = 10) -> dict:
    if df.empty:
        return {
            "longest": None, "shortest": None,
            "most_repeated": pd.DataFrame(columns=["Comment", "Count"]),
            "emoji_only": pd.DataFrame(columns=df.columns),
            "text_only": pd.DataFrame(columns=df.columns),
        }
    non_empty = df[df["comment_text"].str.strip() != ""]
    longest_row = non_empty.loc[non_empty["char_count"].idxmax()]
    shortest_row = non_empty.loc[non_empty["char_count"].idxmin()]

    repeated = (
        df["comment_text"].value_counts()
        .rename_axis("Comment").reset_index(name="Count")
    )
    repeated = repeated[repeated["Count"] > 1].head(top_n)

    return {
        "longest": {"username": longest_row["username"], "text": longest_row["comment_text"],
                    "length": int(longest_row["char_count"])},
        "shortest": {"username": shortest_row["username"], "text": shortest_row["comment_text"],
                     "length": int(shortest_row["char_count"])},
        "most_repeated": repeated,
        "emoji_only": df[df["is_emoji_only"]][["username", "comment_text", "emoji_count"]],
        "text_only": df[df["is_text_only"]][["username", "comment_text", "word_count"]],
    }


# ---------------------------------------------------------------------------
# 6. Word analysis
# ---------------------------------------------------------------------------

def word_analysis(df: pd.DataFrame, top_n: int = 25) -> pd.DataFrame:
    counter: Counter = Counter()
    for text in df["comment_text"]:
        text_no_emoji = strip_emojis(str(text)).lower()
        words = WORD_RE.findall(text_no_emoji)
        words = [w for w in words if len(w) > 2 and w not in ENGLISH_STOPWORDS]
        counter.update(words)
    rows = counter.most_common(top_n)
    return pd.DataFrame(rows, columns=["Word", "Frequency"])


# ---------------------------------------------------------------------------
# 7. Multi-post comparison
# ---------------------------------------------------------------------------

def post_comparison(named_dfs: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """named_dfs: {post_label: enriched_df}"""
    rows = []
    for label, df in named_dfs.items():
        stats = dashboard_stats(df)
        rows.append({
            "Post / File": label,
            "Total Comments": stats["total_comments"],
            "Unique Users": stats["unique_users"],
            "Most Active User": stats["most_active_user"],
            "Avg Comment Length": stats["avg_comment_length"],
            "Total Emojis": stats["total_emojis"],
        })
    return pd.DataFrame(rows)
