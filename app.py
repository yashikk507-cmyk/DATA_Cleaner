"""Data Cleaner AI — professional, free, local-rule-based data assistant."""
from __future__ import annotations

import io
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from cleaner import clean_dataset, profile_dataset

st.set_page_config(page_title="Data Cleaner AI", page_icon="🧠", layout="wide")

st.markdown("""
<style>
:root { --accent:#6d8cff; }
.block-container {max-width: 1500px; padding-top: 2rem; padding-bottom: 3rem;}
[data-testid="stAppViewContainer"] {background: #0b1020;}
[data-testid="stHeader"] {background: transparent;}
.hero {padding: 1.8rem 2rem; border:1px solid #263452; border-radius:22px;
background:linear-gradient(120deg,#172544 0%,#263e70 58%,#24566a 100%); margin-bottom:1.2rem;}
.hero h1 {font-size:2.35rem; color:#fff; margin:0; letter-spacing:-1px;}
.hero p {color:#d4def4; margin:.5rem 0 0; font-size:1.05rem;}
.eyebrow {color:#9eb6ff; text-transform:uppercase; letter-spacing:2px; font-size:.72rem; font-weight:700;}
.section {font-size:1.15rem; font-weight:700; margin:.35rem 0 .8rem;}
.panel {background:#111a2e; border:1px solid #263452; border-radius:16px; padding:1rem 1.1rem;}
.insight {background:#14243a; border-left:4px solid #7da2ff; border-radius:10px; padding:.85rem 1rem; margin:.45rem 0;}
.small-muted {color:#9eabc5; font-size:.88rem;}
div[data-testid="stMetric"] {background:#111a2e; border:1px solid #263452; padding:14px; border-radius:14px;}
div[data-testid="stTabs"] button {font-weight:650;}
.stButton>button, .stDownloadButton>button {border-radius:10px; min-height:2.8rem; font-weight:650;}
[data-testid="stFileUploader"] {background:#111a2e; border:1px dashed #52658c; border-radius:14px; padding:.8rem;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <div class="eyebrow">Intelligent data workspace</div>
  <h1>🧠 Data Cleaner AI</h1>
  <p>Understand messy data, get clear recommendations, clean with confidence, and export a quality-ready dataset.</p>
</div>
""", unsafe_allow_html=True)

def read_data(upload):
    name = upload.name.lower()
    raw = upload.getvalue()
    if name.endswith(".csv"):
        for enc in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
            try:
                return pd.read_csv(io.BytesIO(raw), encoding=enc)
            except UnicodeDecodeError:
                continue
        raise ValueError("Could not decode this CSV. Please save it as UTF-8.")
    if name.endswith(".xlsx"):
        return pd.read_excel(io.BytesIO(raw), engine="openpyxl")
    if name.endswith(".xls"):
        return pd.read_excel(io.BytesIO(raw))
    if name.endswith(".json"):
        return pd.read_json(io.BytesIO(raw))
    raise ValueError("Supported formats: CSV, XLSX, XLS and JSON.")

def excel_bytes(df):
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Cleaned Data")
    return buffer.getvalue()

def assistant_insights(df):
    rows, cols = df.shape
    missing = int(df.isna().sum().sum())
    duplicate = int(df.duplicated().sum())
    empty_rows = int(df.isna().all(axis=1).sum())
    text_cols = df.select_dtypes(include=["object", "string"]).columns.tolist()
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    constant_cols = [str(c) for c in df.columns if df[c].nunique(dropna=False) <= 1]
    suggestions = []
    if missing:
        suggestions.append(( "Missing values", f"{missing:,} missing cells detected. Review columns with high missingness and choose a fill or removal strategy.", "Review missing values"))
    if duplicate:
        suggestions.append(("Duplicate records", f"{duplicate:,} duplicate rows detected. Removing exact duplicates may prevent double counting.", "Remove duplicates"))
    if text_cols:
        suggestions.append(("Text consistency", f"{len(text_cols)} text columns can be standardised for whitespace and inconsistent casing.", "Standardise text"))
    if numeric_cols:
        suggestions.append(("Numeric outliers", f"{len(numeric_cols)} numeric columns are available for IQR-based outlier screening. Outliers are flags, not necessarily errors.", "Review outliers"))
    if constant_cols:
        suggestions.append(("Constant columns", "These columns contain only one distinct value: " + ", ".join(constant_cols[:8]) + ". Consider whether they add analytical value.", "Inspect columns"))
    if empty_rows:
        suggestions.append(("Empty records", f"{empty_rows:,} completely empty rows can be removed safely.", "Remove empty rows"))
    if not suggestions:
        suggestions.append(("Healthy dataset", "No obvious missing values or exact duplicate rows were detected. Review the column profile before analysis.", "View profile"))
    return suggestions

