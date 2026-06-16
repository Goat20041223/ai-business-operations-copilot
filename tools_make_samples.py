"""Generate the sample files shipped in sample_data/.

Run once:  python tools_make_samples.py
Creates a messy CSV, a clean Excel file, a TXT memo, and a PDF report so
every upload type in the app can be tested out of the box.
"""

import os

import pandas as pd

HERE = os.path.dirname(__file__)
OUT = os.path.join(HERE, "sample_data")
os.makedirs(OUT, exist_ok=True)


def make_messy_sales_csv():
    """Intentionally messy so the cleaning tab has something to fix."""
    rows = [
        {"Order ID ": "1001", "Customer Name": " Alice Brown ", "Region": "north",
         "Amount": "$1,200", "Status": "Paid"},
        {"Order ID ": "1002", "Customer Name": "Bob Lee", "Region": "South",
         "Amount": "950", "Status": "paid"},
        {"Order ID ": "1002", "Customer Name": "Bob Lee", "Region": "South",
         "Amount": "950", "Status": "paid"},  # duplicate row
        {"Order ID ": "1003", "Customer Name": "Carla Diaz", "Region": "North",
         "Amount": "$2,500", "Status": "Pending"},
        {"Order ID ": "1004", "Customer Name": "  Dan Kim", "Region": "west",
         "Amount": "", "Status": "Pending"},   # missing amount
        {"Order ID ": "", "Customer Name": "", "Region": "", "Amount": "",
         "Status": ""},                         # fully empty row
        {"Order ID ": "1005", "Customer Name": "Eve Stone", "Region": "East",
         "Amount": "1,750", "Status": "Paid"},
    ]
    df = pd.DataFrame(rows)
    df["Notes"] = None  # a fully empty column
    df.to_csv(os.path.join(OUT, "sample_sales.csv"), index=False)


def make_employees_excel():
    df = pd.DataFrame({
        "employee_id": [1, 2, 3, 4, 5],
        "name": ["Alice Brown", "Bob Lee", "Carla Diaz", "Dan Kim", "Eve Stone"],
        "department": ["Sales", "Engineering", "Sales", "Support", "Engineering"],
        "salary": [62000, 88000, 59000, 47000, 91000],
        "years": [3, 5, 2, 1, 6],
    })
    df.to_excel(os.path.join(OUT, "sample_employees.xlsx"), index=False)


def make_memo_txt():
    text = (
        "Quarterly Operations Memo\n\n"
        "This quarter the operations team focused on reducing manual data entry. "
        "We introduced an automated pipeline that reads incoming spreadsheets, "
        "cleans them, and produces a standard report. The pipeline cut routine "
        "processing time significantly and reduced formatting errors.\n\n"
        "Key points:\n"
        "The sales team will adopt the new export format starting next month. "
        "Support tickets related to broken files dropped after the rollout. "
        "Engineering will add a dashboard so managers can track progress weekly. "
        "Our next goal is to connect an AI assistant that can answer questions "
        "about uploaded documents and summarize long reports automatically.\n"
    )
    with open(os.path.join(OUT, "sample_memo.txt"), "w", encoding="utf-8") as fh:
        fh.write(text)


def make_report_pdf():
    """Build a simple PDF report with reportlab (no internet needed)."""
    try:
        from reportlab.lib.pagesizes import LETTER
        from reportlab.lib.units import inch
        from reportlab.pdfgen import canvas
    except ImportError:
        print("reportlab not installed - skipping PDF. (pip install reportlab)")
        return

    path = os.path.join(OUT, "sample_report.pdf")
    c = canvas.Canvas(path, pagesize=LETTER)
    width, height = LETTER
    y = height - inch

    c.setFont("Helvetica-Bold", 18)
    c.drawString(inch, y, "Business Operations Report")
    y -= 0.5 * inch

    c.setFont("Helvetica", 11)
    lines = [
        "Summary: The automation project improved data quality and saved time",
        "across the operations team during the last quarter.",
        "",
        "Highlights:",
        "- File processing was standardized into a single clean workflow.",
        "- Duplicate and empty rows are now removed automatically.",
        "- Reports are exported to CSV and Excel for stakeholders.",
        "- A dashboard shows trends and missing data at a glance.",
        "",
        "Next steps:",
        "- Connect a real AI model for richer summaries and Q&A.",
        "- Schedule weekly report generation.",
    ]
    for line in lines:
        c.drawString(inch, y, line)
        y -= 0.28 * inch

    c.showPage()
    c.save()


if __name__ == "__main__":
    make_messy_sales_csv()
    make_employees_excel()
    make_memo_txt()
    make_report_pdf()
    print("Sample files written to", OUT)
    for name in sorted(os.listdir(OUT)):
        print(" -", name)
