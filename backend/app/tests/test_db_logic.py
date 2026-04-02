from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text


@pytest.mark.asyncio
async def test_db_timezone_consistency(db_session):
    """Checks if DB stores and returns UTC (TIMESTAMPTZ) correctly"""
    # 1. Insert data using the session from conftest
    db_session.execute(
        text("INSERT INTO users (email, hashed_password) VALUES (:e, :p)"), {"e": "test_tz@example.com", "p": "hash"}
    )
    db_session.flush()  # Send to DB but don't commit yet

    # 2. Retrieve time
    result = db_session.execute(
        text("SELECT created_at FROM users WHERE email = :e"), {"e": "test_tz@example.com"}
    ).scalar()  # .scalar() gets the first column of the first row

    now_utc = datetime.now(UTC)

    assert result.tzinfo is not None, "Error: DB returned naive datetime!"
    assert abs((now_utc - result).total_seconds()) < 5


@pytest.mark.asyncio
async def test_updated_at_trigger(db_session):
    """Checks if SQL trigger automatically updates updated_at"""
    past_time = datetime.now(UTC) - timedelta(hours=1)

    # Insert task
    db_session.execute(
        text("""
        INSERT INTO tasks (title, status, updated_at) 
        VALUES ('Trigger Task', 'new', :t)
    """),
        {"t": past_time},
    )
    db_session.flush()

    # Update task
    db_session.execute(text("UPDATE tasks SET status = 'done' WHERE title = 'Trigger Task'"))
    db_session.flush()

    # Check update time
    updated_time = db_session.execute(text("SELECT updated_at FROM tasks WHERE title = 'Trigger Task'")).scalar()

    now = datetime.now(UTC)
    assert abs((now - updated_time).total_seconds()) < 2
    # No manual DELETE needed! transaction.rollback() in conftest handles it.
