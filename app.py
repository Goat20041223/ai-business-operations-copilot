"""AI Business Operations Copilot - Streamlit app.

Run with:
    streamlit run app.py

The heavy lifting lives in the `ai_copilot` package. This file is only the
user interface: upload a file in the sidebar, then move through the tabs.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from ai_copilot import ai, clean, dashboard, database, extract

st.set_page_config(page_title="AI Business Operations Copilot", page_icon="🤖", layout="wide")

# Make sure the database/tables exist before anything else.
database.init_db()

# Session state keeps data alive as the user clicks around the tabs.
state = st.session_state
state.setdefault("filename", None)
state.setdefault("text", "")
state.setdefault("raw_df", None)
state.setdefault("clean_df", None)
state.setdefault("duplicates_removed", None)


# --------------------------------------------------------------------------- #
# Sidebar - upload + AI status
# --------------------------------------------------------------------------- #
with st.sidebar:
    st.title("🤖 Ops Copilot")
    st.caption("Upload a document or spreadsheet to begin.")

    uploaded = st.file_uploader(
        "Upload PDF, TXT, CSV, or Excel",
        type=["pdf", "txt", "csv", "xlsx", "xls"],
    )

    if uploaded is not None and uploaded.name != state.filename:
        state.filename = uploaded.name
        try:
            state.text = extract.extract_text(uploaded, uploaded.name)
        except Exception as exc:
            state.text = ""
            st.error(f"Could not read text: {exc}")

        if extract.is_table(uploaded.name):
            try:
                state.raw_df = extract.load_dataframe(uploaded, uploaded.name)
                state.clean_df = None
            except Exception as exc:
                state.raw_df = None
                st.error(f"Could not read table: {exc}")
        else:
            state.raw_df = None
            state.clean_df = None

        database.log_event("upload", uploaded.name)
        st.success(f"Loaded {uploaded.name}")

    st.divider()
    st.markdown(f"**AI mode:** {ai.current_mode()}")
    if not ai.is_api_configured():
        st.caption("Set AI_API_KEY to use a real model. Demo mode works offline.")


# --------------------------------------------------------------------------- #
# Main area
# --------------------------------------------------------------------------- #
st.title("AI Business Operations Copilot")
st.write(
    "A small toolkit that reads your files, answers questions about them, "
    "cleans spreadsheets, charts the data, and exports a report."
)

if state.filename is None:
    st.info("👈 Upload a file in the sidebar, or try one from the `sample_data/` folder.")
    st.stop()

tab_doc, tab_clean, tab_dash, tab_report, tab_history = st.tabs(
    ["📄 Documents", "🧹 Data Cleaning", "📊 Dashboard", "📤 Report Export", "🕓 History"]
)


# ---- Documents: extraction + summary + Q&A -------------------------------- #
with tab_doc:
    st.subheader("Extracted text")
    if state.text:
        st.text_area("Document text", state.text, height=200)
    else:
        st.warning("No text was extracted from this file.")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Summary")
        if st.button("Summarize document"):
            summary = ai.summarize(state.text)
            database.log_event("summary", state.filename)
            st.write(summary)

    with col2:
        st.subheader("Ask a question")
        question = st.text_input("Your question about the document")
        if st.button("Get answer"):
            # Pass the table (if this file is a spreadsheet) so questions about
            # columns, rows, or missing values are answered cleanly.
            table_df = state.clean_df if state.clean_df is not None else state.raw_df
            answer = ai.answer_question(state.text, question, df=table_df)
            database.log_event("qa", question)
            st.write(answer)


# ---- Data cleaning -------------------------------------------------------- #
with tab_clean:
    if state.raw_df is None:
        st.info("Upload a CSV or Excel file to use the cleaning tools.")
    else:
        st.subheader("Original data")
        st.dataframe(state.raw_df, use_container_width=True)

        st.subheader("Cleaning options")
        c1, c2, c3 = st.columns(3)
        opts = {
            "standardize_columns": c1.checkbox("Tidy column names", True),
            "strip_whitespace": c1.checkbox("Trim spaces", True),
            "standardize_categories": c1.checkbox("Standardize category text", True),
            "drop_empty": c2.checkbox("Drop empty rows/cols", True),
            "drop_duplicates": c2.checkbox("Remove duplicates", True),
            "fix_numbers": c3.checkbox("Fix number columns", True),
            "fill_missing": c3.checkbox("Fill missing values", False),
            "fill_strategy": "blank",
        }

        if st.button("Clean data"):
            # Count duplicate rows up front so the dashboard can report it.
            if opts["drop_duplicates"]:
                state.duplicates_removed = int(state.raw_df.duplicated().sum())
            else:
                state.duplicates_removed = None

            cleaned, report = clean.clean_dataframe(state.raw_df, opts)
            state.clean_df = cleaned
            database.log_event("clean", state.filename)
            st.success("Done!")
            for line in report:
                st.write("• " + line)

        if state.clean_df is not None:
            st.subheader("Cleaned data")
            st.dataframe(state.clean_df, use_container_width=True)


# ---- Dashboard ------------------------------------------------------------ #
with tab_dash:
    active = state.clean_df if state.clean_df is not None else state.raw_df
    if active is None:
        st.info("Upload a CSV or Excel file to see charts.")
    else:
        result = dashboard.build_dashboard(
            active, context={"duplicates_removed": state.duplicates_removed}
        )
        metrics = result["metrics"]
        charts = result["charts"]

        # --- summary metric tiles ---
        st.subheader("Summary")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total rows", f"{metrics['total_rows']:,}")

        if metrics["total_revenue"] is not None:
            m2.metric(
                f"Total {metrics['revenue_column']}",
                f"{metrics['total_revenue']:,.0f}",
            )
        else:
            m2.metric("Total columns", f"{metrics['total_columns']:,}")

        m3.metric("Missing cells", f"{metrics['missing_cells']:,}")

        dupes = metrics["duplicates_removed"]
        m4.metric("Duplicate rows removed", "—" if dupes is None else f"{dupes:,}")

        # --- column overview ---
        st.subheader("Column overview")
        st.dataframe(clean.quick_profile(active), use_container_width=True)

        # --- charts ---
        st.subheader("Charts")
        cols = st.columns(min(len(charts), 3))
        for i, (title, fig) in enumerate(charts):
            with cols[i % len(cols)]:
                st.pyplot(fig)


# ---- Report export -------------------------------------------------------- #
with tab_report:
    active = state.clean_df if state.clean_df is not None else state.raw_df
    if active is None:
        st.info("Upload a CSV or Excel file to export a report.")
    else:
        which = "cleaned" if state.clean_df is not None else "original"
        st.write(f"Exporting the **{which}** table ({active.shape[0]} rows).")

        st.download_button(
            "⬇️ Download CSV",
            data=database.to_csv_bytes(active),
            file_name="report.csv",
            mime="text/csv",
        )
        st.download_button(
            "⬇️ Download Excel",
            data=database.to_excel_bytes(active),
            file_name="report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )


# ---- History -------------------------------------------------------------- #
with tab_history:
    st.subheader("Recent activity")
    st.caption("Stored locally in data/copilot.db (SQLite).")
    history = database.get_history()
    if history.empty:
        st.write("No activity yet.")
    else:
        st.dataframe(history, use_container_width=True)
    if st.button("Clear history"):
        database.clear_history()
        st.rerun()
