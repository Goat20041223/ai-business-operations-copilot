# Screenshots

Five screenshots are already included in this folder (generated from the
bundled sample data, dark theme). They are embedded in the main `README.md`.

| File | Shows | Reproduce with |
|------|-------|----------------|
| `01_home.png`          | Landing screen + sidebar uploader | Launch the app, before uploading |
| `02_upload.png`        | A loaded PDF + extracted text     | Upload `sample_data/sample_report.pdf` |
| `03_ai_summary.png`    | AI summary + a Q&A answer         | In **Documents**, click *Summarize*, then ask "What are the next steps?" |
| `04_cleaning.png`      | Messy -> cleaned table + report   | Upload `sample_data/sample_sales.csv`, open **Data Cleaning**, click *Clean data* |
| `05_report_export.png` | CSV/Excel download buttons        | Open **Report Export** after cleaning |

## Want to re-capture them yourself?
Run the app and use the bundled sample files (so results are reproducible),
then screenshot at a browser width of ~1280px.

    streamlit run app.py

## Optional extra
A **Dashboard** screenshot (the charts tab) is a nice addition if you want a
sixth image - open the **Dashboard** tab after cleaning `sample_sales.csv`.
