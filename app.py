"""DataPilot — a free dataset intelligence studio. No paid AI/API required."""
from __future__ import annotations
import io, json, html
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from cleaner import clean_dataset, profile_dataset, answer_question
from security import validate_upload, validate_file_content, validate_dataframe_size, safe_export_dataframe, MAX_CSV_ROWS

st.set_page_config(page_title="DataPilot | Dataset Intelligence", page_icon="🧭", layout="wide")

import hashlib
import hmac

MAX_UPLOADS_PER_SESSION = 5
MAX_LARGE_UPLOADS_PER_SESSION = 2
LARGE_UPLOAD_THRESHOLD = 5 * 1024 * 1024


def require_login():
    """Shared-password gate. Prefer PBKDF2 hash + salt; plain secret is supported for easy setup."""
    if st.session_state.get("authenticated") is True:
        return
    try:
        auth_config = st.secrets["auth"]
        expected_hash = str(auth_config.get("password_hash", "")).strip().lower()
        salt_hex = str(auth_config.get("password_salt", "")).strip()
        configured_password = str(auth_config.get("password", ""))
        if expected_hash and salt_hex:
            salt = bytes.fromhex(salt_hex)
            if len(salt) < 16 or len(expected_hash) != 64:
                raise ValueError("Invalid authentication secret format.")
            auth_mode = "pbkdf2"
        elif configured_password:
            auth_mode = "plain"
        else:
            raise ValueError("Missing authentication password.")
    except Exception:
        st.error("DataPilot access is not configured. Ask the app owner to configure Streamlit secrets.")
        st.stop()
    st.title("DataPilot · Sign in")
    st.caption("Enter the access password provided by the app owner.")
    with st.form("login_form", clear_on_submit=True):
        password = st.text_input("Access password", type="password")
        submitted = st.form_submit_button("Unlock DataPilot", type="primary")
    if submitted:
        attempts = int(st.session_state.get("login_attempts", 0))
        if attempts >= 5:
            st.error("Too many attempts in this session. Start a new session or contact the app owner.")
        else:
            if auth_mode == "pbkdf2":
                candidate = hashlib.pbkdf2_hmac(
                    "sha256", password.encode("utf-8"), salt, 600_000
                ).hex()
                valid_password = hmac.compare_digest(candidate, expected_hash)
            else:
                valid_password = hmac.compare_digest(password, configured_password)
            if valid_password:
                st.session_state["authenticated"] = True
                st.session_state["login_attempts"] = 0
                st.rerun()
            else:
                st.session_state["login_attempts"] = attempts + 1
                st.error("Incorrect password.")
    st.stop()


def enforce_session_upload_quota(file_bytes: bytes, filename: str) -> None:
    """Best-effort per-session abuse limits; not a substitute for platform controls."""
    digest = hashlib.sha256(filename.encode("utf-8") + b":" + file_bytes).hexdigest()
    seen = st.session_state.setdefault("seen_uploads", [])
    if digest in seen:
        return
    if len(seen) >= MAX_UPLOADS_PER_SESSION:
        raise ValueError("This session has reached its upload limit. Start a new session later.")
    large_count = int(st.session_state.get("large_upload_count", 0))
    if len(file_bytes) > LARGE_UPLOAD_THRESHOLD and large_count >= MAX_LARGE_UPLOADS_PER_SESSION:
        raise ValueError("This session allows up to two uploads larger than 5 MB.")
    seen.append(digest)
    if len(file_bytes) > LARGE_UPLOAD_THRESHOLD:
        st.session_state["large_upload_count"] = large_count + 1


