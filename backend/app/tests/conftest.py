import pytest_asyncio
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import SQLALCHEMY_DATABASE_URL, startup_event

# Use the same database but we will wrap tests in transactions
engine = create_engine(SQLALCHEMY_DATABASE_URL)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest_asyncio.fixture(scope="session", autouse=True)
async def initialize_db():
    """
    Initializes the database once per test session.
    Uses your existing startup_event to ensure triggers and TIMESTAMPTZ are set.
    """
    await startup_event()
    yield
    # Optional: Drop tables or clean up after all tests are done
    # Base.metadata.drop_all(bind=engine)


@pytest_asyncio.fixture(scope="function")
def db_session():
    """
    Provides a clean SQLAlchemy session for every test.
    Everything is rolled back at the end of the test.
    """
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()
