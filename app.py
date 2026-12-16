"""DataCleaner — a high-contrast, accessible data-quality workspace."""
from __future__ import annotations

import io
from datetime import datetime

import numpy as np
import pandas as pd
import streamlit as st

from cleaner import clean_dataset, profile_dataset

st.set_page_config(page_title="DataCleaner — Clean data with confidence", page_icon="▦", layout="wide")

# ---------- Visual system: high contrast, restrained colour, accessible focus ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=IBM+Plex+Mono:wght@400;500;600&display=swap');
:root{
 --page:#F4F6FA;--surface:#FFFFFF;--ink:#111827;--muted:#4B5563;--subtle:#6B7280;
 --line:#D7DDE7;--accent:#4338CA;--accent-hover:#3730A3;--accent-soft:#EEF2FF;
 --green:#166534;--green-bg:#DCFCE7;--amber:#92400E;--amber-bg:#FEF3C7;
 --red:#991B1B;--red-bg:#FEE2E2;--navy:#111827;
}
html,body,[class*="css"]{font-family:'DM Sans',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:var(--ink)}
[data-testid="stAppViewContainer"]{background:var(--page);color:var(--ink)}
[data-testid="stHeader"]{background:rgba(244,246,250,.96)}
.block-container{max-width:1600px;padding:1.25rem 2rem 3rem}
[data-testid="stSidebar"]{background:#111827;border-right:1px solid #273449}
[data-testid="stSidebar"] *{color:#F9FAFB}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p{color:#D1D5DB}
h1,h2,h3,h4{color:#111827!important;letter-spacing:-.035em}
p,li,label,[data-testid="stCaptionContainer"]{color:#374151}
small,.muted{color:#4B5563!important}
.brandbar{display:flex;align-items:center;justify-content:space-between;gap:16px;background:#fff;border:1px solid #D7DDE7;border-radius:16px;padding:14px 20px;margin-bottom:18px;box-shadow:0 2px 8px rgba(15,23,42,.04)}
.brand{display:flex;align-items:center;gap:11px;font-weight:800;font-size:1.08rem;color:#111827}
.brandmark{width:34px;height:34px;border-radius:10px;background:#4338CA;color:white;display:grid;place-items:center;font-weight:800}
.brandmeta{font-size:.82rem;color:#4B5563;font-weight:600}
.eyebrow{font-size:.72rem;letter-spacing:.12em;text-transform:uppercase;color:#4338CA;font-weight:800}
.hero{background:#111827;color:#fff;border-radius:18px;padding:26px 30px;margin:0 0 18px;box-shadow:0 10px 26px rgba(15,23,42,.13)}
.hero h1{color:#fff!important;font-size:clamp(1.8rem,3vw,2.65rem);line-height:1.08;margin:.45rem 0 .55rem}
.hero p{color:#E5E7EB!important;margin:0;max-width:760px;line-height:1.6}
.panel{background:#fff;border:1px solid #D7DDE7;border-radius:14px;padding:16px 17px;box-shadow:0 2px 8px rgba(15,23,42,.035);margin-bottom:12px}
.panel-title{font-size:.94rem;font-weight:800;color:#111827;margin-bottom:8px}
.kicker{font-size:.73rem;text-transform:uppercase;letter-spacing:.09em;color:#4B5563;font-weight:800}
.step{display:flex;align-items:center;gap:10px;padding:10px 11px;border-radius:10px;margin:5px 0;color:#374151;font-weight:650;font-size:.9rem}
.step.active{background:#EEF2FF;color:#312E81;border:1px solid #C7D2FE}
.step.done{color:#166534}
.stepnum{height:25px;width:25px;display:grid;place-items:center;border-radius:50%;background:#E5E7EB;color:#374151;font-size:.75rem;font-weight:800}
.step.active .stepnum{background:#4338CA;color:white}
.step.done .stepnum{background:#DCFCE7;color:#166534}
.score-card{display:flex;align-items:center;gap:15px;padding:14px;background:#fff;border:1px solid #D7DDE7;border-radius:14px}
.score-ring{width:76px;height:76px;border-radius:50%;display:grid;place-items:center;background:conic-gradient(#4338CA var(--score),#E5E7EB 0);position:relative;flex:none}
.score-ring:before{content:'';position:absolute;inset:7px;border-radius:50%;background:#fff}
.score-ring span{position:relative;font-size:1.15rem;font-weight:800;color:#111827}
.score-label{font-size:.78rem;color:#4B5563;font-weight:700}
.score-desc{font-size:.9rem;color:#111827;font-weight:800;margin-top:3px}
.health{height:6px;background:#E5E7EB;border-radius:20px;overflow:hidden;margin-top:5px}
.health>span{display:block;height:100%;background:#4338CA}
.typebadge{display:inline-block;padding:3px 7px;border-radius:6px;background:#EEF2FF;color:#312E81;font-size:.68rem;font-weight:800}
.status{display:inline-block;padding:4px 8px;border-radius:7px;font-size:.72rem;font-weight:800}
.good{background:#DCFCE7;color:#166534}.warn{background:#FEF3C7;color:#92400E}.bad{background:#FEE2E2;color:#991B1B}
div[data-testid="stMetric"]{background:#fff;border:1px solid #D7DDE7;border-radius:12px;padding:13px 15px;box-shadow:0 2px 7px rgba(15,23,42,.035)}
[data-testid="stMetricLabel"]{color:#4B5563!important;font-weight:700}
[data-testid="stMetricValue"]{color:#111827!important;font-weight:800}
.stButton>button,.stDownloadButton>button{background:#4338CA;color:#fff;border:1px solid #4338CA;border-radius:9px;min-height:2.55rem;font-weight:750}
.stButton>button:hover,.stDownloadButton>button:hover{background:#3730A3;color:#fff;border-color:#3730A3}
.stButton>button:focus-visible,.stDownloadButton>button:focus-visible,button:focus-visible{outline:3px solid #A5B4FC!important;outline-offset:2px!important}
.stButton>button[kind="secondary"]{background:#fff;color:#312E81;border:1px solid #A5B4FC}
.stButton>button[kind="secondary"]:hover{background:#EEF2FF;color:#312E81}
[data-testid="stFileUploader"]{background:#fff;border:2px dashed #818CF8;border-radius:14px;padding:14px}
[data-testid="stFileUploader"] section{background:#fff}
[data-testid="stDataFrame"],[data-testid="stTable"]{border:1px solid #D7DDE7;border-radius:10px;overflow:hidden}
[data-testid="stTabs"] button{color:#374151;font-weight:750}
[data-testid="stTabs"] button[aria-selected="true"]{color:#312E81;background:#EEF2FF}
input,textarea,[data-baseweb="select"]>div{color:#111827!important}
hr{border-color:#D7DDE7!important}
code,pre{font-family:'IBM Plex Mono',monospace}
div[data-testid="stAlert"]{border-radius:10px}
footer{visibility:hidden}
@media(max-width:900px){.block-container{padding:1rem .8rem 2rem}.brandbar{padding:12px}.hero{padding:22px 20px}}
</style>
""", unsafe_allow_html=True)


def read_upload(upload):
    raw = upload.getvalue()
    name = upload.name.lower()
    if name.endswith(".csv"):
        for encoding in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
            try:
                return pd.read_csv(io.BytesIO(raw), encoding=encoding)
            except UnicodeDecodeError:
                continue
    if name.endswith((".xlsx", ".xls")):
        return pd.read_excel(io.BytesIO(raw))
    if name.endswith(".json"):
        return pd.read_json(io.BytesIO(raw))
    raise ValueError("Please upload a CSV, Excel or JSON file.")


def score_quality(frame):
    if frame.empty or frame.size == 0:
        return 0
    missing_rate = float(frame.isna().sum().sum()) / frame.size
    duplicate_rate = float(frame.duplicated().sum()) / max(len(frame), 1)
    penalties = missing_rate * 55 + duplicate_rate * 30
    return max(0, min(100, round(100 - penalties)))


def column_health(frame, column):
    series = frame[column]
    missing = float(series.isna().mean() * 100) if len(series) else 0
    duplicate = float(series.duplicated().sum() / max(len(series), 1) * 100)
    invalid = 0.0
    if pd.api.types.is_numeric_dtype(series):
        numeric = pd.to_numeric(series, errors="coerce")
        invalid = float((numeric.isna() & series.notna()).mean() * 100) if len(series) else 0
    elif series.dtype == "object" or str(series.dtype).startswith("str"):
        text = series.dropna().astype(str)
        invalid = float(text.str.strip().eq("").mean() * 100) if len(text) else 0
    return missing, duplicate, invalid


def apply_action(frame, column, action, value=None):
    out = frame.copy()
    if action == "Trim whitespace":
        if column in out and (out[column].dtype == "object" or str(out[column].dtype).startswith("str")):
            out[column] = out[column].astype("string").str.strip().str.replace(r"\\s+", " ", regex=True)
    elif action == "Fix case":
        if column in out and (out[column].dtype == "object" or str(out[column].dtype).startswith("str")):
            out[column] = out[column].astype("string").str.strip().str.title()
    elif action == "Change type":
        if column in out:
            parsed = pd.to_numeric(out[column].astype("string").str.replace(r"[^0-9.\\-]", "", regex=True), errors="coerce")
            if parsed.notna().sum() > 0:
                out[column] = parsed
    elif action == "Fill missing with mean":
        parsed = pd.to_numeric(out[column], errors="coerce")
        if parsed.notna().any():
            out[column] = parsed.fillna(parsed.mean())
    elif action == "Fill missing with median":
        parsed = pd.to_numeric(out[column], errors="coerce")
        if parsed.notna().any():
            out[column] = parsed.fillna(parsed.median())
    elif action == "Fill missing with mode":
        modes = out[column].mode(dropna=True)
        if not modes.empty:
            out[column] = out[column].fillna(modes.iloc[0])
    elif action == "Remove outliers":
        parsed = pd.to_numeric(out[column], errors="coerce")
        valid = parsed.dropna()
        if len(valid) >= 4:
            q1, q3 = valid.quantile([.25, .75])
            iqr = q3 - q1
            if iqr > 0:
                keep = parsed.between(q1 - 1.5 * iqr, q3 + 1.5 * iqr) | parsed.isna()
                out = out.loc[keep].copy()
    elif action == "Drop column":
        out = out.drop(columns=[column])
    return out.reset_index(drop=True)


def record_change(new_frame, description):
    st.session_state.undo_stack.append(st.session_state.current.copy(deep=True))
    st.session_state.redo_stack.clear()
    st.session_state.current = new_frame.copy(deep=True)
    st.session_state.history.append({"time": datetime.now().strftime("%H:%M:%S"), "action": description})


def init_data(frame, filename):
    st.session_state.original = frame.copy(deep=True)
    st.session_state.current = frame.copy(deep=True)
    st.session_state.undo_stack = []
    st.session_state.redo_stack = []
    st.session_state.history = []
    st.session_state.filename = filename
    st.session_state.selected_column = str(frame.columns[0]) if len(frame.columns) else None
    st.session_state.loaded = True


# ---------- Header ----------
st.markdown("""
<div class="brandbar">
 <div class="brand"><div class="brandmark">D</div>DataCleaner <span style="color:#6B7280;font-weight:500">/ Workspace</span></div>
 <div class="brandmeta">PRIVATE DATA WORKSPACE &nbsp; · &nbsp; FREE · NO API KEY</div>
</div>
""", unsafe_allow_html=True)

if "loaded" not in st.session_state:
    st.session_state.loaded = False

# ---------- Upload / empty state ----------
if not st.session_state.loaded:
    st.markdown("""
    <div class="hero">
      <div class="eyebrow" style="color:#C7D2FE">DATA QUALITY WORKSPACE</div>
      <h1>Make messy data<br>decision-ready.</h1>
      <p>Find missing values, duplicates and inconsistent fields. Review every suggested fix, clean with confidence, and export a transparent result.</p>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("### Start with a dataset")
    up_col, sample_col = st.columns([2.2, 1], gap="large")
    with up_col:
        uploaded = st.file_uploader("Drag a file here or browse", type=["csv", "xlsx", "xls", "json"], help="CSV, XLSX, XLS or JSON · processed by the Python app")
    with sample_col:
        st.markdown('<div class="panel"><div class="panel-title">Prefer to explore first?</div><p style="color:#4B5563;font-size:.9rem">Load the included messy transactions dataset and see the cleaning workflow in action.</p></div>', unsafe_allow_html=True)
        use_sample = st.button("Load sample dataset", use_container_width=True)
    if uploaded is not None:
        try:
            frame = read_upload(uploaded)
            if frame.empty or frame.shape[1] == 0:
                st.error("This file has no usable rows or columns.")
            else:
                init_data(frame, uploaded.name)
                st.rerun()
        except Exception as exc:
            st.error(f"Could not read this file: {exc}")
    if use_sample:
        try:
            frame = pd.read_csv("sample_messy_data.csv")
            init_data(frame, "sample_messy_data.csv")
            st.rerun()
        except Exception as exc:
            st.error(f"Sample data could not be loaded: {exc}")
    st.markdown("---")
    a, b, c = st.columns(3)
    a.markdown('<div class="panel"><div class="panel-title">01 · Inspect</div><p style="color:#4B5563">See missing data, duplicates, unusual values and column types.</p></div>', unsafe_allow_html=True)
    b.markdown('<div class="panel"><div class="panel-title">02 · Clean</div><p style="color:#4B5563">Preview suggested transformations before you apply them.</p></div>', unsafe_allow_html=True)
    c.markdown('<div class="panel"><div class="panel-title">03 · Export</div><p style="color:#4B5563">Download a clean CSV or Excel file and keep your original intact.</p></div>', unsafe_allow_html=True)
    st.stop()

# ---------- Workspace state ----------
current = st.session_state.current
original = st.session_state.original
profile = profile_dataset(current)
quality = score_quality(current)
missing_cells = int(current.isna().sum().sum())
duplicates = int(current.duplicated().sum())
selected = st.session_state.get("selected_column")
if selected not in current.columns:
    selected = str(current.columns[0]) if len(current.columns) else None
    st.session_state.selected_column = selected

# ---------- Top actions ----------
top_left, top_mid, top_right = st.columns([2.1, 2, 2.1], vertical_alignment="center")
with top_left:
    st.markdown(f"**{st.session_state.filename}**")
    st.caption(f"{len(current):,} rows · {current.shape[1]:,} columns · {current.memory_usage(deep=True).sum()/1048576:.2f} MB")
with top_mid:
    undo_col, redo_col, view_col = st.columns(3)
    with undo_col:
        if st.button("↶ Undo", disabled=not st.session_state.undo_stack, use_container_width=True):
            st.session_state.redo_stack.append(current.copy(deep=True))
            st.session_state.current = st.session_state.undo_stack.pop()
            st.rerun()
    with redo_col:
        if st.button("↷ Redo", disabled=not st.session_state.redo_stack, use_container_width=True):
            st.session_state.undo_stack.append(current.copy(deep=True))
            st.session_state.current = st.session_state.redo_stack.pop()
            st.rerun()
    with view_col:
        view_mode = st.selectbox("View", ["After", "Before"], label_visibility="collapsed")
with top_right:
    export_frame = current if view_mode == "After" else original
    st.download_button("↓ Download clean CSV", export_frame.to_csv(index=False).encode("utf-8-sig"), file_name="datacleaner_cleaned.csv" if view_mode == "After" else "datacleaner_original.csv", mime="text/csv", use_container_width=True)

# ---------- Score + KPI strip ----------
score_col, metrics_col = st.columns([1.1, 2.8], gap="medium")
with score_col:
    st.markdown(f"""
    <div class="score-card">
      <div class="score-ring" style="--score:{quality*3.6}deg"><span>{quality}</span></div>
      <div><div class="score-label">DATA QUALITY SCORE</div><div class="score-desc">{'Excellent shape' if quality>=90 else 'Needs attention' if quality<65 else 'Getting there'}</div><div style="font-size:.76rem;color:#4B5563">Based on missing values & duplicates</div></div>
    </div>""", unsafe_allow_html=True)
with metrics_col:
    m1,m2,m3,m4 = st.columns(4)
    m1.metric("Rows", f"{len(current):,}")
    m2.metric("Columns", f"{current.shape[1]:,}")
    m3.metric("Missing cells", f"{missing_cells:,}")
    m4.metric("Duplicate rows", f"{duplicates:,}")

# ---------- Main three-column workspace ----------
st.markdown("")
left, centre, right = st.columns([0.78, 2.8, 1.12], gap="medium")
with left:
    st.markdown('<div class="panel-title">WORKFLOW</div>', unsafe_allow_html=True)
    steps = [("1","Upload",True),("2","Inspect",True),("3","Clean",bool(st.session_state.history)),("4","Export",False)]
    for number, label, done in steps:
        active = (label == "Clean" and bool(st.session_state.history)) or (label == "Inspect" and not st.session_state.history)
        cls = "active" if active else ("done" if done else "")
        glyph = "✓" if done and not active else number
        st.markdown(f'<div class="step {cls}"><span class="stepnum">{glyph}</span><span>{label}</span></div>', unsafe_allow_html=True)
    st.markdown("---")
    st.markdown('<div class="kicker">QUALITY CHECKS</div>', unsafe_allow_html=True)
    for label, value in [("Missing values", missing_cells),("Duplicate rows",duplicates)]:
        css = "bad" if value else "good"
        status = f"{value:,} found" if value else "Clear"
        st.markdown(f'<div style="margin:10px 0"><div style="font-size:.82rem;font-weight:700;color:#111827">{label}</div><span class="status {css}">{status}</span></div>', unsafe_allow_html=True)
    if st.button("Start over", use_container_width=True, type="secondary"):
        st.session_state.loaded = False
        for key in ["original","current","undo_stack","redo_stack","history","filename","selected_column"]:
            st.session_state.pop(key, None)
        st.rerun()

with centre:
    st.markdown("### Dataset preview")
    st.caption("Select a column header in the right panel to inspect its quality and suggested fixes.")
    shown = original if view_mode == "Before" else current
    # Health strip above the table keeps quality signals visible without cluttering cell values.
    health_cols = st.columns(min(max(len(shown.columns), 1), 4))
    for idx, col in enumerate(list(shown.columns)[:4]):
        miss, dup, invalid = column_health(shown, col)
        with health_cols[idx]:
            st.markdown(f'<div style="font-size:.78rem;font-weight:800;color:#111827;overflow-wrap:anywhere">{col}</div><div class="health"><span style="width:{max(0,100-miss):.1f}%"></span></div><div style="font-size:.68rem;color:#4B5563">{miss:.0f}% missing</div>', unsafe_allow_html=True)
    if len(shown.columns) > 4:
        st.caption(f"+ {len(shown.columns)-4} more columns · select any column in the inspector")
    st.dataframe(shown.head(1000), use_container_width=True, height=490, hide_index=True)
    st.caption(f"Showing {min(len(shown),1000):,} of {len(shown):,} rows.")

with right:
    st.markdown("### Column inspector")
    if selected is not None and selected in current.columns:
        series = current[selected]
        miss, dup, invalid = column_health(current, selected)
        chosen = st.selectbox("Selected column", list(current.columns), index=list(current.columns).index(selected), key="column_picker")
        if chosen != st.session_state.selected_column:
            st.session_state.selected_column = chosen
            st.rerun()
        st.markdown(f'<span class="typebadge">{str(series.dtype).upper()}</span>', unsafe_allow_html=True)
        x1,x2 = st.columns(2)
        x1.metric("Missing", f"{int(series.isna().sum()):,}")
        x2.metric("Unique", f"{series.nunique(dropna=True):,}")
        st.markdown(f'<div class="kicker">COLUMN HEALTH</div><div style="margin:8px 0;font-size:.82rem;color:#374151">Missing <b>{miss:.1f}%</b></div><div class="health"><span style="width:{100-miss}%"></span></div><div style="margin:8px 0;font-size:.82rem;color:#374151">Repeated values <b>{dup:.1f}%</b></div><div class="health"><span style="width:{100-dup}%"></span></div><div style="margin:8px 0;font-size:.82rem;color:#374151">Blank / invalid <b>{invalid:.1f}%</b></div><div class="health"><span style="width:{100-invalid}%"></span></div>', unsafe_allow_html=True)
        st.markdown("**Suggested fixes**")
        text_col = series.dtype == "object" or str(series.dtype).startswith("str") or str(series.dtype) == "string"
        numeric_col = pd.api.types.is_numeric_dtype(series)
        actions = []
        if series.isna().any():
            if numeric_col:
                actions += ["Fill missing with mean", "Fill missing with median"]
            actions += ["Fill missing with mode"]
        if text_col:
            actions += ["Trim whitespace", "Fix case", "Change type"]
        if numeric_col:
            actions += ["Remove outliers"]
        actions += ["Drop column"]
        for action in actions:
            if st.button(action, key=f"fix_{action}_{chosen}", use_container_width=True, type="secondary"):
                updated = apply_action(st.session_state.current, chosen, action)
                record_change(updated, f"{action} · {chosen}")
                st.rerun()
        with st.expander("Preview values"):
            st.dataframe(series.head(8).to_frame(), use_container_width=True)
    else:
        st.info("No columns available to inspect.")

# ---------- Auto-clean preview / apply ----------
st.markdown("---")
auto_left, auto_right = st.columns([1.1, 2.4], gap="large")
with auto_left:
    st.markdown("### Auto-clean")
    st.write("Apply safe defaults after reviewing exactly what will change.")
    auto_clicked = st.button("Preview recommended clean", use_container_width=True)
with auto_right:
    suggested, suggested_report = clean_dataset(current)
    st.markdown('<div class="panel"><div class="panel-title">Recommended safe actions</div><p style="color:#374151;margin:0">Trim whitespace · standardise column names · remove exact duplicate rows · remove fully empty rows · preserve missing values and outliers.</p></div>', unsafe_allow_html=True)
    st.caption(f"Preview: {len(current):,} → {len(suggested):,} rows · {suggested_report['duplicates_removed']:,} duplicate rows would be removed.")
if auto_clicked:
    st.session_state.show_auto_preview = True
if st.session_state.get("show_auto_preview", False):
    with st.expander("Review auto-clean preview", expanded=True):
        st.dataframe(suggested.head(30), use_container_width=True, hide_index=True)
        st.write("Changes:")
        for change in suggested_report["changes"]:
            st.write("•", change)
        apply_col, cancel_col = st.columns(2)
        with apply_col:
            if st.button("Apply recommended fixes", type="primary", use_container_width=True):
                record_change(suggested, "Applied recommended auto-clean")
                st.session_state.show_auto_preview = False
                st.rerun()
        with cancel_col:
            if st.button("Cancel preview", use_container_width=True):
                st.session_state.show_auto_preview = False
                st.rerun()

# ---------- History and export ----------
hist_col, export_col = st.columns([1.2, 1.8], gap="large")
with hist_col:
    st.markdown("### Cleaning history")
    if st.session_state.history:
        for item in reversed(st.session_state.history[-8:]):
            st.markdown(f'<div class="panel" style="padding:10px 12px;margin-bottom:7px"><div style="font-size:.7rem;color:#6B7280">{item["time"]}</div><div style="font-weight:700;color:#111827;font-size:.86rem">{item["action"]}</div></div>', unsafe_allow_html=True)
    else:
        st.info("Your changes will appear here. Use Undo to step back.")
with export_col:
    st.markdown("### Export clean data")
    st.write("Your original upload stays unchanged. Export the current cleaned version whenever you're ready.")
    csv_bytes = current.to_csv(index=False).encode("utf-8-sig")
    xlsx_buffer = io.BytesIO()
    with pd.ExcelWriter(xlsx_buffer, engine="openpyxl") as writer:
        current.to_excel(writer, index=False, sheet_name="Cleaned Data")
        profile_dataset(current)["column_profile"].to_excel(writer, index=False, sheet_name="Column Profile")
        pd.DataFrame({"Action": [h["action"] for h in st.session_state.history]}).to_excel(writer, index=False, sheet_name="Cleaning History")
    dl1, dl2 = st.columns(2)
    with dl1:
        st.download_button("Download CSV", csv_bytes, "datacleaner_cleaned.csv", "text/csv", use_container_width=True)
    with dl2:
        st.download_button("Download Excel", xlsx_buffer.getvalue(), "datacleaner_cleaned.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)

st.markdown("---")
st.caption("DataCleaner uses explainable pandas operations, not a paid cloud AI model. Data uploaded to this hosted app is processed by its server. Avoid uploading confidential or regulated information. Outlier removal can discard valid observations; review changes before applying them.")
