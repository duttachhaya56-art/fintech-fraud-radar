import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()


def get_engine():
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise ValueError("DATABASE_URL .env file mein nahi mila.")
    return create_engine(database_url, pool_pre_ping=True)


if __name__ == "__main__":
    engine = get_engine()
    with engine.connect() as conn:
        version = conn.execute(text("SELECT version();")).scalar()
        print("Connected to Cloud PostgreSQL:", version)