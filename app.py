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
.block-container{max-width:1450px;padding-top:1.5rem;padding-bottom:3rem}
[data-testid="stAppViewContainer"]{background:#080e1b}
[data-testid="stHeader"]{background:transparent}
.hero{padding:2rem 2.1rem;border:1px solid #263958;border-radius:22px;background:linear-gradient(115deg,#101e38,#203d67 58%,#17606a);margin-bottom:1.2rem}
.hero .tag{font-size:.72rem;letter-spacing:2px;text-transform:uppercase;color:#a8c5ff;font-weight:800}
.hero h1{font-size:2.5rem;letter-spacing:-1.3px;color:white;margin:.3rem 0}
.hero p{color:#d6e4fa;font-size:1.05rem;margin:0}
.section{font-size:1.15rem;font-weight:750;margin:.5rem 0 .8rem}
div[data-testid="stMetric"]{background:#101a2c;border:1px solid #263958;border-radius:14px;padding:13px}
.insight{background:#111e32;border:1px solid #273b5c;border-left:4px solid #7ea5ff;border-radius:12px;padding:13px 15px;margin:8px 0}
.muted{color:#aab9d2;font-size:.88rem}
div[data-testid="stTabs"] button{font-weight:700}
.stButton>button,.stDownloadButton>button{border-radius:10px;min-height:2.7rem;font-weight:700}
[data-testid="stFileUploader"]{background:#101a2c;border:1px dashed #536b94;border-radius:15px;padding:12px}
</style>
""",unsafe_allow_html=True)
st.markdown("""
<div class="hero">
 <div class="tag">Dataset intelligence studio · Free to use</div>
 <h1>🧭 DataPilot</h1>
 <p>Your data analyst. Find hidden issues, understand patterns, ask questions and prepare analysis-ready data.</p>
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
    fig=px.bar(chart,x="missing_pct",y="column",orientation="h",title="Missing data (%)",template="plotly_dark")
    fig.update_layout(height=300,margin=dict(l=5,r=5,t=40,b=5),paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig,use_container_width=True)

st.markdown('<div class="section">Ask your data</div>',unsafe_allow_html=True)
st.caption("Ask common questions in plain English. Answers are computed from your uploaded dataset locally; no external AI model is used.")
qcol,askcol=st.columns([4,1])
with qcol: question=st.text_input("Your question",placeholder="e.g. What is the average sales? Which columns have missing values?")
with askcol:
    st.write(""); ask=st.button("Ask DataPilot",type="primary",use_container_width=True)
if ask:
    st.markdown(f'<div class="insight">{answer_question(df,question)}</div>',unsafe_allow_html=True)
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
        if chart_type=="Distribution": fig=px.histogram(df,x=chosen,nbins=35,title=f"Distribution of {chosen}",template="plotly_dark")
        elif chart_type=="Box plot": fig=px.box(df,y=chosen,title=f"Spread and unusual values: {chosen}",template="plotly_dark")
        else:
            temp=df[[chosen]].reset_index()
            fig=px.line(temp,x="index",y=chosen,title=f"{chosen} across row order",template="plotly_dark")
        st.plotly_chart(fig,use_container_width=True)
    if categorical:
        cat=st.selectbox("Explore category distribution",categorical,key="cat_chart")
        counts=df[cat].astype("string").fillna("(Missing)").value_counts().head(15).rename_axis(str(cat)).reset_index(name="records")
        fig=px.bar(counts,x=str(cat),y="records",title=f"Most common values in {cat}",template="plotly_dark")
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
