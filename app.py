"""
Social Media Comments Analyzer
--------------------------------
A Streamlit dashboard for analyzing exported Instagram/Facebook comment
data (CSV or XLSX): user activity, emoji usage, comment patterns, word
frequency, and multi-post comparison — with a downloadable Excel report.

Run:
    streamlit run app.py
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from modules.data_loader import load_files, LoadedFile
from modules.analysis import (
    enrich_comments, dashboard_stats, user_analysis, emoji_analysis,
    comment_analysis, word_analysis, post_comparison,
)
from modules.export import build_excel_report

# ---------------------------------------------------------------------------
# Page config & styling
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Social Media Comments Analyzer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
#MainMenu, footer {visibility: hidden;}
.block-container {padding-top: 1.5rem; padding-bottom: 2rem;}

.metric-card {
    background: var(--card-bg);
    border: 1px solid var(--card-border);
    border-radius: 14px;
    padding: 1.1rem 1.2rem;
    text-align: left;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08);
}
.metric-card .label {
    font-size: 0.8rem;
    font-weight: 600;
    letter-spacing: .02em;
    color: var(--muted);
    text-transform: uppercase;
    margin-bottom: .35rem;
}
.metric-card .value {
    font-size: 1.7rem;
    font-weight: 700;
    color: var(--accent);
}

:root {
    --card-bg: #ffffff;
    --card-border: #e5e7eb;
    --muted: #6b7280;
    --accent: #4C6EF5;
}
[data-theme="dark"] {
    --card-bg: #1f2937;
    --card-border: #374151;
    --muted: #9ca3af;
    --accent: #7C9BFF;
}

.section-title {
    font-size: 1.15rem;
    font-weight: 700;
    margin: 0.75rem 0 0.5rem 0;
}
.app-title {
    font-size: 2rem;
    font-weight: 800;
    margin-bottom: 0.1rem;
}
.app-subtitle {
    color: var(--muted);
    margin-bottom: 1.2rem;
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def metric_card(label: str, value) -> str:
    return f"""<div class="metric-card">
        <div class="label">{label}</div>
        <div class="value">{value}</div>
    </div>"""


# ---------------------------------------------------------------------------
# Sidebar — upload & settings
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown("### ⚙️ Settings")
    platform = st.selectbox("Platform", ["Instagram", "Facebook"])
    uploaded_files = st.file_uploader(
        "Upload comment export(s)",
        type=["csv", "xlsx"],
        accept_multiple_files=True,
        help="Export comments from Instagram/Facebook as CSV or Excel.",
    )
    st.caption(
        "Multiple files are treated as separate posts and can be "
        "compared in the **Post Comparison** tab."
    )
    st.divider()
    top_n_words = st.slider("Top N words", 10, 50, 25, step=5)
    top_n_emojis = st.slider("Top N emojis (chart)", 5, 20, 10)

st.markdown('<div class="app-title">📊 Social Media Comments Analyzer</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="app-subtitle">Upload Instagram or Facebook comment exports '
    'to get instant user, emoji, comment and word-level insights.</div>',
    unsafe_allow_html=True,
)

if not uploaded_files:
    st.info("👆 Upload one or more CSV/XLSX comment files from the sidebar to get started.")
    st.stop()

# ---------------------------------------------------------------------------
# Load & enrich data
# ---------------------------------------------------------------------------

loaded: list[LoadedFile] = []
errors = []
for f in uploaded_files:
    try:
        loaded.append(load_files([f], platform)[0])
    except Exception as e:
        errors.append(f"**{f.name}**: {e}")

if errors:
    for e in errors:
        st.error(e)
if not loaded:
    st.stop()

enriched_by_file = {lf.filename: enrich_comments(lf.df) for lf in loaded}
combined_df = pd.concat(enriched_by_file.values(), ignore_index=True) if len(loaded) > 1 else next(iter(enriched_by_file.values()))

if len(loaded) > 1:
    file_choice = st.selectbox(
        "Focus dataset for single-post tabs (Comparison tab always uses all files)",
        ["All files combined"] + [lf.filename for lf in loaded],
    )
    active_df = combined_df if file_choice == "All files combined" else enriched_by_file[file_choice]
else:
    active_df = combined_df

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------

tab_names = ["📈 Dashboard", "👤 User Analysis", "😀 Emoji Analysis",
             "💬 Comment Analysis", "🔤 Word Analysis"]
if len(loaded) > 1:
    tab_names.append("🆚 Post Comparison")
tab_names.append("⬇️ Export")

tabs = st.tabs(tab_names)
tab_map = dict(zip(tab_names, tabs))

# ---- Dashboard ----
with tab_map["📈 Dashboard"]:
    stats = dashboard_stats(active_df)
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.markdown(metric_card("Total Comments", f"{stats['total_comments']:,}"), unsafe_allow_html=True)
    c2.markdown(metric_card("Unique Users", f"{stats['unique_users']:,}"), unsafe_allow_html=True)
    c3.markdown(metric_card("Most Active User", stats["most_active_user"]), unsafe_allow_html=True)
    c4.markdown(metric_card("Avg. Comment Length", f"{stats['avg_comment_length']} chars"), unsafe_allow_html=True)
    c5.markdown(metric_card("Total Emojis Used", f"{stats['total_emojis']:,}"), unsafe_allow_html=True)

    st.markdown('<div class="section-title">Top 10 Most Active Users</div>', unsafe_allow_html=True)
    top_users = user_analysis(active_df).head(10)
    if not top_users.empty:
        fig = px.bar(top_users, x="Username", y="Comments", color="Comments",
                     color_continuous_scale="Blues", text="Comments")
        fig.update_layout(showlegend=False, height=380, margin=dict(t=10))
        st.plotly_chart(fig, use_container_width=True)

# ---- User Analysis ----
with tab_map["👤 User Analysis"]:
    st.markdown('<div class="section-title">All Users</div>', unsafe_allow_html=True)
    ua_df = user_analysis(active_df)
    search = st.text_input("🔍 Search username")
    view = ua_df[ua_df["Username"].str.contains(search, case=False, na=False)] if search else ua_df
    st.dataframe(view, use_container_width=True, hide_index=True)

# ---- Emoji Analysis ----
with tab_map["😀 Emoji Analysis"]:
    ea_df = emoji_analysis(active_df)
    if ea_df.empty:
        st.info("No emojis found in this dataset.")
    else:
        st.markdown('<div class="section-title">Emoji Frequency</div>', unsafe_allow_html=True)
        st.dataframe(ea_df, use_container_width=True, hide_index=True)

        top_emojis = ea_df.head(top_n_emojis)
        fig = px.bar(top_emojis, x="Emoji", y="Count", color="Count",
                     color_continuous_scale="Oranges", text="Count")
        fig.update_layout(showlegend=False, height=400, margin=dict(t=10))
        fig.update_xaxes(tickfont=dict(size=24))
        st.plotly_chart(fig, use_container_width=True)

# ---- Comment Analysis ----
with tab_map["💬 Comment Analysis"]:
    ca = comment_analysis(active_df)
    col1, col2 = st.columns(2)
    with col1:
        st.markdown('<div class="section-title">Longest Comment</div>', unsafe_allow_html=True)
        if ca["longest"]:
            st.write(f"**@{ca['longest']['username']}** ({ca['longest']['length']} chars)")
            st.info(ca["longest"]["text"])
    with col2:
        st.markdown('<div class="section-title">Shortest Comment</div>', unsafe_allow_html=True)
        if ca["shortest"]:
            st.write(f"**@{ca['shortest']['username']}** ({ca['shortest']['length']} chars)")
            st.info(ca["shortest"]["text"])

    st.markdown('<div class="section-title">Most Repeated Comments</div>', unsafe_allow_html=True)
    st.dataframe(ca["most_repeated"], use_container_width=True, hide_index=True)

    col3, col4 = st.columns(2)
    with col3:
        st.markdown('<div class="section-title">Emoji-Only Comments</div>', unsafe_allow_html=True)
        st.dataframe(ca["emoji_only"], use_container_width=True, hide_index=True, height=280)
    with col4:
        st.markdown('<div class="section-title">Text-Only Comments</div>', unsafe_allow_html=True)
        st.dataframe(ca["text_only"], use_container_width=True, hide_index=True, height=280)

# ---- Word Analysis ----
with tab_map["🔤 Word Analysis"]:
    wa_df = word_analysis(active_df, top_n=top_n_words)
    if wa_df.empty:
        st.info("Not enough text data to compute word frequency.")
    else:
        st.markdown('<div class="section-title">Most Common Words</div>', unsafe_allow_html=True)
        st.dataframe(wa_df, use_container_width=True, hide_index=True)

        fig = px.bar(wa_df.sort_values("Frequency"), x="Frequency", y="Word",
                     orientation="h", color="Frequency", color_continuous_scale="Teal")
        fig.update_layout(showlegend=False, height=max(400, 20 * len(wa_df)), margin=dict(t=10))
        st.plotly_chart(fig, use_container_width=True)

# ---- Post Comparison ----
if len(loaded) > 1:
    with tab_map["🆚 Post Comparison"]:
        comp_df = post_comparison(enriched_by_file)
        st.markdown('<div class="section-title">Summary Table</div>', unsafe_allow_html=True)
        st.dataframe(comp_df, use_container_width=True, hide_index=True)

        col1, col2 = st.columns(2)
        with col1:
            fig1 = px.bar(comp_df, x="Post / File", y="Total Comments", color="Post / File",
                          title="Comments per Post")
            fig1.update_layout(showlegend=False, height=380)
            st.plotly_chart(fig1, use_container_width=True)
        with col2:
            fig2 = px.bar(comp_df, x="Post / File", y="Unique Users", color="Post / File",
                          title="Unique Users per Post")
            fig2.update_layout(showlegend=False, height=380)
            st.plotly_chart(fig2, use_container_width=True)

        fig3 = px.bar(comp_df, x="Post / File", y="Total Emojis", color="Post / File",
                      title="Emoji Usage per Post")
        fig3.update_layout(showlegend=False, height=380)
        st.plotly_chart(fig3, use_container_width=True)

# ---- Export ----
with tab_map["⬇️ Export"]:
    st.markdown('<div class="section-title">Generate Full Excel Report</div>', unsafe_allow_html=True)
    st.write(
        "Builds a single `.xlsx` workbook with **Summary**, **User Analysis**, "
        "**Emoji Analysis**, **Word Analysis**"
        + (", and **Post Comparison**" if len(loaded) > 1 else "")
        + " sheets, based on the dataset currently selected above."
    )

    summary_rows = []
    for name, df in enriched_by_file.items():
        s = dashboard_stats(df)
        summary_rows.append({"File": name, **s})
    summary_df = pd.DataFrame(summary_rows)

    if st.button("🛠️ Build Excel Report", type="primary"):
        excel_bytes = build_excel_report(
            summary_df=summary_df,
            user_df=user_analysis(active_df),
            emoji_df=emoji_analysis(active_df),
            word_df=word_analysis(active_df, top_n=top_n_words),
            comparison_df=post_comparison(enriched_by_file) if len(loaded) > 1 else None,
        )
        st.session_state["excel_report"] = excel_bytes

    if "excel_report" in st.session_state:
        st.download_button(
            "📥 Download Analysis Report (.xlsx)",
            data=st.session_state["excel_report"],
            file_name="social_media_comments_analysis.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
