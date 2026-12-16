"""Streamlit interface for the Data Cleaner project."""
from __future__ import annotations

import io
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from cleaner import clean_dataset, profile_dataset

st.set_page_config(page_title="Data Cleaner Pro", page_icon="🧹", layout="wide")
st.markdown("""
<style>
.block-container{max-width:1450px;padding-top:1.5rem}
.hero{padding:1.5rem 1.8rem;border-radius:16px;background:linear-gradient(120deg,#12304a,#246b86);color:white;margin-bottom:1rem}
.hero h1{color:white;margin:0}.hero p{opacity:.9;margin:.35rem 0 0}
div[data-testid="stMetric"]{border:1px solid rgba(128,128,128,.25);padding:12px;border-radius:12px}
</style>
""", unsafe_allow_html=True)
st.markdown('<div class="hero"><h1>🧹 Data Cleaner Pro</h1><p>Clean, inspect, understand and export datasets — all in one workspace.</p></div>', unsafe_allow_html=True)


def read_data(upload):
    name = upload.name.lower()
    if name.endswith(".csv"):
        raw = upload.getvalue()
        for enc in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
            try:
                return pd.read_csv(io.BytesIO(raw), encoding=enc)
            except UnicodeDecodeError:
                pass
        raise ValueError("Unsupported CSV encoding. Save the file as UTF-8 and retry.")
    if name.endswith(".xlsx"):
        return pd.read_excel(upload, engine="openpyxl")
    if name.endswith(".xls"):
        return pd.read_excel(upload)
    if name.endswith(".json"):
        return pd.read_json(upload)
    raise ValueError("Supported formats: CSV, XLSX, XLS and JSON.")


def to_excel_bytes(df):
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Cleaned Data")
    return buffer.getvalue()


with st.sidebar:
    st.header("⚙️ Cleaning controls")
    uploaded = st.file_uploader("Upload dataset", type=["csv", "xlsx", "xls", "json"])
    sample = st.button("Load sample dataset", use_container_width=True)
    st.divider()
    text_case = st.selectbox("Text formatting", ["Keep as is", "lower", "title", "upper"])
    missing_label = st.selectbox("Missing values", ["Keep missing values", "Drop rows with missing values", "Drop columns with missing values", "Fill numeric mean / text mode", "Fill with custom value"])
    fill_value = st.text_input("Custom fill value", value="Unknown")
    duplicates = st.checkbox("Remove duplicate rows", True)
    convert_types = st.checkbox("Auto-detect dates and numbers", True)
    remove_empty = st.checkbox("Remove completely empty rows", True)
    outlier_label = st.selectbox("Numeric outliers (IQR)", ["Keep", "Clip to IQR limits", "Remove affected rows"])
    st.caption("Privacy: this app does not intentionally save uploaded files. Avoid uploading sensitive data to a public deployment.")

if "sample_loaded" not in st.session_state:
    st.session_state.sample_loaded = False
if sample:
    st.session_state.sample_loaded = True
if uploaded is not None:
    st.session_state.sample_loaded = False

raw_df, source_name = None, None
try:
    if uploaded is not None:
        raw_df, source_name = read_data(uploaded), uploaded.name
    elif st.session_state.sample_loaded:
        sample_path = Path(__file__).parent / "sample_messy_data.csv"
        if sample_path.exists():
            raw_df, source_name = pd.read_csv(sample_path), sample_path.name
        else:
            raw_df = pd.DataFrame({"Customer Name":["  aman ","RITA","Aman"],"Amount":["₹1,200","500","₹1,200"],"Order Date":["05-10-2026","06-10-2026","05-10-2026"],"City":["Delhi","Mumbai","Delhi"]})
            source_name = "sample_data.csv"
except Exception as exc:
    st.error(f"Could not read the dataset: {exc}")
    st.stop()

if raw_df is None:
    st.info("Upload a CSV, Excel or JSON file, or load the sample dataset to begin.")
    st.markdown("**Workflow:** Upload → Profile → Clean → Compare → Export")
    st.stop()
if raw_df.empty or raw_df.shape[1] == 0:
    st.warning("The selected file contains no usable rows or columns.")
    st.stop()
if raw_df.shape[1] > 300:
    st.warning("This dataset has more than 300 columns. Consider selecting a smaller subset for best performance.")

