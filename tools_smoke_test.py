"""Quick smoke test for the logic modules (no Streamlit needed).

Run:  python tools_smoke_test.py
This imports and exercises every backend module against the sample data so
you can confirm the project works before launching the app.
"""

import os

from ai_copilot import ai, clean, dashboard, database, extract

HERE = os.path.dirname(__file__)
SAMPLES = os.path.join(HERE, "sample_data")


def check(label, ok):
    print(f"[{'PASS' if ok else 'FAIL'}] {label}")
    assert ok, label


def main():
    # 1. Text extraction for every supported type --------------------------- #
    pdf_text = extract.extract_text(os.path.join(SAMPLES, "sample_report.pdf"),
                                    "sample_report.pdf")
    check("PDF text extracted", "operations" in pdf_text.lower())

    txt_text = extract.extract_text(os.path.join(SAMPLES, "sample_memo.txt"),
                                    "sample_memo.txt")
    check("TXT text extracted", "operations" in txt_text.lower())

    csv_text = extract.extract_text(os.path.join(SAMPLES, "sample_sales.csv"),
                                    "sample_sales.csv")
    check("CSV preview text built", "Columns:" in csv_text)

    # 2. Tabular loading ---------------------------------------------------- #
    sales = extract.load_dataframe(os.path.join(SAMPLES, "sample_sales.csv"),
                                   "sample_sales.csv")
    check("CSV loaded as DataFrame", sales.shape[0] > 0)

    emp = extract.load_dataframe(os.path.join(SAMPLES, "sample_employees.xlsx"),
                                 "sample_employees.xlsx")
    check("Excel loaded as DataFrame", "salary" in emp.columns)

    # 3. AI summary + Q&A (demo mode) --------------------------------------- #
    summary = ai.summarize(txt_text)
    check("Summary produced", len(summary) > 0)

    answer = ai.answer_question(txt_text, "What will the sales team adopt?")
    check("Q&A produced", "format" in answer.lower() or len(answer) > 0)

    # 4. Cleaning ----------------------------------------------------------- #
    cleaned, report = clean.clean_dataframe(sales)
    check("Cleaning removed duplicate/empty rows", len(cleaned) < len(sales))
    check("Cleaning report generated", len(report) >= 2)
    check("Columns standardized", "order_id" in cleaned.columns)
    print("    cleaning report:")
    for line in report:
        print("      -", line)

    # 5. Dashboard ---------------------------------------------------------- #
    charts = dashboard.build_dashboard(cleaned)
    check("Charts built", len(charts) >= 1)

    # 6. Database + export -------------------------------------------------- #
    database.clear_history()
    database.log_event("test", "smoke test run")
    hist = database.get_history()
    check("History logged", len(hist) == 1)

    csv_bytes = database.to_csv_bytes(cleaned)
    check("CSV export bytes", len(csv_bytes) > 0)

    xlsx_bytes = database.to_excel_bytes(cleaned)
    check("Excel export bytes (xlsx header)", xlsx_bytes[:2] == b"PK")

    print("\nAll smoke tests passed ✅")


if __name__ == "__main__":
    main()
