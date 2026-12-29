
import pandas as pd
from src.app import classify_risk, enrich_fraud_df


def test_classify_risk_thresholds():
    assert classify_risk(0.0) == "Low Risk"
    assert classify_risk(0.74) == "Low Risk"
    assert classify_risk(0.75) == "Watchlist"
    assert classify_risk(1.50) == "Watchlist"
    assert classify_risk(1.51) == "High Risk"


def test_enrich_fraud_df_handles_zero_and_rates():
    raw = pd.DataFrame(
        [
            {
                "merchant_id": "M1",
                "total_txns": 100,
                "success_txns": 90,
                "success_volume": 10000,
                "chargeback_count": 2,
                "chargeback_amount": 500,
            },
            {
                "merchant_id": "M2",
                "total_txns": 0,
                "success_txns": 0,
                "success_volume": 0,
                "chargeback_count": 0,
                "chargeback_amount": 0,
            },
        ]
    )

    out = enrich_fraud_df(raw)
    assert out.loc[0, "chargeback_rate_pct"] == 2.0
    assert out.loc[0, "risk_tier"] == "High Risk"
    assert out.loc[1, "chargeback_rate_pct"] == 0.0
    assert out.loc[1, "risk_tier"] == "Low Risk"
