# FinTech Real-Time Fraud & Chargeback Radar

An end-to-end fraud analytics dashboard and grounded RAG Policy Advisory Copilot built to help FinTech Risk Operations teams detect high-risk merchants, prioritize disputes, and take policy-backed actions.

## Key Features
- **Live Cloud Data Mart:** Connects to Supabase (PostgreSQL) `mart_merchant_fraud_summary` via SQLAlchemy.
- **Automated Risk Tiering:** Computes `chargeback_rate_pct` and classifies merchants into:
  - **High Risk:** `> 1.50%`
  - **Watchlist:** `0.75% – 1.50%`
  - **Low Risk:** `< 0.75%`
- **Executive Analytics UI:** Interactive Streamlit + Plotly dashboard with Category, City, and Risk Tier filters plus dynamic metric switching.
- **Merchant-Aware RAG Copilot:** Injects live merchant context (`id`, `category`, `city`, `risk_tier`, `chargeback_count`) into a Groq-powered LLM grounded in `docs/chargeback_policy.txt`.
- **Automated Testing:** `pytest` suite covering risk thresholds, mocked RAG responses, and DB smoke checks.

## Architecture
```mermaid
flowchart LR
    subgraph Data["Data Layer (Supabase PostgreSQL)"]
        RAW["Raw Transactions"] --> STG["stg_transactions"]
        STG --> MART["mart_merchant_fraud_summary"]
    end

    subgraph Analytics["Analytics & Risk Engine"]
        SQLA["SQLAlchemy Loader"] --> ENRICH["Risk Enrichment<br/>chargeback_rate_pct & Risk Tiers"]
        POL["docs/chargeback_policy.txt"] --> RAG["src/rag_policy.py<br/>Groq LLM (Grounded RAG)"]
    end

    subgraph App["Presentation & Verification"]
        UI["src/app.py<br/>Streamlit + Plotly Dashboard"]
        TESTS["pytest Suite<br/>Risk Logic, RAG Mock, DB Smoke"]
    end

    MART --> SQLA --> ENRICH --> UI
    ENRICH -->|"Merchant Context"| RAG --> UI
    ENRICH -.-> TESTS
    RAG -.-> TESTS
