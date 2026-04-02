import os

import psycopg2
import pytest
from dotenv import load_dotenv

load_dotenv()


def test_database_connection():
    """
    Checking the physical connection to the database using psycopg2
    """
    db_url = os.getenv("DATABASE_URL")

    # We check that the environment variable is loaded at all.
    assert db_url is not None, "DATABASE_URL is not set in environment"

    try:
        conn = psycopg2.connect(db_url, sslmode="prefer")
        assert conn.status == psycopg2.extensions.STATUS_READY
        conn.close()
    except Exception as e:
        pytest.fail(f"Database connection failed: {e}")
