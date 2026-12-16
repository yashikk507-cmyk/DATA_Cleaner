"""DataPilot — a free dataset intelligence studio. No paid AI/API required."""
from __future__ import annotations
import io, json
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from cleaner import clean_dataset, profile_dataset, answer_question

st.set_page_config(page_title="DataPilot | Dataset Intelligence", page_icon="🧭", layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@400;500;600;700;800&display=swap');
:root{--ink:#17172b;--muted:#74758b;--line:rgba(39,42,76,.10);--violet:#7057f5;--blue:#4e8cff;--mint:#29c7ad}
html,body,[class*="css"]{font-family:'DM Sans',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
[data-testid="stAppViewContainer"]{background:radial-gradient(ellipse at 8% 0%,rgba(123,103,255,.10),transparent 34%),radial-gradient(ellipse at 92% 12%,rgba(70,178,255,.10),transparent 30%),#f6f7fc;color:var(--ink)}
[data-testid="stHeader"]{background:rgba(246,247,252,.72);backdrop-filter:blur(16px)}
.block-container{max-width:1480px;padding:1.25rem 2rem 4rem}
[data-testid="stSidebar"]{display:none}
.hero{position:relative;overflow:hidden;padding:2.8rem 3rem;border:1px solid rgba(255,255,255,.14);border-radius:30px;background:linear-gradient(118deg,#17172f 0%,#28245a 48%,#315e9f 100%);box-shadow:0 24px 70px rgba(36,39,91,.20);margin:.35rem 0 1.8rem;color:white}
.hero:after{content:"";position:absolute;width:390px;height:390px;right:-85px;top:-185px;border-radius:50%;background:radial-gradient(circle,rgba(143,130,255,.55),rgba(89,170,255,.08) 62%,transparent 70%);pointer-events:none}
.hero:before{content:"";position:absolute;width:250px;height:250px;right:17%;bottom:-205px;border-radius:50%;border:1px solid rgba(255,255,255,.15);box-shadow:0 0 0 28px rgba(255,255,255,.025),0 0 0 58px rgba(255,255,255,.02)}
.hero .tag{display:inline-flex;align-items:center;gap:8px;padding:7px 12px;border:1px solid rgba(255,255,255,.20);border-radius:999px;background:rgba(255,255,255,.09);font-size:.68rem;letter-spacing:1.6px;text-transform:uppercase;color:#d8dcff;font-weight:800}
.hero h1{font-family:'Manrope',sans-serif;font-size:clamp(2.5rem,5vw,4.1rem);line-height:1.04;letter-spacing:-2.8px;color:#fff;margin:1.05rem 0 .7rem;font-weight:800}
.hero p{max-width:700px;color:#d9def5;font-size:1.06rem;line-height:1.65;margin:0}
.section{font-family:'Manrope',sans-serif;font-size:1.35rem;font-weight:800;letter-spacing:-.55px;margin:1.6rem 0 .85rem;color:#20203b}
.muted{color:#777990;font-size:.88rem;line-height:1.55}
div[data-testid="stMetric"]{background:rgba(255,255,255,.88);border:1px solid rgba(40,43,83,.09);border-radius:19px;padding:18px 19px;box-shadow:0 8px 24px rgba(39,42,76,.045);transition:transform .2s ease,box-shadow .2s ease}
div[data-testid="stMetric"]:hover{transform:translateY(-2px);box-shadow:0 14px 32px rgba(39,42,76,.09)}
[data-testid="stMetricLabel"]{color:#777990;font-weight:650}
[data-testid="stMetricValue"]{color:#242341;font-family:'Manrope',sans-serif;font-weight:800;letter-spacing:-1px}
.insight{background:rgba(255,255,255,.86);border:1px solid rgba(40,43,83,.09);border-left:4px solid #7965f5;border-radius:16px;padding:15px 17px;margin:9px 0;box-shadow:0 7px 22px rgba(39,42,76,.035);color:#292943}
div[data-testid="stTabs"]{background:rgba(255,255,255,.65);border:1px solid rgba(40,43,83,.08);border-radius:20px;padding:9px 12px 14px;box-shadow:0 8px 25px rgba(39,42,76,.035)}
div[data-testid="stTabs"] button{font-weight:700;border-radius:12px;padding:10px 14px;color:#74758b}
div[data-testid="stTabs"] button[aria-selected="true"]{background:#eeeaff;color:#5e49dc}
.stButton>button,.stDownloadButton>button{border:0;border-radius:13px;min-height:2.85rem;font-weight:750;background:linear-gradient(105deg,#7057f5,#4d83ed);color:white;box-shadow:0 8px 18px rgba(101,83,230,.19);transition:transform .18s ease,box-shadow .18s ease}
.stButton>button:hover,.stDownloadButton>button:hover{border:0;color:white;transform:translateY(-2px);box-shadow:0 12px 25px rgba(101,83,230,.27)}
.stButton>button:focus,.stDownloadButton>button:focus{color:white;border:0}
[data-testid="stFileUploader"]{background:rgba(255,255,255,.88);border:1.5px dashed #b8b4ed;border-radius:18px;padding:15px;box-shadow:0 8px 24px rgba(39,42,76,.04)}
[data-testid="stFileUploader"] section{background:transparent}
[data-testid="stFileUploader"] button{border-radius:10px}
.stTextInput input,.stTextArea textarea,.stSelectbox div[data-baseweb="select"]>div,.stNumberInput input{border-radius:12px!important;border-color:#dedff0!important;background:rgba(255,255,255,.92)!important}
.stTextInput input:focus,.stTextArea textarea:focus{border-color:#8878f6!important;box-shadow:0 0 0 3px rgba(112,87,245,.10)!important}
[data-testid="stDataFrame"],[data-testid="stTable"]{border:1px solid rgba(40,43,83,.10);border-radius:15px;overflow:hidden}
[data-testid="stAlert"]{border-radius:14px}
hr{border-color:rgba(40,43,83,.10)!important}

/* Contrast and accessibility pass: keep the original premium DataPilot layout. */
:root{--ink:#111827;--muted:#374151;--line:#D9DEEA;--violet:#5B45E8;--blue:#2563EB;--mint:#087F6E}
[data-testid="stAppViewContainer"]{color:#111827}
[data-testid="stMarkdownContainer"],[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li,[data-testid="stMarkdownContainer"] span{color:#1F2937}
.section{color:#111827}
.muted{color:#4B5563!important}
.insight{color:#111827;background:#FFFFFF;border-color:#D8DEEA;border-left-color:#5B45E8}
.insight .muted{color:#4B5563!important}
[data-testid="stMetricLabel"]{color:#374151!important}
[data-testid="stMetricValue"]{color:#111827!important}
div[data-testid="stTabs"]{background:#FFFFFF;border-color:#D8DEEA}
div[data-testid="stTabs"] button{color:#374151!important}
div[data-testid="stTabs"] button[aria-selected="true"]{background:#E9E7FF;color:#3826B8!important}
.stTextInput input,.stTextArea textarea,.stSelectbox div[data-baseweb="select"]>div,
.stNumberInput input{color:#111827!important;background:#FFFFFF!important;border-color:#C8D0DF!important}
.stTextInput input::placeholder,.stTextArea textarea::placeholder{color:#6B7280!important;opacity:1}
[data-testid="stFileUploader"]{background:#FFFFFF;border-color:#8B83D8}
[data-testid="stFileUploader"] section,[data-testid="stFileUploader"] small{color:#374151!important}
[data-testid="stDataFrame"],[data-testid="stTable"]{background:#FFFFFF;border-color:#D8DEEA}
[data-testid="stCaption"],.stCaption{color:#4B5563!important}
label,[data-testid="stWidgetLabel"],[data-testid="stWidgetLabel"] p{color:#1F2937!important}
.stButton>button:focus-visible,.stDownloadButton>button:focus-visible,
.stTextInput input:focus-visible,.stSelectbox div[data-baseweb="select"]>div:focus-within{
 outline:3px solid #7C72F2!important;outline-offset:2px!important
}
[data-testid="stAlert"]{color:#111827}

/* Apple-inspired Clean Lab visual system: quiet surfaces, crisp typography, restrained indigo. */
:root{--ink:#111827;--muted:#4B5563;--line:#D7DDE7;--violet:#4338CA;--blue:#2563EB;--mint:#087F6E}
[data-testid="stAppViewContainer"]{background:#F4F6FA!important;color:#111827!important}
[data-testid="stHeader"]{background:rgba(244,246,250,.96)!important}
.block-container{max-width:1600px;padding:1.25rem 2rem 3rem}
.hero{background:#111827!important;background-image:none!important;border:1px solid #273449!important;border-radius:18px!important;padding:26px 30px!important;box-shadow:0 10px 26px rgba(15,23,42,.13)!important;color:#fff!important}
.hero:before,.hero:after{display:none!important}
.hero .tag{background:rgba(255,255,255,.08)!important;border:1px solid rgba(255,255,255,.18)!important;color:#C7D2FE!important}
.hero h1{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif!important;font-size:clamp(2rem,4vw,3.25rem)!important;letter-spacing:-1.8px!important;color:#fff!important}
.hero p{color:#E5E7EB!important;max-width:760px!important}
.section{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif!important;color:#111827!important;font-size:1.35rem!important;letter-spacing:-.5px!important}
.muted{color:#4B5563!important}
.insight{background:#fff!important;border:1px solid #D7DDE7!important;border-left:4px solid #4338CA!important;border-radius:14px!important;box-shadow:0 2px 8px rgba(15,23,42,.035)!important;color:#111827!important}
div[data-testid="stMetric"]{background:#fff!important;border:1px solid #D7DDE7!important;border-radius:12px!important;padding:13px 15px!important;box-shadow:0 2px 7px rgba(15,23,42,.035)!important}
[data-testid="stMetricLabel"]{color:#4B5563!important}
[data-testid="stMetricValue"]{color:#111827!important;font-weight:800!important}
div[data-testid="stTabs"]{background:#fff!important;border:1px solid #D7DDE7!important;border-radius:14px!important;box-shadow:0 2px 8px rgba(15,23,42,.035)!important}
div[data-testid="stTabs"] button{color:#374151!important;font-weight:750!important}
div[data-testid="stTabs"] button[aria-selected="true"]{color:#312E81!important;background:#EEF2FF!important}
.stButton>button,.stDownloadButton>button{background:#4338CA!important;background-image:none!important;color:#fff!important;border:1px solid #4338CA!important;border-radius:10px!important;min-height:2.65rem!important;font-weight:750!important;box-shadow:none!important}
.stButton>button:hover,.stDownloadButton>button:hover{background:#3730A3!important;color:#fff!important;border-color:#3730A3!important;transform:translateY(-1px)}
.stTextInput input,.stTextArea textarea,.stSelectbox div[data-baseweb="select"]>div,.stNumberInput input{color:#111827!important;background:#fff!important;border:1px solid #C8D0DF!important;border-radius:10px!important}
.stTextInput input::placeholder,.stTextArea textarea::placeholder{color:#6B7280!important;opacity:1}
[data-testid="stFileUploader"]{background:#fff!important;border:2px dashed #818CF8!important;border-radius:14px!important;box-shadow:none!important}
[data-testid="stFileUploader"] section,[data-testid="stFileUploader"] small{color:#374151!important}
[data-testid="stDataFrame"],[data-testid="stTable"]{background:#fff!important;border:1px solid #D7DDE7!important;border-radius:10px!important}
[data-testid="stMarkdownContainer"],[data-testid="stMarkdownContainer"] p,[data-testid="stMarkdownContainer"] li{color:#1F2937}
label,[data-testid="stWidgetLabel"],[data-testid="stWidgetLabel"] p,[data-testid="stCaptionContainer"]{color:#374151!important}
hr{border-color:#D7DDE7!important}
.stButton>button:focus-visible,.stDownloadButton>button:focus-visible,button:focus-visible{outline:3px solid #A5B4FC!important;outline-offset:2px!important}
@media(max-width:760px){.block-container{padding:1rem .85rem 2rem}.hero{padding:22px 20px!important;border-radius:16px!important}.hero h1{letter-spacing:-1.2px!important}}

footer{visibility:hidden}
@media(max-width:760px){.block-container{padding:1rem .85rem 2.5rem}.hero{padding:2rem 1.35rem;border-radius:23px}.hero h1{letter-spacing:-1.8px}.hero p{font-size:.96rem}.section{font-size:1.2rem}}
</style>
""",unsafe_allow_html=True)
st.markdown("""
<div class="hero">
 <div class="tag">✦ DATA INTELLIGENCE · YOUR PRIVATE WORKSPACE</div>
 <h1>Meet your data,<br>in a whole new light.</h1>
 <p>Clean with confidence. Discover what matters. Turn messy spreadsheets into decision-ready insights — all in one beautifully simple workspace.</p>
</div>
""",unsafe_allow_html=True)

def load_file(file):
    raw=file.getvalue(); name=file.name.lower()
    if name.endswith(".csv"):
        for enc in ("utf-8","utf-8-sig","cp1252","latin-1"):
            try: return pd.read_csv(io.BytesIO(raw),encoding=enc)
            except UnicodeDecodeError: pass
        raise ValueError("Unable to decode this CSV.")
    if name.endswith(".xlsx"): return pd.read_excel(io.BytesIO(raw),engine="openpyxl")
    if name.endswith(".xls"): return pd.read_excel(io.BytesIO(raw))
    if name.endswith(".json"): return pd.read_json(io.BytesIO(raw))
    raise ValueError("Supported: CSV, XLSX, XLS, JSON.")

def excel_export(df, profile, report):
    b=io.BytesIO()
    with pd.ExcelWriter(b,engine="openpyxl") as w:
        df.to_excel(w,index=False,sheet_name="Data")
        profile["column_profile"].to_excel(w,index=False,sheet_name="Column Profile")
        profile["outlier_summary"].to_excel(w,index=False,sheet_name="Outliers")
        pd.DataFrame({"Action":report["changes"]}).to_excel(w,index=False,sheet_name="Cleaning Log")
    return b.getvalue()

# Controls live in the main page, never in a sidebar.
st.markdown('<div class="section">Start with your dataset</div>',unsafe_allow_html=True)
u,d,privacy=st.columns([2.1,1,1.2],vertical_alignment="center")
with u: upload=st.file_uploader("Drop a CSV, Excel or JSON file",type=["csv","xlsx","xls","json"])
with d: demo=st.button("✨ Explore demo data",use_container_width=True)
with privacy: st.markdown('<div class="muted">Local analysis logic<br/>No API key · No paid AI<br/>CSV · XLSX · XLS · JSON</div>',unsafe_allow_html=True)
if "demo" not in st.session_state: st.session_state.demo=False
if demo: st.session_state.demo=True
if upload is not None: st.session_state.demo=False
df=None; source="demo_sales.csv"
try:
    if upload is not None: df=load_file(upload); source=upload.name
    elif st.session_state.demo:
        p=Path(__file__).parent/"sample_messy_data.csv"
        if p.exists(): df=pd.read_csv(p)
        else:
            df=pd.DataFrame({"Customer":[" aman ","RITA","Aman","Meera","Karan","Rita"],"City":["Delhi","Mumbai","Delhi","Pune","Delhi","Mumbai"],"Sales":["1200","500","1200","2400","99999",None],"Orders":[2,1,2,3,90,1],"Order Date":["2026-01-01","2026-01-02","2026-01-01","2026-01-04","2026-01-05",None]})
except Exception as e:
    st.error(f"Could not read file: {e}"); st.stop()
if df is None:
    st.markdown('<div class="insight"><b>What DataPilot does</b><br/><span class="muted">Unlike a basic cleaner, DataPilot profiles your dataset, detects quality risks, flags statistical outliers, explains patterns, answers common data questions and exports a documented cleaning workflow.</span></div>',unsafe_allow_html=True)
    st.stop()
if df.empty or df.shape[1]==0: st.error("This file has no usable data."); st.stop()
if len(df)>500000: st.warning("Large dataset: analysis may take longer on free hosting.")
# Avoid duplicate column labels causing ambiguous pandas operations.
if df.columns.duplicated().any():
    df.columns=[f"{c}_{i+1}" if list(df.columns).count(c)>1 else c for i,c in enumerate(df.columns)]
profile=profile_dataset(df)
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
    findings.append(("🔴 Data gaps",f"{profile['missing_cells']:,} missing cells. Most affected: {worst['column']} ({int(worst['missing'])} missing; {worst['missing_pct']:.1f}%).","Review missing-value strategy"))
if profile["duplicate_rows"]:
    findings.append(("🟠 Repeated records",f"{profile['duplicate_rows']:,} exact duplicate rows may inflate counts or totals.","Review duplicate removal"))
if not profile["outlier_summary"].empty and profile["outlier_summary"]["outliers"].sum():
    top=profile["outlier_summary"].sort_values("outliers",ascending=False).iloc[0]
    findings.append(("🟡 Unusual numeric values",f"{int(top['outliers'])} potential outliers in {top['column']}. These are statistical flags, not necessarily errors.","Investigate before changing"))
if profile["constant_columns"]:
    findings.append(("🔵 Low-information columns","Constant columns: "+", ".join(profile["constant_columns"][:8]),"Consider removing if not needed"))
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
st.caption("Ask common questions in plain English. Answers are computed from your uploaded dataset locally; no external AI model is used.")
qcol,askcol=st.columns([4,1])
with qcol: question=st.text_input("Your question",placeholder="e.g. What is the average sales? Which columns have missing values?")
with askcol:
    st.write(""); ask=st.button("Ask DataPilot",type="primary",use_container_width=True)
if ask:
    st.info(answer_question(df, question))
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
    cleaned,report=clean_dataset(df,text_case=case,drop_duplicates=dedup,missing_strategy=missing,fill_value=custom,convert_types=conv,remove_empty_rows=empty,outlier_strategy=outlier)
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
        cleaned,report=clean_dataset(df)
    cleaned_profile=profile_dataset(cleaned)
    audit={"product":"DataPilot","generated_at_utc":datetime.now(timezone.utc).isoformat(),"source":source,"original_shape":list(df.shape),"cleaned_shape":list(cleaned.shape),"profile":{"completeness":profile["completeness"],"missing_cells":profile["missing_cells"],"duplicate_rows":profile["duplicate_rows"]},"cleaning_log":report["changes"],"limitations":"Findings are deterministic statistical checks, not guarantees of data correctness."}
    z1,z2,z3=st.columns(3)
    z1.download_button("⬇️ Cleaned CSV",cleaned.to_csv(index=False).encode("utf-8-sig"),file_name="datapilot_cleaned.csv",mime="text/csv",use_container_width=True)
    z2.download_button("📗 Excel workbook",excel_export(cleaned,cleaned_profile,report),file_name="datapilot_analysis.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",use_container_width=True)
    z3.download_button("🧾 JSON audit report",json.dumps(audit,indent=2,default=str),file_name="datapilot_audit.json",mime="application/json",use_container_width=True)
    st.json(audit)
st.markdown("---")
st.markdown('<div class="muted">DataPilot uses local, explainable statistical logic instead of a paid cloud AI API. Uploaded data is processed by this hosted app; avoid uploading confidential or regulated information. Statistical outliers may be valid observations.</div>',unsafe_allow_html=True)
