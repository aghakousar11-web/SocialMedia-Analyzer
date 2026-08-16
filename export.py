"""
export.py
Builds a single downloadable, formatted .xlsx workbook containing
all analysis results across multiple sheets.
"""

from __future__ import annotations
import io

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE

FONT_NAME = "Calibri"
HEADER_FILL = PatternFill("solid", fgColor="4C6EF5")
HEADER_FONT = Font(name=FONT_NAME, bold=True, color="FFFFFF", size=11)
TITLE_FONT = Font(name=FONT_NAME, bold=True, size=14, color="1F2937")
NORMAL_FONT = Font(name=FONT_NAME, size=10)
THIN = Side(style="thin", color="D9D9D9")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def _clean(v):
    if isinstance(v, str):
        return ILLEGAL_CHARACTERS_RE.sub("", v)
    return v


def _write_df(ws, df: pd.DataFrame, start_row: int = 1):
    df = df.copy()
    for col in df.columns:
        if df[col].dtype == object:
            df[col] = df[col].map(_clean)

    for j, col in enumerate(df.columns, start=1):
        c = ws.cell(row=start_row, column=j, value=str(col))
        c.font = HEADER_FONT
        c.fill = HEADER_FILL
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDER

    for i, row in enumerate(df.itertuples(index=False), start=start_row + 1):
        for j, val in enumerate(row, start=1):
            if isinstance(val, str) and val[:1] in ("=", "+", "-", "@"):
                cell = ws.cell(row=i, column=j, value=val)
                cell.data_type = "s"
            else:
                cell = ws.cell(row=i, column=j, value=val)
            cell.font = NORMAL_FONT
            cell.border = BORDER
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    for j, col in enumerate(df.columns, start=1):
        letter = get_column_letter(j)
        if "comment" in str(col).lower() or "word" in str(col).lower():
            ws.column_dimensions[letter].width = 55
        else:
            maxlen = max([len(str(col))] + [len(str(v)) for v in df[col].astype(str).tolist()[:300]])
            ws.column_dimensions[letter].width = min(max(maxlen + 3, 10), 40)

    ws.freeze_panes = ws.cell(row=start_row + 1, column=1)
    return start_row + len(df) + 1


def build_excel_report(
    summary_df: pd.DataFrame,
    user_df: pd.DataFrame,
    emoji_df: pd.DataFrame,
    word_df: pd.DataFrame,
    comparison_df: pd.DataFrame | None = None,
) -> bytes:
    """Returns the .xlsx file as raw bytes, ready for st.download_button."""
    wb = Workbook()
    wb.remove(wb.active)

    ws = wb.create_sheet("Summary")
    ws["A1"] = "Social Media Comments Analysis — Summary"
    ws["A1"].font = TITLE_FONT
    _write_df(ws, summary_df, start_row=3)

    ws2 = wb.create_sheet("User Analysis")
    ws2["A1"] = "User Analysis"
    ws2["A1"].font = TITLE_FONT
    _write_df(ws2, user_df, start_row=3)

    ws3 = wb.create_sheet("Emoji Analysis")
    ws3["A1"] = "Emoji Analysis"
    ws3["A1"].font = TITLE_FONT
    _write_df(ws3, emoji_df, start_row=3)

    ws4 = wb.create_sheet("Word Analysis")
    ws4["A1"] = "Word Frequency Analysis"
    ws4["A1"].font = TITLE_FONT
    _write_df(ws4, word_df, start_row=3)

    if comparison_df is not None and not comparison_df.empty:
        ws5 = wb.create_sheet("Post Comparison")
        ws5["A1"] = "Multiple Post Comparison"
        ws5["A1"].font = TITLE_FONT
        _write_df(ws5, comparison_df, start_row=3)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.read()
