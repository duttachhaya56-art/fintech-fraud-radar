import os
import pandas as pd
import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv(override=True)


@pytest.mark.skipif(not os.getenv("DATABASE_URL"), reason="DATABASE_URL not set")
def test_mart_merchant_fraud_summary_live():
    engine = create_engine(os.getenv("DATABASE_URL"))
    df = pd.read_sql("SELECT * FROM mart_merchant_fraud_summary LIMIT 5;", engine)
    assert not df.empty
    assert "merchant_id" in df.columns