# All controls are intentionally in the main page, directly below the title.
st.markdown('<div class="section">01 · Bring in your data</div>', unsafe_allow_html=True)
up_col, demo_col, info_col = st.columns([2.2, 1, 1.25], vertical_alignment="center")
with up_col:
    uploaded = st.file_uploader("Upload a dataset", type=["csv", "xlsx", "xls", "json"], label_visibility="visible")
with demo_col:
    use_sample = st.button("✨ Try demo dataset", use_container_width=True)
with info_col:
    st.markdown('<div class="small-muted">CSV · Excel · JSON<br/>No API key or paid AI service required.</div>', unsafe_allow_html=True)

if "demo_mode" not in st.session_state:
    st.session_state.demo_mode = False
if use_sample:
    st.session_state.demo_mode = True
if uploaded is not None:
    st.session_state.demo_mode = False

raw_df, source_name = None, None
try:
    if uploaded is not None:
        raw_df, source_name = read_data(uploaded), uploaded.name
    elif st.session_state.demo_mode:
        sample_path = Path(__file__).parent / "sample_messy_data.csv"
        if sample_path.exists():
            raw_df, source_name = pd.read_csv(sample_path), sample_path.name
        else:
            raw_df = pd.DataFrame({
                "Customer Name":["  aman ","RITA","Aman","Meera",None],
                "Amount":["₹1,200","500","₹1,200","2,400",None],
                "Order Date":["05-10-2026","06-10-2026","05-10-2026","08-10-2026",None],
                "City":["Delhi","Mumbai","Delhi","Pune",None],
            })
            source_name = "demo_dataset.csv"
except Exception as exc:
    st.error(f"Unable to read this file: {exc}")
    st.stop()

if raw_df is None:
    st.markdown('<div class="panel"><b>Your workspace is ready.</b><br/><span class="small-muted">Upload a file or try the demo dataset to unlock profiling, recommendations, cleaning and exports.</span></div>', unsafe_allow_html=True)
    st.stop()
if raw_df.empty or raw_df.shape[1] == 0:
    st.warning("This file has no usable rows or columns.")
    st.stop()
if raw_df.shape[1] > 500:
    st.warning("This dataset has more than 500 columns. Performance may be reduced.")

profile = profile_dataset(raw_df)
insights = assistant_insights(raw_df)

st.markdown('<div class="section">02 · Dataset intelligence</div>', unsafe_allow_html=True)
m1,m2,m3,m4,m5 = st.columns(5)
m1.metric("Records", f"{len(raw_df):,}")
m2.metric("Columns", f"{raw_df.shape[1]:,}")
m3.metric("Missing cells", f"{profile['missing_cells']:,}")
m4.metric("Duplicate rows", f"{profile['duplicate_rows']:,}")
m5.metric("Memory", f"{profile['memory_mb']:.2f} MB")
st.caption(f"Analysing **{source_name}** · {raw_df.shape[0]:,} rows × {raw_df.shape[1]:,} columns")

left, right = st.columns([1.3, 1], gap="large")
with left:
    st.markdown("#### 🧠 Data Assistant")
    st.caption("Dataset-specific recommendations generated from transparent local analysis — no external AI API.")
    for title, detail, _ in insights:
        st.markdown(f'<div class="insight"><b>{title}</b><br/><span class="small-muted">{detail}</span></div>', unsafe_allow_html=True)
