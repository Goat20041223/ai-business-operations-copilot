# Portfolio Materials — AI Business Operations Copilot

Ready-to-paste copy for GitHub, Fiverr/Upwork, and a demo video.
All content describes the included sample data and real app behavior only —
no client names, no company logos, no performance claims.

---

## 1) GitHub-ready project description

### Title
**AI Business Operations Copilot — a Streamlit app for document Q&A, spreadsheet cleaning, and reporting**

### Short summary
A clean, beginner-friendly Streamlit app that turns everyday business files
into action. Upload a PDF, TXT, CSV, or Excel file and the app extracts the
text, summarizes it, answers questions about it, cleans messy spreadsheets
with pandas, charts the data, and exports a tidy report — all from one
interface. It runs fully offline in a demo AI mode and upgrades to a real
model by adding an API key.

### Key features
- **Multi-format upload** — PDF, TXT, CSV, and Excel.
- **Text extraction** — pulls clean text from PDFs and documents (pdfplumber).
- **AI summary & Q&A** — summarize a document or ask questions about it; works
  offline in demo mode, or connect any OpenAI-compatible API.
- **Spreadsheet cleaning** — standardize column names, trim whitespace, drop
  empty/duplicate rows, and convert text numbers, with a plain-English report
  of every change.
- **Auto dashboard** — matplotlib charts and a per-column overview chosen
  automatically from the data.
- **One-click export** — download the result as CSV or Excel.
- **Activity log** — every action is saved to a local SQLite database.

### Tech stack
`Python` · `Streamlit` · `pandas` · `pdfplumber` · `openpyxl` ·
`matplotlib` · `SQLite` · optional `OpenAI-compatible API`

### How to run locally
```bash
git clone <your-repo-url>
cd ai-business-ops-copilot

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```
Then upload a file from the `sample_data/` folder and explore the tabs.
No API key is required — the app starts in offline demo mode. To enable a
real model, copy `.env.example` to `.env` and set `AI_API_KEY`.

Verify the logic without launching the UI:
```bash
python tools_smoke_test.py
```

### Portfolio case study

**The problem.** Small operations teams lose hours to repetitive file
work: reading documents, fixing messy exports, rebuilding the same report.
The goal was a single, approachable tool that handles the whole loop —
read → understand → clean → visualize → export — without a steep setup.

**What I built.** A modular Streamlit application. The UI lives in one file
(`app.py`) while all logic sits in a small, testable `ai_copilot` package:
`extract` (file reading), `ai` (summary/Q&A), `clean` (pandas cleaning),
`dashboard` (charts), and `database` (SQLite + exports). This separation
keeps the codebase readable and makes every feature unit-testable.

**Design decisions.**
- *Offline-first AI.* The app ships with a demo summarizer/Q&A so it always
  runs in a portfolio or interview setting, with a single, clearly marked
  integration point to plug in a real model.
- *Transparent cleaning.* Instead of silently transforming data, the cleaner
  returns a human-readable report (e.g. *"Removed 1 duplicate row(s)"*) so
  users can trust what happened.
- *Real database story.* SQLite (standard library) gives the project genuine
  persistence with zero setup.

**Result (on the included sample data).** Uploading the intentionally messy
`sample_sales.csv` (7 rows × 6 columns) and running the cleaner produces a
tidy 5 × 5 table: column names standardized to `snake_case`, whitespace
trimmed, one empty row and one empty column removed, one duplicate row
removed, and the `amount` column converted from text like `$1,200` into real
numbers — then exported to CSV/Excel in one click.

**What I'd add next.** Optional `.docx` support, user-selectable chart
columns, and scheduled weekly report exports. (Kept out of the MVP on purpose
to stay clean and stable.)

---

## 2) Fiverr / Upwork short description

**Short version (gig/proposal blurb):**

> I build clean, runnable Python automation tools that handle real business
> file work. This portfolio project — an **AI Business Operations Copilot**
> built with Streamlit and pandas — uploads PDF/Excel/CSV files, extracts and
> summarizes text, answers questions about documents, cleans messy
> spreadsheets automatically, charts the data, and exports a tidy report.
> It includes sample data, screenshots, a smooth offline demo mode, and an
> optional hook for a real AI model. If you need a custom data or document
> automation tool, I can build one tailored to your workflow and hand you the
> source code with clear instructions.

**One-liner (for a portfolio thumbnail caption):**

> Python + Streamlit app: document Q&A, automatic spreadsheet cleaning, data
> dashboard, and CSV/Excel export — with sample data and screenshots.

---

## 3) 60-second demo video script

**Format:** screen recording with voiceover. Total ~60 seconds.

**[0:00–0:08] — Hook / intro**
> "This is the AI Business Operations Copilot — a Python and Streamlit app I
> built to handle everyday business file work in one place."
*(Show the home screen.)*

**[0:08–0:18] — Upload + extraction**
> "I'll upload a sample report. The app instantly extracts the text from the
> PDF, so it's ready to work with."
*(Drag in `sample_report.pdf`; show the extracted text.)*

**[0:18–0:30] — AI summary + Q&A**
> "From here I can summarize the document, or ask a question and get an
> answer pulled straight from the content. It runs offline in demo mode, and
> connects to a real AI model with one API key."
*(Click Summarize; type "What are the next steps?"; show the answer.)*

**[0:30–0:45] — Spreadsheet cleaning**
> "Next, a messy sales spreadsheet. With one click, the app standardizes the
> column names, trims spaces, removes duplicate and empty rows, and converts
> text amounts into real numbers — and it tells me exactly what it changed."
*(Open Data Cleaning; click Clean data; show before/after and the report.)*

**[0:45–0:55] — Dashboard + export**
> "It charts the data automatically, and I can export the cleaned result to
> CSV or Excel in a single click."
*(Show the Dashboard tab, then Report Export with the download buttons.)*

**[0:55–1:00] — Close**
> "Clean code, sample data, and clear instructions included. If you need a
> custom automation tool, I can build one for your workflow."
*(End on the home screen or a title card with your name/handle.)*

---

*Tip: keep the recording at ~1280px wide for crisp playback, and use the
bundled sample files so the demo is fully reproducible.*
