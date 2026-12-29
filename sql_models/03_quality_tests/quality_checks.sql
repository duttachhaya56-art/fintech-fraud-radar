-- 1. Row Count Summary
SELECT 'dim_users' AS table_name, COUNT(*) AS row_count FROM dim_users
UNION ALL
SELECT 'dim_merchants', COUNT(*) FROM dim_merchants
UNION ALL
SELECT 'fact_transactions', COUNT(*) FROM fact_transactions
UNION ALL
SELECT 'fact_chargebacks', COUNT(*) FROM fact_chargebacks
UNION ALL
SELECT 'stg_transactions', COUNT(*) FROM stg_transactions;

-- 2. Duplicate txn_id Check in Staging (Should be 0)
SELECT txn_id, COUNT(*) AS dup_count
FROM stg_transactions
GROUP BY txn_id
HAVING COUNT(*) > 1;

-- 3. Negative or Zero Amount Check (Should be 0)
SELECT 'invalid_txn_amount' AS check_name, COUNT(*) AS issue_count
FROM stg_transactions
WHERE amount <= 0
UNION ALL
SELECT 'invalid_cb_amount', COUNT(*)
FROM fact_chargebacks
WHERE cb_amount <= 0;

-- 4. Orphan Foreign Key Check (Should be 0)
SELECT 'orphan_txn_user' AS check_name, COUNT(*) AS issue_count
FROM stg_transactions t
LEFT JOIN dim_users u ON t.user_id = u.user_id
WHERE u.user_id IS NULL
UNION ALL
SELECT 'orphan_txn_merchant', COUNT(*)
FROM stg_transactions t
LEFT JOIN dim_merchants m ON t.merchant_id = m.merchant_id
WHERE m.merchant_id IS NULL
UNION ALL
SELECT 'orphan_cb_txn', COUNT(*)
FROM fact_chargebacks cb
LEFT JOIN stg_transactions t ON cb.txn_id = t.txn_id
WHERE t.txn_id IS NULL;

-- 5. Chargeback Amount Greater Than Transaction Amount (Should be 0)
SELECT cb.cb_id, cb.txn_id, cb.cb_amount, t.amount AS txn_amount
FROM fact_chargebacks cb
JOIN stg_transactions t ON cb.txn_id = t.txn_id
WHERE cb.cb_amount > t.amount;
