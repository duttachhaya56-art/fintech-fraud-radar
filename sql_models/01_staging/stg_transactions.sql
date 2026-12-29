CREATE OR REPLACE VIEW stg_transactions AS
WITH deduped AS (
    SELECT
        txn_id,
        user_id,
        merchant_id,
        amount::NUMERIC(12, 2) AS amount,
        UPPER(TRIM(payment_mode)) AS payment_mode,
        NULLIF(TRIM(device_id), '') AS device_id,
        NULLIF(TRIM(txn_city), '') AS txn_city,
        txn_timestamp AS txn_ts_utc,
        (txn_timestamp AT TIME ZONE 'UTC' AT TIME ZONE 'Asia/Kolkata') AS txn_ts_ist,
        UPPER(TRIM(status)) AS status,
        ROW_NUMBER() OVER (
            PARTITION BY txn_id
            ORDER BY txn_timestamp DESC
        ) AS rn
    FROM fact_transactions
)
SELECT
    txn_id,
    user_id,
    merchant_id,
    amount,
    payment_mode,
    COALESCE(device_id, 'UNKNOWN_DEVICE') AS device_id,
    COALESCE(txn_city, 'UNKNOWN_CITY') AS txn_city,
    txn_ts_utc,
    txn_ts_ist,
    status,
    (device_id IS NULL OR txn_city IS NULL) AS has_missing_context
FROM deduped
WHERE rn = 1;