with right:
    st.markdown("#### Data health snapshot")
    completeness = 100.0 if raw_df.size == 0 else max(0, (1 - profile["missing_cells"] / raw_df.size) * 100)
    st.metric("Completeness before cleaning", f"{completeness:.1f}%")
    if profile["missing_by_column"]["missing"].sum() > 0:
        miss = profile["missing_by_column"].sort_values("missing", ascending=False)
        miss = miss[miss["missing"] > 0]
        fig = px.bar(miss, x="column", y="missing", template="plotly_dark", title="Missing values by column")
        fig.update_layout(margin=dict(l=8,r=8,t=45,b=8), height=260, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.success("No missing values detected.")

st.markdown('<div class="section">03 · Configure your cleaning plan</div>', unsafe_allow_html=True)
c1,c2,c3 = st.columns(3)
with c1:
    text_case_label = st.selectbox("Text standardisation", ["Trim and normalise spaces", "Lowercase", "Title Case", "UPPERCASE"])
    text_case = {"Trim and normalise spaces":None,"Lowercase":"lower","Title Case":"title","UPPERCASE":"upper"}[text_case_label]
with c2:
    missing_label = st.selectbox("Missing-value strategy", ["Keep missing values", "Fill numeric mean / text mode", "Drop rows with missing values", "Drop columns with missing values", "Fill with custom value"])
    fill_value = st.text_input("Custom replacement value", "Unknown", disabled=missing_label != "Fill with custom value")
with c3:
    outlier_label = st.selectbox("Numeric outlier strategy", ["Keep and flag only", "Clip to IQR limits", "Remove rows with outliers"])
    duplicates = st.checkbox("Remove exact duplicate rows", value=True)
    convert_types = st.checkbox("Auto-detect dates and numeric text", value=True)
    remove_empty = st.checkbox("Remove completely empty rows", value=True)

missing_map = {
    "Keep missing values":"keep",
    "Fill numeric mean / text mode":"fill_mean",
    "Drop rows with missing values":"drop_rows",
    "Drop columns with missing values":"drop_columns",
    "Fill with custom value":"fill_value",
}
outlier_map = {"Keep and flag only":"keep","Clip to IQR limits":"clip","Remove rows with outliers":"remove"}

clean_df, report = clean_dataset(
    raw_df, text_case=text_case, drop_duplicates=duplicates,
    missing_strategy=missing_map[missing_label], fill_value=fill_value,
    convert_types=convert_types, remove_empty_rows=remove_empty,
    outlier_strategy=outlier_map[outlier_label],
)

st.markdown('<div class="section">04 · Results and export</div>', unsafe_allow_html=True)
r1,r2,r3,r4 = st.columns(4)
r1.metric("Cleaned records", f"{report['rows_out']:,}", delta=f"{report['rows_out']-report['rows_in']:+,}")
r2.metric("Duplicates removed", f"{report['duplicates_removed']:,}")
r3.metric("Missing cells remaining", f"{report['missing_after']:,}")
r4.metric("Final completeness", f"{report['quality_score']:.1f}%")
tab1,tab2,tab3,tab4 = st.tabs(["✨ Cleaned dataset", "↔️ Before & after", "🔎 Column intelligence", "🧾 Audit report"])
with tab1:
    st.dataframe(clean_df, use_container_width=True, hide_index=True, height=420)
    d1,d2 = st.columns(2)
    with d1:
        st.download_button("⬇️ Download cleaned CSV", clean_df.to_csv(index=False).encode("utf-8-sig"), file_name=f"{Path(source_name).stem}_cleaned.csv", mime="text/csv", use_container_width=True)
    with d2:
        st.download_button("📗 Download cleaned Excel", excel_bytes(clean_df), file_name=f"{Path(source_name).stem}_cleaned.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
with tab2:
    b1,b2 = st.columns(2)
    with b1:
        st.markdown("**Original dataset**")
        st.dataframe(raw_df, use_container_width=True, hide_index=True, height=380)
    with b2:
        st.markdown("**Cleaned dataset**")
        st.dataframe(clean_df, use_container_width=True, hide_index=True, height=380)
with tab3:
    st.markdown("**Column-level quality profile**")
    st.dataframe(report["column_summary"], use_container_width=True, hide_index=True)
    if not profile["numeric_summary"].empty:
        st.markdown("**Numeric statistics**")
        st.dataframe(profile["numeric_summary"], use_container_width=True, hide_index=True)
with tab4:
    for change in report["changes"]:
        st.write("✓", change)
    audit = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_file": source_name,
        "settings": {"text_case":text_case,"missing_strategy":missing_map[missing_label],"remove_duplicates":duplicates,"convert_types":convert_types,"outlier_strategy":outlier_map[outlier_label]},
        "report": {k:v for k,v in report.items() if k != "column_summary"},
        "assistant_recommendations": [{"title":x[0],"detail":x[1]} for x in insights],
    }
    st.download_button("Download full audit report (JSON)", json.dumps(audit, indent=2, default=str), file_name=f"{Path(source_name).stem}_quality_report.json", mime="application/json")
st.caption("Privacy-first design: files are processed in your active app session. This demo does not send data to an external AI API. Avoid uploading confidential or regulated information to a public hosted app.")
