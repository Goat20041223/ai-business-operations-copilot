# 🤖 AI Business Operations Copilot

A small, portfolio-ready **Streamlit** app that reads your business files,
answers questions about them, cleans messy spreadsheets, charts the data, and
exports a tidy report — all from one simple interface.

Built to be **beginner-friendly, clean, and actually runnable**. It works
fully offline in a "Demo" AI mode, and upgrades to a real model the moment you
add an API key.

---

## ✨ Features

1. **File upload** — PDF, TXT, CSV, and Excel (`.xlsx` / `.xls`).
2. **Text extraction** — pulls clean text out of PDFs and documents.
3. **AI summary & Q&A** — summarize a document or ask questions about it.
4. **Data cleaning** — tidy column names, trim spaces, drop empty/duplicate
   rows, and fix number columns with pandas (with a plain-English report of
   every change).
5. **Data dashboard** — automatic matplotlib charts and a column overview.
6. **Report export** — download the result as CSV or Excel.
7. **Activity history** — every action is logged to a local **SQLite** database.

---

## 🧱 Tech stack

| Purpose            | Library                          |
|--------------------|----------------------------------|
| Web UI             | Streamlit                        |
| Data wrangling     | pandas                           |
| PDF text           | pdfplumber *(PyMuPDF optional)*  |
| Excel read/write   | openpyxl                         |
| Charts             | matplotlib                       |
| Storage / logging  | SQLite (Python standard library) |
| AI                 | OpenAI-compatible API *(optional)* + offline demo fallback |

---

## 📁 Project structure

```
ai-business-ops-copilot/
├── app.py                     # Streamlit UI (the only file that imports streamlit)
├── ai_copilot/                # All the logic, kept separate and testable
│   ├── extract.py             # read PDF / TXT / CSV / Excel
│   ├── ai.py                  # summary + Q&A (demo mode or real API)
│   ├── clean.py               # pandas data cleaning + change report
│   ├── dashboard.py           # matplotlib charts
│   └── database.py            # SQLite logging + CSV/Excel export
├── sample_data/               # ready-to-use demo files
│   ├── sample_sales.csv       # intentionally messy (for the cleaning demo)
│   ├── sample_employees.xlsx
│   ├── sample_memo.txt
│   └── sample_report.pdf
├── screenshots/               # screenshot plan (see SCREENSHOTS.md)
├── data/                      # local SQLite database lives here (git-ignored)
├── tools_make_samples.py      # regenerate the sample files
├── tools_smoke_test.py        # test every module without launching the app
├── requirements.txt
├── .env.example
└── README.md
```

---

## 🚀 Quick start

```bash
# 1. (Recommended) create a virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
streamlit run app.py
```

Streamlit opens the app in your browser (usually <http://localhost:8501>).
Upload a file from `sample_data/` and explore the tabs.

> **No API key? No problem.** The app starts in offline **Demo** mode, so
> every feature works immediately.

---

## 🔌 Enabling a real AI model (optional)

The app uses any **OpenAI-compatible** chat endpoint. To turn it on:

```bash
cp .env.example .env
# then edit .env and set your key
```

```env
AI_API_KEY=sk-your-key-here
# Optional:
# AI_API_BASE=https://api.openai.com/v1
# AI_MODEL=gpt-4o-mini
```

Load the variables before running (or use any `.env` loader you like):

```bash
export $(grep -v '^#' .env | xargs)   # macOS / Linux
streamlit run app.py
```

The single integration point is `_call_chat_api` in `ai_copilot/ai.py` — swap
the URL or payload there to use a different provider. If a call fails for any
reason, the app quietly falls back to demo mode so it never breaks.

---

## 🧪 Testing without the UI

You can verify all the logic in one command (no Streamlit required):

```bash
python tools_smoke_test.py
```

It extracts text from every sample file, runs the AI demo, cleans the messy
CSV, builds charts, logs to SQLite, and checks the exports.

To regenerate the sample files:

```bash
python tools_make_samples.py
```

---

## 🖼️ Screenshots

| Home | File upload + extraction |
|------|--------------------------|
| ![Home](screenshots/01_home.png) | ![Upload](screenshots/02_upload.png) |

| AI summary & Q&A | Data cleaning (before / after) |
|------------------|-------------------------------|
| ![Summary](screenshots/03_ai_summary.png) | ![Cleaning](screenshots/04_cleaning.png) |

| Report export |
|---------------|
| ![Export](screenshots/05_report_export.png) |

See [`screenshots/SCREENSHOTS.md`](screenshots/SCREENSHOTS.md) for the capture
plan, and [`PORTFOLIO.md`](PORTFOLIO.md) for ready-to-paste portfolio copy
(GitHub description, Fiverr/Upwork blurb, and a 60-second demo script).

---

## 📌 Portfolio case study

**Problem.** Small operations teams lose hours to repetitive file work —
reading documents, fixing messy exports, and rebuilding the same report.

**Build.** A modular Streamlit app: the UI lives in `app.py`, while all logic
sits in a small, testable `ai_copilot` package (`extract`, `ai`, `clean`,
`dashboard`, `database`).

**Result (on the bundled sample data).** The intentionally messy
`sample_sales.csv` (7×6) becomes a tidy 5×5 table — `snake_case` columns,
trimmed whitespace, empty row/column and duplicate removed, and the `amount`
column converted from text like `$1,200` into real numbers — then exported to
CSV/Excel in one click.

Full write-up in [`PORTFOLIO.md`](PORTFOLIO.md).

---

## 💡 Ideas to extend it

- Add more chart types or let users pick which columns to plot.
- Support `.docx` files (add `python-docx` to `extract.py`).
- Schedule automatic weekly report exports.
- Store cleaned tables in SQLite, not just the activity log.

---

## 📜 License

MIT — free to use, learn from, and put in your portfolio.
