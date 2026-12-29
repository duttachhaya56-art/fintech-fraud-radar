import sys
from pathlib import Path
import os

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine

from src.rag_policy import ask_policy

load_dotenv(override=True)

st.set_page_config(
    page_title="FinTech Fraud & Chargeback Radar",
    layout="wide",
)
st.title("FinTech Real-Time Fraud & Chargeback Radar")
st.caption("Supabase Mart Analytics + Grounded RAG Policy Advisory Copilot")


@st.cache_data(ttl=60)
def load_mart_data() -> pd.DataFrame:
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise ValueError("DATABASE_URL .env file mein missing hai.")
    engine = create_engine(db_url)
    query = "SELECT * FROM mart_merchant_fraud_summary;"
    return pd.read_sql(query, engine)


def classify_risk(rate_pct: float) -> str:
    if rate_pct > 1.50:
        return "High Risk"
    if rate_pct >= 0.75:
        return "Watchlist"
    return "Low Risk"


def enrich_fraud_df(raw_df: pd.DataFrame) -> pd.DataFrame:
    df = raw_df.copy()

    # Safe numeric coercion for expected mart columns
    for col in ["total_txns", "success_txns", "success_volume", "chargeback_count", "chargeback_amount"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    denom = None
    if "total_txns" in df.columns and (df["total_txns"] > 0).any():
        denom = df["total_txns"].replace(0, pd.NA)
    elif "success_txns" in df.columns and (df["success_txns"] > 0).any():
        denom = df["success_txns"].replace(0, pd.NA)

    if "chargeback_count" in df.columns and denom is not None:
        df["chargeback_rate_pct"] = ((df["chargeback_count"] / denom) * 100).fillna(0.0).round(2)
    else:
        df["chargeback_rate_pct"] = 0.0

    df["risk_tier"] = df["chargeback_rate_pct"].apply(classify_risk)
    return df


try:
    raw_df = load_mart_data()
except Exception as e:
    st.error(f"Supabase data load nahi ho paya: {e}")
    st.stop()

if raw_df.empty:
    st.warning("mart_merchant_fraud_summary mein koi rows nahi hain.")
    st.stop()

df = enrich_fraud_df(raw_df)

# --- Sidebar Filters ---
st.sidebar.header("Filters")

filtered_df = df.copy()

if "category" in filtered_df.columns:
    categories = sorted(filtered_df["category"].dropna().astype(str).unique().tolist())
    selected_categories = st.sidebar.multiselect("Category", categories, default=categories)
    if selected_categories:
        filtered_df = filtered_df[filtered_df["category"].astype(str).isin(selected_categories)]

if "city" in filtered_df.columns:
    cities = sorted(filtered_df["city"].dropna().astype(str).unique().tolist())
    selected_cities = st.sidebar.multiselect("City", cities, default=cities)
    if selected_cities:
        filtered_df = filtered_df[filtered_df["city"].astype(str).isin(selected_cities)]

risk_tiers = ["High Risk", "Watchlist", "Low Risk"]
selected_tiers = st.sidebar.multiselect("Risk Tier", risk_tiers, default=risk_tiers)
if selected_tiers:
    filtered_df = filtered_df[filtered_df["risk_tier"].isin(selected_tiers)]

if filtered_df.empty:
    st.warning("Selected filters ke hisaab se koi merchant nahi mila.")
    st.stop()

# --- Executive KPI Cards ---
k1, k2, k3, k4 = st.columns(4)
k1.metric("Merchants Tracked", len(filtered_df))

total_txns = int(filtered_df["total_txns"].sum()) if "total_txns" in filtered_df.columns else 0
k2.metric("Total Transactions", f"{total_txns:,}")

total_cb_amt = float(filtered_df["chargeback_amount"].sum()) if "chargeback_amount" in filtered_df.columns else 0.0
k3.metric("Chargeback Amount", f"{total_cb_amt:,.2f}")

high_risk_count = int((filtered_df["risk_tier"] == "High Risk").sum())
k4.metric("High Risk (> 1.50%)", high_risk_count)

# --- Chart Metric Switch ---
available_metrics = [
    col for col in ["success_txns", "chargeback_amount", "chargeback_rate_pct", "chargeback_count", "success_volume"]
    if col in filtered_df.columns
]
label_col = "merchant_id" if "merchant_id" in filtered_df.columns else filtered_df.columns[0]

chart_col_left, chart_col_right = st.columns([3, 1])
with chart_col_right:
    selected_metric = st.selectbox("Chart Metric", available_metrics, index=0)
    top_n = st.slider("Top N Merchants", min_value=5, max_value=min(25, len(filtered_df)), value=min(15, len(filtered_df)))

chart_df = filtered_df.sort_values(selected_metric, ascending=False).head(top_n)
color_arg = "risk_tier" if "risk_tier" in chart_df.columns else None

fig = px.bar(
    chart_df,
    x=label_col,
    y=selected_metric,
    color=color_arg,
    color_discrete_map={
        "High Risk": "#d62728",
        "Watchlist": "#ff7f0e",
        "Low Risk": "#2ca02c",
    },
    hover_data=[c for c in ["merchant_name", "category", "city", "chargeback_count", "chargeback_rate_pct"] if c in chart_df.columns],
    title=f"Top {top_n} Merchants by {selected_metric}",
)
fig.update_layout(xaxis_title="Merchant ID", yaxis_title=selected_metric)
st.plotly_chart(fig, use_container_width=True)

# --- Summary Table ---
st.subheader("Merchant Fraud Summary")
display_cols = [
    c for c in [
        "merchant_id",
        "merchant_name",
        "category",
        "city",
        "risk_tier",
        "chargeback_rate_pct",
        "chargeback_count",
        "chargeback_amount",
        "total_txns",
        "success_txns",
        "success_volume",
    ]
    if c in filtered_df.columns
]
st.dataframe(
    filtered_df[display_cols].sort_values("chargeback_rate_pct", ascending=False),
    use_container_width=True,
    hide_index=True,
)

# --- Merchant-Aware RAG Policy Advisory Copilot ---
st.divider()
st.subheader("Policy Advisory Copilot (RAG)")

merchant_options = filtered_df[label_col].astype(str).unique().tolist()
selected_merchant = st.selectbox("Merchant select karo", merchant_options)

merchant_row = filtered_df[filtered_df[label_col].astype(str) == selected_merchant].iloc[0]
m_category = merchant_row.get("category", "N/A")
m_city = merchant_row.get("city", "N/A")
m_rate = float(merchant_row.get("chargeback_rate_pct", 0.0))
m_cb_count = int(merchant_row.get("chargeback_count", 0))
m_cb_amt = float(merchant_row.get("chargeback_amount", 0.0))
m_tier = merchant_row.get("risk_tier", "Low Risk")

# Risk Badge Banner
if m_tier == "High Risk":
    st.error(f"Risk Tier: **High Risk** | Chargeback Rate: **{m_rate:.2f}%** | Disputes: **{m_cb_count}** | Category: **{m_category}**")
elif m_tier == "Watchlist":
    st.warning(f"Risk Tier: **Watchlist** | Chargeback Rate: **{m_rate:.2f}%** | Disputes: **{m_cb_count}** | Category: **{m_category}**")
else:
    st.success(f"Risk Tier: **Low Risk** | Chargeback Rate: **{m_rate:.2f}%** | Disputes: **{m_cb_count}** | Category: **{m_category}**")

default_q = (
    f"Merchant {selected_merchant} ({m_category}, {m_city}) has chargeback_rate_pct={m_rate:.2f}%, "
    f"chargeback_count={m_cb_count}, chargeback_amount={m_cb_amt:.2f}, risk_tier={m_tier}. "
    f"Policy ke hisaab se exact risk tier, action items, aur representment evidence kya chahiye?"
)
question = st.text_area("Policy query likho", value=default_q, height=90)

if st.button("Get Policy Guidance"):
    enriched_question = (
        f"[Merchant Context: id={selected_merchant}, category={m_category}, city={m_city}, "
        f"risk_tier={m_tier}, chargeback_rate_pct={m_rate:.2f}%, chargeback_count={m_cb_count}, "
        f"chargeback_amount={m_cb_amt:.2f}]\n"
        f"Question: {question}"
    )
    with st.spinner("Policy check ho rahi hai..."):
        try:
            answer = ask_policy(enriched_question)
            st.markdown("### Policy Recommendation")
            st.write(answer)
        except Exception as e:
            st.error(f"RAG error: {e}")
