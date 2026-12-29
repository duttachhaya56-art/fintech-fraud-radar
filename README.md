# FinTech Fraud & Chargeback Radar

Executive fraud monitoring and chargeback intelligence dashboard built for Risk Operations Analysts and Fraud Managers. Combines Supabase PostgreSQL SQL marts, deterministic merchant risk-tiering, Plotly visual analytics, Groq-powered RAG policy advisory, and automated `pytest` validation.

## Architecture

```mermaid
flowchart LR
    A[Synthetic / Payment Txns<br/>data_generator/generate_data.py] --> B[Supabase PostgreSQL<br/>sql_models/00_create_tables.sql]
    B --> C[Staging & Marts<br/>stg_transactions.sql<br/>mart_merchant_fraud_summary.sql]
    C --> D[SQLAlchemy Connector<br/>src/db_connector.py]
    D --> E[Streamlit Risk Radar<br/>src/app.py + Plotly]
    F[Policy Docs<br/>docs/chargeback_policy.txt] --> G[RAG Policy Copilot<br/>src/rag_policy.py + Groq API]
    G --> E
    E --> H[Pytest Suite<br/>tests/*.py]

Tech Stack
Frontend & Visualization: Streamlit, Plotly
Database & ORM: Supabase PostgreSQL, SQLAlchemy, SQL staging/mart models
AI / RAG Advisory: Groq API policy copilot grounded in docs/chargeback_policy.txt
Testing & Quality: Pytest, SQL quality checks (03_quality_tests/quality_checks.sql)
Risk Tiering Logic

Merchants are classified by chargeback rate percentage:

High Risk: > 1.50%
Watchlist: 0.75% – 1.50%
Low Risk: < 0.75%

Project Structure
fintech-fraud-radar/
├── data_generator/
│   └── generate_data.py
├── docs/
│   └── chargeback_policy.txt
├── sql_models/
│   ├── 00_create_tables.sql
│   ├── 01_staging/stg_transactions.sql
│   ├── 02_marts/mart_merchant_fraud_summary.sql
│   ├── 03_quality_tests/quality_checks.sql
│   └── README.md
├── src/
│   ├── app.py
│   ├── db_connector.py
│   └── rag_policy.py
├── tests/
│   ├── test_db_smoke.py
│   ├── test_rag_policy.py
│   └── test_risk_logic.py
├── .gitignore
└── requirements.txt

Validation & Pytest Proof

Verified risk thresholds, zero-division handling, RAG policy doc/mocked client behavior, and live mart_merchant_fraud_summary smoke checks:
tests/test_db_smoke.py::test_mart_merchant_fraud_summary_live PASSED
tests/test_rag_policy.py::test_chargeback_policy_doc_exists_and_not_empty PASSED
tests/test_rag_policy.py::test_ask_policy_uses_groq_client_mock PASSED
tests/test_risk_logic.py::test_classify_risk_thresholds PASSED
tests/test_risk_logic.py::test_enrich_fraud_df_handles_zero_and_rates PASSED
========================= 5 passed in 13.06s =========================
Local Setup & Run

pip install -r requirements.txt
python -m pytest -v
streamlit run src/app.py
