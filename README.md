# 🧭 DataPilot — Dataset Intelligence Studio

DataPilot is a free dataset analysis and preparation tool built with Python, pandas, Plotly and Streamlit.

It helps you understand data quality, explore patterns, clean datasets and export results with an audit trail.

## Try the app

[Open DataPilot](https://datacleaner-vkvsxf9hmc3kvfk7seuhjh.streamlit.app)

## Features

### Understand your dataset
- Upload CSV, Excel (.xlsx/.xls) and JSON files.
- View row and column counts, completeness, memory use and duplicate rows.
- Generate a column profile with data types, missing values, unique values and sample values.
- Review descriptive statistics and potential numeric outliers.

### Ask questions about your data
Ask common questions such as:
- How many rows or columns are in the dataset?
- Which columns contain missing values?
- Are there duplicate rows?
- What is the average, median or total of a numeric column?
- What are the highest and lowest values?
- Which numeric columns are most strongly correlated?

Answers are calculated with Python and pandas. This feature does not require an external AI API and supports a defined set of data-analysis questions.

### Explore patterns
- Numeric distributions and box plots.
- Row-order trend views.
- Category frequency charts.
- Numeric correlation heatmaps.

### Clean and prepare data
- Normalise column names and whitespace.
- Change text casing.
- Convert selected numeric-looking text columns.
- Remove duplicate rows and fully empty rows.
- Keep, fill or remove missing values.
- Keep, clip or remove potential IQR outliers.
- Preview changes before exporting.

### Export results
- Download cleaned data as CSV.
- Download an Excel workbook with the cleaned data, column profile, outlier scan and cleaning log.
- Download a JSON audit report.

## Privacy and responsible use

Uploaded files are sent to the hosting service for processing. Do not upload confidential, personal, regulated or otherwise sensitive data unless you are authorised to do so and have reviewed the hosting provider's privacy and security terms.

The app's question-answering feature uses predefined Python and pandas calculations; it is not a general-purpose AI assistant. Statistical outliers are indicators for review, and correlation does not establish causation.

## Run locally

Python 3.10 or newer is recommended.

```bash
python -m venv .venv
```

Activate the environment:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

Install dependencies and start the app:

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local URL shown in the terminal (usually http://localhost:8501).

## Run tests

```bash
pytest -q
```

## Project structure

- `app.py` — Streamlit application
- `cleaner.py` — data profiling, cleaning and question-answering logic
- `security.py` — upload and export validation helpers
- `tests/` — automated tests
- `requirements.txt` — Python dependencies
