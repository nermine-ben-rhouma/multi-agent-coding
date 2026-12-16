import os
from urllib.parse import quote_plus

from dotenv import load_dotenv

load_dotenv()


def get_db_uri() -> str:
    user = quote_plus(os.getenv("POSTGRES_USER", "agents"))
    password = quote_plus(os.getenv("POSTGRES_PASSWORD", ""))
    db = os.getenv("POSTGRES_DB", "agents")
    return f"postgresql://{user}:{password}@127.0.0.1:5432/{db}?sslmode=disable"