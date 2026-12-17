# 🧭 DataPilot — Dataset Intelligence Studio

DataPilot is a free, open-source dataset analysis and preparation workspace built with Python, pandas, Plotly and Streamlit.

It is designed to do more than remove duplicates: it profiles a dataset, surfaces explainable data-quality findings, explores distributions and correlations, answers a useful subset of natural-language questions during the server-side session, and exports cleaned data with an audit trail.

## Live app

https://datacleaner-vkvsxf9hmc3kvfk7seuhjh.streamlit.app

## What it does

### Understand your dataset
- Upload CSV, Excel (.xlsx/.xls) and JSON files.
- Instantly inspect row/column counts, completeness, memory use and exact duplicates.
- Generate a column dictionary with data types, missingness, uniqueness and sample values.
- Calculate numeric descriptive statistics.
- Flag potential numeric outliers using the 1.5 × IQR rule.

### Ask your data
The built-in DataPilot assistant answers common questions using pandas calculations on the Streamlit Cloud server during the current session:
- How many rows or columns are in this dataset?
- Which columns contain missing values?
- Are there duplicate rows?
- What is the average, median or total of a numeric field?
- What are the highest and lowest values?
- Which numeric fields have the strongest correlation?

This is transparent, deterministic local analysis, not a hosted large language model. It requires no API key and does not pretend to provide unrestricted conversational AI.

### Discover patterns
- Numeric distributions and box plots.
- Row-order trend views.
- Category frequency charts.
- Numeric correlation heatmaps.

### Clean and prepare
- Normalise column names and whitespace.
- Optional lower/title/upper text casing.
- Convert selected numeric-looking text columns.
- Remove exact duplicates and fully empty rows.
- Keep, fill, or remove missing values.
- Keep, clip or remove IQR outliers.
- Preview the result before exporting.

### Export and audit
- Download cleaned CSV.
- Download an Excel workbook with data, column profile, outlier scan and cleaning log.
- Download a JSON audit report.

## Privacy and limitations

The app does not call a paid AI API. Dataset analysis and question answering run through Python and pandas in the Streamlit app process. A public hosted app still receives the uploaded file for processing; do not upload confidential, personal, regulated or otherwise sensitive datasets unless you are authorised and have assessed the hosting/privacy requirements.

Statistical outliers are flags, not proof of errors. Correlation does not establish causation. Natural-language question answering supports a defined set of common analytical questions and is not a general-purpose LLM.

## Security

See [SECURITY.md](SECURITY.md) for implemented upload/export protections, deployment limitations, and a production security checklist. The app now includes a shared-password gate configured through Streamlit secrets. Prefer Streamlit Community Cloud's native private-app sharing with named email invitations. Uploaded data is processed on the hosting server during the session; do not submit sensitive data.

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

## Deploy on Streamlit Community Cloud

1. Push the repository to GitHub.
2. Visit https://share.streamlit.io/ and sign in with GitHub.
3. Create an app from this repository, branch `main`, file `app.py`.
4. Deploy. Streamlit installs dependencies from `requirements.txt`.

Free hosting quotas and availability are controlled by Streamlit and may change.

## Tests

```bash
pytest -q
```

## Project structure

- `app.py` — Streamlit interface and visual analytics
- `cleaner.py` — cleaning, profiling and local question-answering engine
- `tests/test_cleaner.py` — unit tests
- `requirements.txt` — Python dependencies