require_login()
if st.button("Sign out", key="sign_out"):
    st.session_state["authenticated"] = False
    st.rerun()
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@400;500;600;700;800&display=swap');
:root{color-scheme:dark;--bg:#080d1b;--panel:#111d32;--panel2:#171f31;--text:#f3f4f8;--muted:#9ba3b5;--line:#263650;--red:#d83f52;--blue:#79a5ff}
html,body,[class*="css"]{font-family:'DM Sans',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:var(--text)}
[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:#080d1b!important;color:var(--text)!important}
[data-testid="stHeader"]{background:rgba(8,13,27,.94);backdrop-filter:blur(14px)}
.block-container{max-width:1480px;padding:1.25rem 2rem 4rem}
[data-testid="stSidebar"]{display:none}
.hero{position:relative;overflow:hidden;padding:2.5rem 2.7rem;border:1px solid #263a5b;border-radius:25px;background:linear-gradient(118deg,#101a2e 0%,#172b4b 58%,#203e69 100%);box-shadow:0 18px 50px rgba(0,0,0,.24);margin:.35rem 0 1.8rem;color:white}
.hero:after{content:"";position:absolute;width:360px;height:360px;right:-90px;top:-190px;border-radius:50%;background:radial-gradient(circle,rgba(111,153,255,.34),transparent 68%);pointer-events:none}
.hero .tag{display:inline-flex;align-items:center;gap:8px;padding:7px 12px;border:1px solid #3a4d6b;border-radius:999px;background:rgba(255,255,255,.06);font-size:.68rem;letter-spacing:1.5px;text-transform:uppercase;color:#cbd8f3;font-weight:800}
.hero h1{font-family:'Manrope',sans-serif;font-size:clamp(2.3rem,5vw,3.8rem);line-height:1.05;letter-spacing:-2px;color:#fff;margin:1rem 0 .7rem;font-weight:800}
.hero p{max-width:700px;color:#c3cddd;font-size:1.04rem;line-height:1.65;margin:0}
.section{font-family:'Manrope',sans-serif;font-size:1.35rem;font-weight:800;letter-spacing:-.45px;margin:1.6rem 0 .85rem;color:#f2f3f7}
.muted,[data-testid="stCaption"]{color:#9ba3b5!important;font-size:.9rem;line-height:1.6}
div[data-testid="stMetric"]{background:#111d32;border:1px solid #263a59;border-radius:18px;padding:17px;box-shadow:0 9px 24px rgba(0,0,0,.16)}
[data-testid="stMetricLabel"]{color:#aeb8ca!important;font-weight:650}
[data-testid="stMetricValue"]{color:#f4f6fb!important;font-family:'Manrope',sans-serif;font-weight:800}
.insight{background:#111f35;border:1px solid #294064;border-left:5px solid #79a5ff;border-radius:18px;padding:17px 18px;margin:9px 0;box-shadow:0 7px 22px rgba(0,0,0,.14);color:#f1f3f8}
div[data-testid="stTabs"]{background:transparent;border-bottom:1px solid #28364b;padding:5px 0 10px}
div[data-testid="stTabs"] button{font-weight:650;border-radius:10px 10px 0 0;padding:10px 12px;color:#c2c8d3}
div[data-testid="stTabs"] button[aria-selected="true"]{color:#ed5264;border-bottom:3px solid #ed5264;background:transparent}
.stButton>button,.stDownloadButton>button{border:0;border-radius:16px;min-height:3rem;font-weight:750;background:#d64052;color:white;box-shadow:0 8px 20px rgba(214,64,82,.18);transition:transform .18s ease,filter .18s ease}
.stButton>button:hover,.stDownloadButton>button:hover{border:0;color:white;filter:brightness(1.08);transform:translateY(-1px)}
.stButton>button:focus,.stDownloadButton>button:focus{color:white;border:0}
[data-testid="stFileUploader"]{background:#111d32;border:1.5px dashed #405579;border-radius:18px;padding:15px}
[data-testid="stFileUploader"] section{background:transparent}
[data-testid="stFileUploader"] button{border-radius:10px}
.stTextInput input,.stTextArea textarea,.stSelectbox div[data-baseweb="select"]>div,.stNumberInput input{border-radius:12px!important;border:1px solid #485064!important;background:#2c2b28!important;color:#f4f4f5!important}
.stTextInput input::placeholder,.stTextArea textarea::placeholder{color:#a1a1aa!important}
.stTextInput input:focus,.stTextArea textarea:focus{border-color:#789fff!important;box-shadow:0 0 0 3px rgba(121,165,255,.13)!important}
[data-testid="stDataFrame"],[data-testid="stTable"]{border:1px solid #3b3b3b;border-radius:15px;overflow:hidden}
[data-testid="stAlert"]{border-radius:14px;background:#111f35;color:#f4f5f8}
[data-testid="stMarkdownContainer"] p,[data-testid="stMarkdownContainer"] li{color:inherit}
hr{border-color:#29364b!important}
footer{visibility:hidden}
@media(max-width:760px){.block-container{padding:1rem .85rem 2.5rem}.hero{padding:1.8rem 1.25rem;border-radius:20px}.hero h1{letter-spacing:-1.5px}.hero p{font-size:.96rem}.section{font-size:1.2rem}}
</style>
""",unsafe_allow_html=True)
st.markdown("""
<div class="hero">
 <div class="tag">✦ DATA INTELLIGENCE · SESSION-BASED ANALYSIS</div>
 <h1>Meet your data,<br>in a whole new light.</h1>
 <p>Clean with confidence. Discover what matters. Turn messy spreadsheets into decision-ready insights — all in one beautifully simple workspace.</p>
</div>
""",unsafe_allow_html=True)

def load_file(file):
    raw = file.getvalue()
    name = Path(file.name).name.lower()
    validate_upload(name, raw)
    validate_file_content(name, raw)
    enforce_session_upload_quota(raw, name)
    try:
        if name.endswith(".csv"):
            last_error = None
            for enc in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
                try:
                    return pd.read_csv(
                        io.BytesIO(raw), encoding=enc, engine="c",
                        on_bad_lines="error", low_memory=True,
                        nrows=MAX_CSV_ROWS + 1,
                    )
                except UnicodeDecodeError as exc:
                    last_error = exc
            raise ValueError("CSV encoding is not supported.") from last_error
        if name.endswith(".xlsx"):
            # pandas' openpyxl reader already enables read_only and data_only.
            return pd.read_excel(
                io.BytesIO(raw), engine="openpyxl",
                nrows=MAX_CSV_ROWS + 1,
            )
        if name.endswith(".xls"):
            return pd.read_excel(
                io.BytesIO(raw), engine="xlrd", nrows=MAX_CSV_ROWS + 1,
            )
        if name.endswith(".json"):
            return pd.read_json(
                io.BytesIO(raw), typ="frame", encoding="utf-8",
                convert_dates=False, precise_float=True,
            )
        raise ValueError("Supported file types are CSV, XLSX, XLS and JSON.")
    except Exception:
        raise ValueError(
            "This file could not be parsed safely. It may be corrupted, malformed or unsupported."
        ) from None

def safe_profile(df):
    try:
        return profile_dataset(df)
    except Exception:
        st.error("We couldn't safely analyse this dataset. Try a smaller or simpler file.")
        st.stop()


def safe_clean(df, **options):
    try:
        return clean_dataset(df, **options)
    except Exception:
        st.error("The selected cleaning options could not be applied safely to this dataset.")
        st.stop()


def safe_answer(df, question):
    try:
        return answer_question(df, question)
    except Exception:
        st.error("We couldn't answer that question for this dataset.")
        return


def safe_excel_export(df, profile, report):
    try:
        return excel_export(df, profile, report)
    except Exception:
        st.error("We couldn't prepare the Excel workbook safely. Try exporting the cleaned CSV instead.")
        st.stop()


def excel_export(df, profile, report):
    b=io.BytesIO()
    with pd.ExcelWriter(b,engine="openpyxl") as w:
        safe_export_dataframe(df).to_excel(w,index=False,sheet_name="Data")
        safe_export_dataframe(profile["column_profile"]).to_excel(w,index=False,sheet_name="Column Profile")
        safe_export_dataframe(profile["outlier_summary"]).to_excel(w,index=False,sheet_name="Outliers")
        safe_export_dataframe(pd.DataFrame({"Action":report["changes"]})).to_excel(w,index=False,sheet_name="Cleaning Log")
    return b.getvalue()

# Controls live in the main page, never in a sidebar.
st.markdown('<div class="section">Start with your dataset</div>',unsafe_allow_html=True)
u,d,privacy=st.columns([2.1,1,1.2],vertical_alignment="center")
with u: upload=st.file_uploader("Drop a CSV, Excel or JSON file (max 25 MB)",type=["csv","xlsx","xls","json"], max_upload_size=25)
with d: demo=st.button("✨ Explore demo data",use_container_width=True)
with privacy: st.markdown('<div class="muted">Server-side session processing<br/>No app-level file storage<br/>CSV · XLSX · XLS · JSON</div>',unsafe_allow_html=True)
if "demo" not in st.session_state: st.session_state.demo=False
if demo: st.session_state.demo=True
if upload is not None: st.session_state.demo=False
df = None
source = "synthetic_demo_data"
try:
    if upload is not None:
        df = load_file(upload)
        source = Path(upload.name).name
    elif st.session_state.demo:
        # Fabricated teaching data only: no real names, accounts or transaction records.
        df = pd.DataFrame({
            "sample_id": [f"SAMPLE-{i:03d}" for i in range(1, 13)],
            "category": ["Alpha", "Beta", "Gamma", "Alpha", "Beta", "Gamma",
                         "Alpha", "Beta", "Gamma", "Alpha", "Beta", "Gamma"],
            "region": ["North", "South", "East", "West"] * 3,
            "rating": [3, 4, 2, 5, None, 3, 4, 1, 5, 2, 4, 3],
            "duration_days": [4, 7, 3, 8, 5, 6, 4, 120, 7, None, 5, 6],
            "status": ["complete", "complete", "pending", "complete", "pending",
                       "complete", "pending", "complete", "complete", "pending",
                       "complete", "complete"],
        })
        df.loc[11, "category"] = " alpha "
        df.loc[10, "region"] = None
except ValueError as exc:
    st.error(str(exc))
    st.stop()
except Exception:
    st.error("We couldn't safely read that file. Check that it is valid, supported and within the upload limits.")
    st.stop()

if df is None:
    st.markdown('<div class="insight"><b>What DataPilot does</b><br/><span class="muted">Unlike a basic cleaner, DataPilot profiles your dataset, detects quality risks, flags statistical outliers, explains patterns, answers common data questions and exports a documented cleaning workflow.</span></div>',unsafe_allow_html=True)
    st.stop()
try:
    validate_dataframe_size(df)
except ValueError as exc:
    st.error(str(exc)); st.stop()
# Avoid duplicate column labels causing ambiguous pandas operations.
if df.columns.duplicated().any():
    df.columns=[f"{c}_{i+1}" if list(df.columns).count(c)>1 else c for i,c in enumerate(df.columns)]
profile=safe_profile(df)
st.caption(f"Analysing **{source}** · {len(df):,} rows × {df.shape[1]:,} columns")
st.markdown('<div class="section">Your dataset at a glance</div>',unsafe_allow_html=True)
a,b,c,d,e=st.columns(5)
a.metric("Rows",f"{len(df):,}"); b.metric("Columns",f"{df.shape[1]:,}")
c.metric("Completeness",f"{profile['completeness']:.1f}%")
d.metric("Duplicate rows",f"{profile['duplicate_rows']:,}")
e.metric("Potential outliers",f"{int(profile['outlier_summary']['outliers'].sum()) if not profile['outlier_summary'].empty else 0:,}")
# Deterministic, explainable findings.
findings=[]
if profile["missing_cells"]:
    worst=profile["missing_by_column"].sort_values("missing",ascending=False).iloc[0]
    findings.append(("🔴 Data gaps",f"{profile['missing_cells']:,} missing cells. Most affected: {html.escape(str(worst['column']))} ({int(worst['missing'])} missing; {worst['missing_pct']:.1f}%).","Review missing-value strategy"))
if profile["duplicate_rows"]:
    findings.append(("🟠 Repeated records",f"{profile['duplicate_rows']:,} exact duplicate rows may inflate counts or totals.","Review duplicate removal"))
if not profile["outlier_summary"].empty and profile["outlier_summary"]["outliers"].sum():
    top=profile["outlier_summary"].sort_values("outliers",ascending=False).iloc[0]
    findings.append(("🟡 Unusual numeric values",f"{int(top['outliers'])} potential outliers in {html.escape(str(top['column']))}. These are statistical flags, not necessarily errors.","Investigate before changing"))
if profile["constant_columns"]:
    findings.append(("🔵 Low-information columns","Constant columns: "+", ".join(html.escape(str(name)) for name in profile["constant_columns"][:8]),"Consider removing if not needed"))
if not findings: findings.append(("🟢 No major issues detected","No missing cells, exact duplicates or obvious IQR outliers were detected by these checks.","Continue to explore"))
left,right=st.columns([1.2,1],gap="large")
with left:
    st.markdown("#### 🧠 Analyst findings")
    for title,detail,_ in findings:
        st.markdown(f'<div class="insight"><b>{title}</b><br/><span class="muted">{detail}</span></div>',unsafe_allow_html=True)
with right:
    st.markdown("#### Completeness by column")
    chart=profile["missing_by_column"].sort_values("missing_pct",ascending=True)
    fig=px.bar(chart,x="missing_pct",y="column",orientation="h",title="Missing data (%)",template="plotly_white")
    fig.update_layout(height=300,margin=dict(l=5,r=5,t=40,b=5),paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig,use_container_width=True)

st.markdown('<div class="section">Ask your data</div>',unsafe_allow_html=True)
st.caption("Ask common questions in plain English. Analysis runs on the Streamlit Cloud server during this session; no external AI model is used.")
qcol,askcol=st.columns([4,1])
with qcol: question=st.text_input("Your question",placeholder="e.g. What is the average sales? Which columns have missing values?")
with askcol:
    st.write(""); ask=st.button("Ask DataPilot",type="primary",use_container_width=True)
if ask:
    st.text(safe_answer(df, question))
st.caption("Try: How many rows? · Show missing values · Any duplicates? · What is the average revenue? · Show correlations")

st.markdown('<div class="section">Explore your data</div>',unsafe_allow_html=True)
t1,t2,t3,t4=st.tabs(["📋 Column intelligence","📈 Discover patterns","🧹 Clean & prepare","📦 Export & audit"])
with t1:
    st.markdown("**Column dictionary** — type, completeness, uniqueness and example values.")
    st.dataframe(profile["column_profile"],use_container_width=True,hide_index=True)
    if not profile["numeric_summary"].empty:
        st.markdown("**Numeric statistics**")
        st.dataframe(profile["numeric_summary"],use_container_width=True,hide_index=True)
    if not profile["outlier_summary"].empty:
        st.markdown("**Potential outlier scan (IQR rule)**")
        st.dataframe(profile["outlier_summary"],use_container_width=True,hide_index=True)
with t2:
    numeric=df.select_dtypes(include="number").columns.tolist()
    categorical=[c for c in df.columns if (df[c].dtype=="object" or str(df[c].dtype)=="category") and df[c].nunique(dropna=True)<=40]
    if numeric:
        chosen=st.selectbox("Choose a numeric field",numeric,key="num_chart")
        chart_type=st.selectbox("Visualise",["Distribution","Box plot","Trend by row order"],key="chart_type")
        if chart_type=="Distribution": fig=px.histogram(df,x=chosen,nbins=35,title=f"Distribution of {chosen}",template="plotly_white")
        elif chart_type=="Box plot": fig=px.box(df,y=chosen,title=f"Spread and unusual values: {chosen}",template="plotly_white")
        else:
            temp=df[[chosen]].reset_index()
            fig=px.line(temp,x="index",y=chosen,title=f"{chosen} across row order",template="plotly_white")
        st.plotly_chart(fig,use_container_width=True)
    if categorical:
        cat=st.selectbox("Explore category distribution",categorical,key="cat_chart")
        counts=df[cat].astype("string").fillna("(Missing)").value_counts().head(15).rename_axis(str(cat)).reset_index(name="records")
        fig=px.bar(counts,x=str(cat),y="records",title=f"Most common values in {cat}",template="plotly_white")
        st.plotly_chart(fig,use_container_width=True)
    if len(numeric)>=2:
        st.markdown("**Numeric correlation map**")
        corr=df[numeric].corr(numeric_only=True)
        fig=px.imshow(corr,text_auto=".2f",aspect="auto",color_continuous_scale="RdBu_r",zmin=-1,zmax=1,title="Correlation (not causation)")
        st.plotly_chart(fig,use_container_width=True)
    if not numeric and not categorical: st.info("No suitable numeric or categorical columns were found for charts.")
with t3:
    st.markdown("**Choose transformations. Nothing is changed in your original upload.**")
    x1,x2,x3=st.columns(3)
    with x1:
        case_label=st.selectbox("Text formatting",["Trim spaces only","Lowercase","Title Case","UPPERCASE"])
    with x2:
        miss_label=st.selectbox("Missing values",["Keep as-is","Fill numeric mean / text mode","Drop incomplete rows","Drop columns containing missing values","Fill with custom value"])
        custom=st.text_input("Custom fill value","Unknown",disabled=miss_label!="Fill with custom value")
    with x3:
        out_label=st.selectbox("Outliers",["Keep (recommended)","Clip to IQR bounds","Remove rows containing outliers"])
        dedup=st.checkbox("Remove exact duplicate rows",True)
        conv=st.checkbox("Convert numeric-looking text",True)
        empty=st.checkbox("Remove completely empty rows",True)
    case={"Trim spaces only":None,"Lowercase":"lower","Title Case":"title","UPPERCASE":"upper"}[case_label]
    missing={"Keep as-is":"keep","Fill numeric mean / text mode":"fill_mean","Drop incomplete rows":"drop_rows","Drop columns containing missing values":"drop_columns","Fill with custom value":"fill_value"}[miss_label]
    outlier={"Keep (recommended)":"keep","Clip to IQR bounds":"clip","Remove rows containing outliers":"remove"}[out_label]
    cleaned,report=safe_clean(df,text_case=case,drop_duplicates=dedup,missing_strategy=missing,fill_value=custom,convert_types=conv,remove_empty_rows=empty,outlier_strategy=outlier)
    p1,p2,p3,p4=st.columns(4)
    p1.metric("Rows after",f"{len(cleaned):,}",delta=f"{len(cleaned)-len(df):+,}")
    p2.metric("Duplicates removed",f"{report['duplicates_removed']:,}")
    p3.metric("Missing cells left",f"{report['missing_after']:,}")
    p4.metric("Quality score",f"{report['quality_score']:.1f}%")
    st.markdown("**What DataPilot changed**")
    for change in report["changes"]: st.write("✓",change)
    st.markdown("**Preview cleaned dataset**")
    st.dataframe(cleaned.head(500),use_container_width=True,hide_index=True)
with t4:
    # Reuse the same transformation controls/results from the cleaning tab.
    st.markdown("**Download your analysis-ready files and transparent audit trail.**")
    # Recompute defaults safely if user has not visited the cleaning tab.
    if "cleaned" not in locals():
        cleaned,report=safe_clean(df)
    cleaned_profile=safe_profile(cleaned)
    audit={"product":"DataPilot","generated_at_utc":datetime.now(timezone.utc).isoformat(),"source":source,"original_shape":list(df.shape),"cleaned_shape":list(cleaned.shape),"profile":{"completeness":profile["completeness"],"missing_cells":profile["missing_cells"],"duplicate_rows":profile["duplicate_rows"]},"cleaning_log":report["changes"],"limitations":"Findings are deterministic statistical checks, not guarantees of data correctness."}
    z1,z2,z3=st.columns(3)
    z1.download_button("⬇️ Cleaned CSV",safe_export_dataframe(cleaned).to_csv(index=False).encode("utf-8-sig"),file_name="datapilot_cleaned.csv",mime="text/csv",use_container_width=True)
    z2.download_button("📗 Excel workbook",safe_excel_export(cleaned,cleaned_profile,report),file_name="datapilot_analysis.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",use_container_width=True)
    z3.download_button("🧾 JSON audit report",json.dumps(audit,indent=2,default=str),file_name="datapilot_audit.json",mime="application/json",use_container_width=True)
    st.json(audit)
st.markdown("---")
st.markdown('<div class="muted">Uploads are processed on Streamlit Cloud servers during your current session. DataPilot does not intentionally save uploaded files to persistent app storage. Streamlit Cloud infrastructure may process operational metadata. This shared cloud-hosted service is not designed for sensitive information: do not upload confidential, personal, financial, medical or regulated data. Statistical outliers may be valid observations.</div>',unsafe_allow_html=True)
