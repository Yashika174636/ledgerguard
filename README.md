# LedgerGuard

LedgerGuard is a beginner-friendly transaction validation and risk scoring
demo. It combines readable validation rules, a scikit-learn model trained on
generated example data, a FastAPI backend, a Streamlit CSV dashboard, and a
SQLite audit log.

> **Learning/demo project:** the sample data and model are synthetic. This
> project is not a payment processor or a production fraud-detection system.
> Add authentication, authorization, privacy controls, operational monitoring,
> and a model trained and reviewed for your real use case before deployment.

## What it does

- Checks transaction IDs for duplicates.
- Flags amounts above $10,000, unusually large amounts compared with an
  account's recent median or supplied average, and more than five transactions
  already recorded for an account in the previous hour.
- Uses a scikit-learn logistic-regression pipeline to calculate a risk score
  from engineered amount, account, velocity, and time features.
- Saves every assessed transaction to SQLite, including rejected transactions.
- Provides API endpoints to validate a transaction, browse audit records, and
  check service health.
- Provides a Streamlit page to submit a CSV and download the results.

## Project files

```text
ledgerguard/
├── .gitignore
├── README.md
├── requirements.txt
├── ledgerguard/
│   ├── __init__.py
│   ├── api.py
│   ├── dashboard.py
│   ├── models.py
│   ├── risk_model.py
│   ├── storage.py
│   ├── train_model.py
│   └── validator.py
└── tests/
    ├── test_api.py
    └── test_validator.py
```

## Setup

Run these commands from the project root. Python 3.10 or newer is recommended.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell prevents environment activation, either allow it for the current
terminal or run the environment's Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Start the API

From the project root, run:

```powershell
python -m uvicorn ledgerguard.api:app --reload
```

The API is available at `http://127.0.0.1:8000`. Interactive API
documentation is at `http://127.0.0.1:8000/docs`.

### Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Check whether the API is responding. |
| `POST` | `/transactions/validate` | Validate and score one transaction. |
| `GET` | `/audit` | Read newest audit records. |

`GET /audit` accepts `limit` (1-500), `offset` (0 or greater), and optional
`account_id` query parameters.

Example request:

```json
{
  "transaction_id": "txn-1001",
  "account_id": "acct-42",
  "amount": 125.5,
  "currency": "USD",
  "merchant_category": "groceries",
  "account_avg_amount": 90,
  "account_age_days": 420,
  "is_international": false
}
```

`valid` is false when a rule fires or the model risk score is at least `0.75`.
Every successfully parsed transaction is written to the audit table.

## Start the dashboard

Keep the API running in one terminal. Open another terminal at the project
root, activate the same environment, then run:

```powershell
python -m streamlit run ledgerguard/dashboard.py
```

Upload a CSV with these required columns:

```text
transaction_id,account_id,amount
```

Optional columns are `currency`, `merchant_category`, `timestamp`,
`account_avg_amount`, `account_age_days`, and `is_international`. The dashboard
sends each row to the API and lets you download a results CSV.

## Train/evaluate the example model

The app trains its scoring pipeline from deterministic synthetic data when the
API starts. To print holdout metrics (ROC-AUC, precision, recall, and F1), run:

```powershell
python -m ledgerguard.train_model
```

These metrics measure performance on the generated teaching data only; they
should not be interpreted as real-world fraud-detection performance.

## Run tests

```powershell
python -m pytest
```

Tests use a temporary SQLite database and do not write into the default `data`
folder.

## SQLite database location

By default, the API creates `data/ledgerguard.db` in the current working
directory. Set `LEDGERGUARD_DB_PATH` to use another SQLite file. For example,
in PowerShell:

```powershell
$env:LEDGERGUARD_DB_PATH = ".\data\local-demo.db"
```

## Beginner walkthrough

1. `models.py` describes and validates the incoming transaction fields.
2. `storage.py` reads past activity and saves each result in SQLite.
3. `validator.py` contains the small, editable rule checks.
4. `risk_model.py` builds synthetic training examples, engineers features,
   trains the model, and calculates a risk probability.
5. `api.py` connects validation, model scoring, storage, and HTTP endpoints.
6. `dashboard.py` reads a CSV, calls the API, and displays downloadable
   results.