missing_map = {
    "Keep missing values":"keep",
    "Drop rows with missing values":"drop_rows",
    "Drop columns with missing values":"drop_columns",
    "Fill numeric mean / text mode":"fill_mean",
    "Fill with custom value":"fill_value",
}
outlier_map = {"Keep":"keep","Clip to IQR limits":"clip","Remove affected rows":"remove"}
case = None if text_case == "Keep as is" else text_case
clean_df, report = clean_dataset(
    raw_df, text_case=case, drop_duplicates=duplicates,
    missing_strategy=missing_map[missing_label], fill_value=fill_value,
    convert_types=convert_types, remove_empty_rows=remove_empty,
    outlier_strategy=outlier_map[outlier_label],
)
profile = profile_dataset(raw_df)

st.caption(f"Source: **{source_name}** · {raw_df.shape[0]:,} rows × {raw_df.shape[1]:,} columns")
t1,t2,t3,t4,t5 = st.tabs(["📊 Overview","🧽 Cleaned data","↔️ Before & after","🔎 Column profile","🧾 Cleaning log"])
with t1:
    a,b,c,d,e = st.columns(5)
    a.metric("Original rows", f"{report['rows_in']:,}")
    b.metric("Cleaned rows", f"{report['rows_out']:,}", delta=f"{report['rows_out']-report['rows_in']:,}")
    c.metric("Duplicates found", f"{report['duplicates_found']:,}")
    d.metric("Missing cells left", f"{report['missing_after']:,}")
    e.metric("Completeness", f"{report['quality_score']:.1f}%")
    left,right = st.columns(2)
    with left:
        st.subheader("Missing values by column")
        miss = raw_df.isna().sum().sort_values(ascending=False)
        miss = miss[miss > 0]
        if not miss.empty:
            fig = px.bar(x=miss.index.astype(str), y=miss.values, labels={"x":"Column","y":"Missing cells"})
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.success("No missing values detected in the original dataset.")
    with right:
        st.subheader("Numeric distribution")
        numeric_cols = clean_df.select_dtypes(include="number").columns.tolist()
        if numeric_cols:
            chosen = st.selectbox("Choose numeric column", numeric_cols)
            fig = px.histogram(clean_df, x=chosen, nbins=30, title=f"Distribution of {chosen}")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No numeric columns available for a distribution chart.")
    st.subheader("Dataset snapshot")
    st.write({"Memory (MB)":profile["memory_mb"],"Original missing cells":profile["missing_cells"],"Original duplicate rows":profile["duplicate_rows"]})
with t2:
    st.dataframe(clean_df, use_container_width=True, hide_index=True)
    st.download_button("⬇️ Download cleaned CSV", clean_df.to_csv(index=False).encode("utf-8-sig"), file_name=f"{Path(source_name).stem}_cleaned.csv", mime="text/csv", type="primary")
    st.download_button("📗 Download cleaned Excel", to_excel_bytes(clean_df), file_name=f"{Path(source_name).stem}_cleaned.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
with t3:
    l,r = st.columns(2)
    with l:
        st.subheader("Original")
        st.dataframe(raw_df, use_container_width=True, hide_index=True, height=430)
    with r:
        st.subheader("Cleaned")
        st.dataframe(clean_df, use_container_width=True, hide_index=True, height=430)
with t4:
    st.subheader("Column-level quality report")
    st.dataframe(report["column_summary"], use_container_width=True, hide_index=True)
    if not profile["numeric_summary"].empty:
        st.subheader("Numeric statistics")
        st.dataframe(profile["numeric_summary"], use_container_width=True, hide_index=True)
with t5:
    for item in report["changes"]:
        st.write("✅", item)
    audit = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_file": source_name,
        "settings": {"text_case":case,"missing_strategy":missing_map[missing_label],"remove_duplicates":duplicates,"convert_types":convert_types,"outlier_strategy":outlier_map[outlier_label]},
        "report": {k:v for k,v in report.items() if k != "column_summary"},
        "changes": report["changes"],
    }
    st.download_button("Download audit log (JSON)", json.dumps(audit, indent=2, default=str), file_name=f"{Path(source_name).stem}_cleaning_audit.json", mime="application/json")
