# Social Media Comments Analyzer

A Streamlit dashboard for analyzing exported Instagram/Facebook comment
data (CSV or XLSX): user activity, emoji usage, comment patterns, word
frequency, and multi-post comparison — with a downloadable Excel report.

## Setup

```bash
pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

Then open the local URL Streamlit prints (usually `http://localhost:8501`).

## Usage

1. In the sidebar, choose the platform (Instagram or Facebook) and upload
   one or more `.csv` / `.xlsx` comment export files.
2. Explore the tabs:
   - **Dashboard** — key metrics + top active users chart
   - **User Analysis** — searchable, ranked table of every commenter
   - **Emoji Analysis** — emoji frequency table + bar chart
   - **Comment Analysis** — longest/shortest/most-repeated comments,
     emoji-only vs text-only comments
   - **Word Analysis** — most common words (stopwords removed) + chart
   - **Post Comparison** — appears automatically when 2+ files are
     uploaded; compares comments, users, and emoji usage across posts
   - **Export** — generates a single formatted `.xlsx` report with a
     sheet per analysis type
3. Click **Build Excel Report** then **Download** to save the workbook.

## Expected input columns

The loader auto-detects common export column names, so exact headers
aren't required. It looks for (case-insensitive, partial match ok):

- **Username**: `username`, `user_name`, `commenter`, `author`, `name`, ...
- **Comment text**: `comment_text`, `comment`, `text`, `message`, ...
- **Timestamp** *(optional)*: `timestamp`, `created_time`, `date`, ...

If no username column is found, comments are grouped under
`unknown_user` rather than failing.

## Project structure

```
app.py                 Streamlit UI / entry point
modules/
  data_loader.py        CSV/XLSX loading + column auto-detection
  analysis.py            Dashboard, user, emoji, comment, word analysis
  export.py               Multi-sheet formatted Excel report builder
  stopwords.py             Built-in English stopword list (offline)
requirements.txt
```
