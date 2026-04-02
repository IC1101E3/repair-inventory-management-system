"""
This module manages database connectivity and schema initialization.
It provides a SQLAlchemy session factory (get_db) for ORM operations
and a raw psycopg2 connection for idempotent table creation during the application startup event.
"""

import os
from typing import Any

import psycopg2
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Load environment variables so DATABASE_URL is available
load_dotenv()

# Connection string for PostgreSQL (e.g., postgresql://user:pass@host:port/db)
SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL")
if not SQLALCHEMY_DATABASE_URL:
    raise ValueError("DATABASE_URL is not set in environment variables")

# Create engine and session factory; no autocommit/autoflush for explicit control
engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# FastAPI dependency that yields a DB session and ensures proper cleanup
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_db_connection() -> Any:
    """Open a psycopg2 connection using DATABASE_URL (sslmode preferred)."""
    return psycopg2.connect(os.getenv("DATABASE_URL"), sslmode="prefer")


# ==================== STARTUP EVENT ====================
# Purpose: Create tables idempotently to support local dev and ephemeral hosts


async def startup_event():
    """Initialize database tables on startup"""
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
    CREATE OR REPLACE FUNCTION update_modified_column()
    RETURNS TRIGGER AS $$
    BEGIN
        NEW.updated_at = CURRENT_TIMESTAMP;
        RETURN NEW;
    END;
    $$ language 'plpgsql';
    """)

    # Create users table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            email VARCHAR(255) UNIQUE NOT NULL,
            hashed_password VARCHAR(255) NOT NULL,
            full_name VARCHAR(255),
            created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Create tasks table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id SERIAL PRIMARY KEY,
            title VARCHAR(255) NOT NULL,
            serial_number VARCHAR(255),
            description TEXT,
            client_name VARCHAR(255),
            client_email VARCHAR(255),
            client_phone VARCHAR(50),   
            priority VARCHAR(50) DEFAULT 'medium',
            status VARCHAR(50) DEFAULT 'in_progress',
            due_date DATE,
            user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
            created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cur.execute("""
    DROP TRIGGER IF EXISTS update_tasks_modtime ON tasks;
    CREATE TRIGGER update_tasks_modtime
    BEFORE UPDATE ON tasks
    FOR EACH ROW
    EXECUTE PROCEDURE update_modified_column();
    """)

    # Create OTP table for auth flows
    cur.execute("""
        CREATE TABLE IF NOT EXISTS otps (
            id SERIAL PRIMARY KEY,
            email VARCHAR(255) NOT NULL,
            code VARCHAR(10) NOT NULL,
            purpose VARCHAR(20) NOT NULL,
            expires_at TIMESTAMPTZ NOT NULL,
            used BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    cur.close()
    conn.close()
    print("✅ Database tables initialized with UTC support and triggers")
