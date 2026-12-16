# 🧹 Data Cleaner Pro

A free, open-source data cleaning and profiling web app built with Python, pandas, Streamlit and Plotly.

## Features
- Import CSV, Excel (.xlsx/.xls) and JSON datasets
- Standardise column names and whitespace in text fields
- Optional lower/title/upper text formatting
- Detect numeric-looking text and date/time columns
- Find and optionally remove duplicate rows
- Missing-value strategies: keep, drop rows, drop columns, fill numeric mean/text mode, or custom fill
- Detect numeric outliers with the IQR rule; keep, clip or remove affected rows
- Dataset overview, completeness score, missing-value chart and numeric distribution chart
- Before/after comparison and column-level profile
- Export cleaned CSV and Excel plus a downloadable JSON audit log
- Built-in sample dataset

## Run locally
Python 3.10+ is recommended.

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit (normally http://localhost:8501).

## Deploy free on Streamlit Community Cloud
1. Push this repository to GitHub.
2. Visit https://share.streamlit.io/ and sign in with GitHub.
3. Choose **Create app**, select this repository, branch `main`, and file `app.py`.
4. Deploy. The app installs dependencies from `requirements.txt`.

Free hosting quotas and availability are controlled by Streamlit and can change. Uploaded data is processed by the hosted app while the session is active; do not upload confidential or sensitive datasets to a public deployment.

## Tests
Run:

```bash
pytest -q
```

## Project structure
- `app.py` — Streamlit user interface
- `cleaner.py` — reusable cleaning and profiling functions
- `tests/test_cleaner.py` — unit tests
- `sample_messy_data.csv` — demo dataset
- `requirements.txt` — Python dependencies

## Cleaning notes
- Column names are normalised to lowercase snake_case; duplicate names receive a numeric suffix.
- Date parsing uses day-first interpretation for ambiguous dates, which is often appropriate for Indian date formats. Verify ambiguous dates in important datasets.
- Numeric conversion is automatic only when at least 80% of non-empty values in a text column parse as numbers.
- Outlier detection uses the 1.5 × IQR rule on numeric columns. It is a statistical heuristic, not proof that a value is erroneous.
