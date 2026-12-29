CREATE OR REPLACE VIEW mart_merchant_fraud_summary AS
SELECT
    m.merchant_id,
    m.merchant_name,
    m.category,
    m.city,
    COUNT(t.txn_id) AS total_txns,
    COUNT(t.txn_id) FILTER (WHERE t.status = 'SUCCESS') AS success_txns,
    COALESCE(SUM(t.amount) FILTER (WHERE t.status = 'SUCCESS'), 0) AS success_volume,
    COUNT(cb.cb_id) AS chargeback_count,
    COALESCE(SUM(cb.cb_amount), 0) AS chargeback_amount,
    ROUND(
        COUNT(cb.cb_id)::numeric
        / NULLIF(COUNT(t.txn_id) FILTER (WHERE t.status = 'SUCCESS'), 0) * 100,
        2
    ) AS chargeback_rate_pct
FROM dim_merchants m
LEFT JOIN stg_transactions t
    ON m.merchant_id = t.merchant_id
LEFT JOIN fact_chargebacks cb
    ON t.txn_id = cb.txn_id
GROUP BY
    m.merchant_id,
    m.merchant_name,
    m.category,
    m.city;
