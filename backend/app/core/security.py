"""
This module provides core security utilities for the FastAPI application, including password hashing,
JWT (JSON Web Token) generation, and authentication dependencies. It ensures that all time-based operations
(like token expiration) use UTC-aware datetimes to maintain consistency across the system.
"""

import os
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from psycopg2.extras import RealDictCursor

from app.db.database import get_db_connection

# Load .env config so SECRET_KEY/ALGORITHM/EXPIRY are available
load_dotenv()

# Read secret key from env; auto-generate for local dev if missing
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY or SECRET_KEY == "your-secret-key-here-change-in-production":
    SECRET_KEY = secrets.token_hex(32)  # random 64-hex chars for JWT signing
    print("[AUTO] Generated JWT SECRET_KEY")

# JWT algorithm and token lifetime (default 30 days) derived from env
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 43200))

# Password hashing context (bcrypt) and OAuth2 bearer token extractor
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


# Purpose: verify user-supplied password against stored hash
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)


# Purpose: produce a bcrypt hash for a plaintext password
def get_password_hash(password):
    return pwd_context.hash(password)


# Purpose: build a signed JWT with an expiry carrying provided claims
# How: encodes with SECRET_KEY and ALGORITHM; used by login/register flows
def create_access_token(data: dict) -> Any:
    to_encode = data.copy()
    expire = datetime.now(UTC) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


# Purpose: FastAPI dependency to authenticate requests via Bearer token
# Why: Ensures protected routes only proceed with valid JWT
# How: Decodes JWT and exposes minimal user identity to route handlers
async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict[str, Any]:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: int = payload.get("user_id")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception from None

    # Fetch full user info so 'sub' (email) and 'full_name' are available
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute("SELECT id, email, full_name FROM users WHERE id = %s", (user_id,))
        user = cur.fetchone()
    finally:
        cur.close()
        conn.close()

    if not user:
        raise credentials_exception

    return {"id": user["id"], "sub": user["email"], "full_name": user["full_name"]}
