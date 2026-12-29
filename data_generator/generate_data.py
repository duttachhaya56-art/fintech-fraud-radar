import random
from datetime import datetime, timedelta
import pandas as pd
from sqlalchemy import text
from src.db_connector import get_engine

random.seed(42)

CITIES = ["Delhi", "Mumbai", "Bengaluru", "Hyderabad", "Pune", "Chennai", "Kolkata", "Jaipur"]
KYC_STATUSES = ["VERIFIED", "PENDING", "REJECTED"]
RISK_TIERS = ["LOW", "MEDIUM", "HIGH"]
CATEGORIES = ["E-Commerce", "Electronics", "Travel", "Gaming", "Food Delivery", "Crypto/Wallet"]
PAYMENT_MODES = ["UPI", "CREDIT_CARD", "DEBIT_CARD", "NET_BANKING"]
TXN_STATUSES = ["SUCCESS", "FAILED", "PENDING"]
DISPUTE_REASONS = [
    "Unauthorized Transaction",
    "Product/Service Not Received",
    "Duplicate Charge",
    "Fraudulent Card Activity",
    "Subscription Cancelled",
]
RESOLUTION_STATUSES = ["OPEN", "WON_BY_MERCHANT", "LOST_TO_CUSTOMER", "UNDER_REVIEW"]


def generate_and_load(num_users=200, num_merchants=40, num_txns=1500, num_chargebacks=120):
    engine = get_engine()
    base_time = datetime(2026, 6, 1, 9, 0, 0)

    # 1. dim_users
    users = []
    for i in range(1, num_users + 1):
        signup = base_time - timedelta(days=random.randint(10, 365))
        users.append({
            "user_id": f"USR{i:05d}",
            "signup_date": signup,
            "home_city": random.choice(CITIES),
            "kyc_status": random.choices(KYC_STATUSES, weights=[0.75, 0.18, 0.07])[0],
            "risk_tier": random.choices(RISK_TIERS, weights=[0.65, 0.25, 0.10])[0],
        })
    df_users = pd.DataFrame(users)

    # 2. dim_merchants
    merchants = []
    for j in range(1, num_merchants + 1):
        onboard = (base_time - timedelta(days=random.randint(30, 500))).date()
        merchants.append({
            "merchant_id": f"MRC{j:04d}",
            "merchant_name": f"Merchant_Hub_{j:02d}",
            "category": random.choice(CATEGORIES),
            "city": random.choice(CITIES),
            "onboarding_date": onboard,
        })
    df_merchants = pd.DataFrame(merchants)

    # 3. fact_transactions
    user_ids = df_users["user_id"].tolist()
    user_city_map = dict(zip(df_users["user_id"], df_users["home_city"]))
    merchant_ids = df_merchants["merchant_id"].tolist()

    txns = []
    for k in range(1, num_txns + 1):
        uid = random.choice(user_ids)
        mid = random.choice(merchant_ids)
        txn_dt = base_time + timedelta(
            days=random.randint(0, 150),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59),
        )
        # ~15% transactions mein different city taaki risk signals aayein
        txn_city = user_city_map[uid] if random.random() < 0.85 else random.choice(CITIES)
        amount = round(random.uniform(150.0, 45000.0), 2)
        txns.append({
            "txn_id": f"TXN{k:07d}",
            "user_id": uid,
            "merchant_id": mid,
            "amount": amount,
            "payment_mode": random.choice(PAYMENT_MODES),
            "device_id": f"DEV_{random.randint(1000, 1600)}",
            "txn_city": txn_city,
            "txn_timestamp": txn_dt,
            "status": random.choices(TXN_STATUSES, weights=[0.86, 0.09, 0.05])[0],
        })
    df_txns = pd.DataFrame(txns)

    # 4. fact_chargebacks (subset of successful transactions)
    success_txns = df_txns[df_txns["status"] == "SUCCESS"].sample(
        n=min(num_chargebacks, len(df_txns[df_txns["status"] == "SUCCESS"])),
        random_state=42,
    )
    chargebacks = []
    for idx, (_, row) in enumerate(success_txns.iterrows(), start=1):
        dispute_dt = row["txn_timestamp"] + timedelta(days=random.randint(1, 25))
        chargebacks.append({
            "cb_id": f"CB{idx:06d}",
            "txn_id": row["txn_id"],
            "dispute_date": dispute_dt,
            "dispute_reason": random.choice(DISPUTE_REASONS),
            "cb_amount": row["amount"],
            "resolution_status": random.choice(RESOLUTION_STATUSES),
        })
    df_chargebacks = pd.DataFrame(chargebacks)

    # Load into PostgreSQL cleanly (idempotent re-run)
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE fact_chargebacks, fact_transactions, dim_merchants, dim_users CASCADE;"))

    df_users.to_sql("dim_users", engine, if_exists="append", index=False, method="multi")
    df_merchants.to_sql("dim_merchants", engine, if_exists="append", index=False, method="multi")
    df_txns.to_sql("fact_transactions", engine, if_exists="append", index=False, method="multi")
    df_chargebacks.to_sql("fact_chargebacks", engine, if_exists="append", index=False, method="multi")

    print(
        f"Loaded successfully! Users: {len(df_users)}, Merchants: {len(df_merchants)}, "
        f"Transactions: {len(df_txns)}, Chargebacks: {len(df_chargebacks)}"
    )


if __name__ == "__main__":
    generate_and_load()