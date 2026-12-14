"""Streamlit dashboard for uploading and reviewing transaction CSV files."""

import pandas as pd
import requests
import streamlit as st

DEFAULT_API_URL = "http://127.0.0.1:8000"
REQUIRED_COLUMNS = {"transaction_id", "account_id", "amount"}

st.set_page_config(page_title="LedgerGuard", layout="wide")
st.title("LedgerGuard")
st.caption("Upload transactions to run validation rules and ML risk scoring.")

api_url = st.sidebar.text_input("API URL", value=DEFAULT_API_URL).rstrip("/")
uploaded_file = st.file_uploader("Choose a transaction CSV", type=["csv"])

if uploaded_file is not None:
    try:
        transactions = pd.read_csv(uploaded_file)
    except (UnicodeDecodeError, pd.errors.ParserError) as error:
        st.error(f"Could not read this CSV: {error}")
        st.stop()

    missing_columns = REQUIRED_COLUMNS - set(transactions.columns)
    if missing_columns:
        st.error(
            "CSV is missing required columns: "
            + ", ".join(sorted(missing_columns))
        )
        st.stop()

    st.write(f"Loaded {len(transactions)} transaction(s).")
    st.dataframe(transactions.head(10), use_container_width=True)

    if st.button("Validate transactions", type="primary"):
        results = []
        progress = st.progress(0)
        for index, row in transactions.iterrows():
            record = {
                key: None if pd.isna(value) else value
                for key, value in row.to_dict().items()
            }
            response = None
            try:
                response = requests.post(
                    f"{api_url}/transactions/validate",
                    json=record,
                    timeout=10,
                )
                response.raise_for_status()
                results.append(response.json())
            except requests.RequestException as error:
                detail = str(error)
                if response is not None:
                    try:
                        detail = response.json().get("detail", detail)
                    except ValueError:
                        pass
                results.append(
                    {
                        "transaction_id": record.get("transaction_id", ""),
                        "valid": False,
                        "risk_score": None,
                        "flags": [f"api_error: {detail}"],
                        "message": "API request failed.",
                    }
                )
            progress.progress((index + 1) / max(len(transactions), 1))

        results_frame = pd.DataFrame(results)
        st.subheader("Validation results")
        st.dataframe(results_frame, use_container_width=True)

        valid_count = int(results_frame["valid"].fillna(False).sum())
        flagged_count = len(results_frame) - valid_count
        left, right = st.columns(2)
        left.metric("Passed", valid_count)
        right.metric("Flagged or failed", flagged_count)

        st.download_button(
            "Download results as CSV",
            data=results_frame.to_csv(index=False).encode("utf-8"),
            file_name="ledgerguard_results.csv",
            mime="text/csv",
        )
else:
    st.info(
        "CSV needs transaction_id, account_id, and amount columns. "
        "Optional columns include currency, merchant_category, timestamp, "
        "account_avg_amount, account_age_days, and is_international."
    )
