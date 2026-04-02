"""
This file is a FastAPI router that handles user authentication and
profile management using a PostgreSQL database (via psycopg2).
It supports both a "classic" email/password flow and a more secure
One-Time Password (OTP) flow for registration and login
"""

import random
from datetime import datetime, timedelta
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from psycopg2.extras import RealDictCursor

from app.core.security import (
    create_access_token,
    get_current_user,
    get_password_hash,
    verify_password,
)
from app.db.database import get_db_connection
from app.email_service import (
    send_account_created_email,
    send_login_notification_email,
    send_login_otp_email,
    send_signup_otp_email,
)
from app.schemas import (
    OTPRequestLogin,
    OTPRequestSignup,
    OTPResend,
    OTPVerifyLogin,
    OTPVerifySignup,
    UpdateProfileSchema,
    UserCreate,
)

router = APIRouter(prefix="/api/auth", tags=["Auth"])


# ==================== AUTH ENDPOINTS ====================
@router.post("/register", response_model=dict)
async def register(user: UserCreate, background_tasks: BackgroundTasks) -> dict[str, Any]:
    """Register a new user (no OTP, classic flow)"""
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # Check if user exists
    cur.execute("SELECT id FROM users WHERE email = %s", (user.email,))
    if cur.fetchone():
        cur.close()
        conn.close()
        raise HTTPException(status_code=400, detail="Email already registered")

    # Create user
    hashed_password = get_password_hash(user.password)
    cur.execute(
        "INSERT INTO users (email, hashed_password, full_name) VALUES (%s, %s, %s) RETURNING id, email, full_name",
        (user.email, hashed_password, user.full_name),
    )
    new_user = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()

    # Create access token
    access_token = create_access_token(data={"user_id": new_user["id"]})

    # Send account-created notification
    background_tasks.add_task(send_account_created_email, new_user["email"], new_user["full_name"])

    return {
        "access_token": access_token,
        "token_type": "bearer",  # nosec
        "user": {"id": new_user["id"], "email": new_user["email"], "fullName": new_user["full_name"]},
    }


@router.post("/login", response_model=dict)
async def login(credentials: dict, background_tasks: BackgroundTasks) -> dict[str, Any]:
    """Login user (no OTP, classic flow)"""
    email = credentials.get("email")
    password = credentials.get("password")

    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM users WHERE email = %s", (email,))
    user = cur.fetchone()
    cur.close()
    conn.close()

    if not user or not verify_password(password, user["hashed_password"]):
        raise HTTPException(status_code=400, detail="Incorrect email or password")

    access_token = create_access_token(data={"user_id": user["id"]})

    # Send login notification
    background_tasks.add_task(send_login_notification_email, user["email"])

    return {
        "access_token": access_token,
        "token_type": "bearer",  # nosec
        "user": {"id": user["id"], "email": user["email"], "fullName": user.get("full_name", user.get("name", "User"))},
    }


@router.post("/request-signup-otp", response_model=dict)
async def request_signup_otp(payload: OTPRequestSignup, background_tasks: BackgroundTasks) -> dict[str, Any]:
    """Start signup flow: create OTP and email it (10 min validity)"""
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # Check if user already exists
    cur.execute("SELECT id FROM users WHERE email = %s", (payload.email,))
    if cur.fetchone():
        cur.close()
        conn.close()
        raise HTTPException(status_code=400, detail="Email already registered")

    code = f"{random.randint(100000, 999999)}"
    expires_at = datetime.now() + timedelta(minutes=10)

    cur.execute(
        """
        INSERT INTO otps (email, code, purpose, expires_at)
        VALUES (%s, %s, %s, %s)
        RETURNING id, expires_at
        """,
        (payload.email, code, "signup", expires_at),
    )
    otp_row = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()

    background_tasks.add_task(send_signup_otp_email, payload.email, code)

    return {
        "otpId": otp_row["id"],
        "expiresAt": otp_row["expires_at"].isoformat(),
        "message": "OTP sent to your email for signup verification",
    }


@router.post("/verify-signup-otp", response_model=dict)
async def verify_signup_otp(payload: OTPVerifySignup, background_tasks: BackgroundTasks) -> dict[str, Any]:
    """Verify signup OTP and create account if valid"""
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    cur.execute(
        """
        SELECT id, email, code, purpose, expires_at, used
        FROM otps
        WHERE id = %s AND email = %s AND purpose = 'signup'
        """,
        (payload.otp_id, payload.email),
    )
    otp = cur.fetchone()

    now = datetime.now()
    if not otp or otp["used"] or otp["code"] != payload.code or otp["expires_at"] < now:
        cur.close()
        conn.close()
        raise HTTPException(status_code=400, detail="Invalid or expired OTP")

    # Mark OTP as used
    cur.execute("UPDATE otps SET used = TRUE WHERE id = %s", (payload.otp_id,))

    # Ensure user does not already exist
    cur.execute("SELECT id FROM users WHERE email = %s", (payload.email,))
    if cur.fetchone():
        conn.commit()
        cur.close()
        conn.close()
        raise HTTPException(status_code=400, detail="Email already registered")

    # Create user
    hashed_password = get_password_hash(payload.password)
    cur.execute(
        """
        INSERT INTO users (email, hashed_password, full_name)
        VALUES (%s, %s, %s)
        RETURNING id, email, full_name
        """,
        (payload.email, hashed_password, payload.full_name),
    )
    new_user = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()

    access_token = create_access_token(data={"user_id": new_user["id"]})

    # Send account-created notification
    background_tasks.add_task(send_account_created_email, new_user["email"], new_user["full_name"])

    return {
        "access_token": access_token,
        "token_type": "bearer",  # nosec
        "user": {
            "id": new_user["id"],
            "email": new_user["email"],
            "fullName": new_user["full_name"],
        },
    }


@router.post("/request-login-otp", response_model=dict)
async def request_login_otp(payload: OTPRequestLogin, background_tasks: BackgroundTasks) -> dict[str, Any]:
    """Start login flow: verify password, then email OTP (10 min validity)"""
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    cur.execute("SELECT * FROM users WHERE email = %s", (payload.email,))
    user = cur.fetchone()

    if not user or not verify_password(payload.password, user["hashed_password"]):
        cur.close()
        conn.close()
        raise HTTPException(status_code=400, detail="Incorrect email or password")

    code = f"{random.randint(100000, 999999)}"
    expires_at = datetime.now() + timedelta(minutes=10)

    cur.execute(
        """
        INSERT INTO otps (email, code, purpose, expires_at)
        VALUES (%s, %s, %s, %s)
        RETURNING id, expires_at
        """,
        (payload.email, code, "login", expires_at),
    )
    otp_row = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()

    background_tasks.add_task(send_login_otp_email, payload.email, code)

    return {
        "otpId": otp_row["id"],
        "expiresAt": otp_row["expires_at"].isoformat(),
        "message": "OTP sent to your email for login verification",
    }


@router.post("/verify-login-otp", response_model=dict)
async def verify_login_otp(payload: OTPVerifyLogin, background_tasks: BackgroundTasks) -> dict[str, Any]:
    """Verify login OTP and issue JWT token if valid"""
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    cur.execute(
        """
        SELECT id, email, code, purpose, expires_at, used
        FROM otps
        WHERE id = %s AND purpose = 'login'
        """,
        (payload.otp_id,),
    )
    otp = cur.fetchone()

    now = datetime.now()
    if not otp or otp["used"] or otp["code"] != payload.code or otp["expires_at"] < now:
        cur.close()
        conn.close()
        raise HTTPException(status_code=400, detail="Invalid or expired OTP")

    # Mark OTP as used
    cur.execute("UPDATE otps SET used = TRUE WHERE id = %s", (payload.otp_id,))

    # Fetch user
    cur.execute("SELECT id, email, full_name FROM users WHERE email = %s", (otp["email"],))
    user = cur.fetchone()
    if not user:
        conn.commit()
        cur.close()
        conn.close()
        raise HTTPException(status_code=404, detail="User not found")

    access_token = create_access_token(data={"user_id": user["id"]})
    conn.commit()
    cur.close()
    conn.close()

    # Send login notification email
    background_tasks.add_task(send_login_notification_email, user["email"])

    return {
        "access_token": access_token,
        "token_type": "bearer",  # nosec
        "user": {
            "id": user["id"],
            "email": user["email"],
            "fullName": user.get("full_name", "User"),
        },
    }


@router.post("/resend-otp", response_model=dict)
async def resend_otp(payload: OTPResend, background_tasks: BackgroundTasks) -> dict[str, Any]:
    """Resend an existing (still-valid) OTP and extend expiry by 10 minutes"""
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    cur.execute(
        """
        SELECT id, email, purpose, expires_at, used
        FROM otps
        WHERE id = %s
        """,
        (payload.otp_id,),
    )
    otp = cur.fetchone()

    now = datetime.now()
    if not otp or otp["used"] or otp["expires_at"] < now:
        cur.close()
        conn.close()
        raise HTTPException(status_code=400, detail="OTP expired. Please start again.")

    new_code = f"{random.randint(100000, 999999)}"
    new_expires = datetime.now() + timedelta(minutes=10)

    cur.execute(
        "UPDATE otps SET code = %s, expires_at = %s WHERE id = %s",
        (new_code, new_expires, payload.otp_id),
    )
    conn.commit()
    cur.close()
    conn.close()

    if otp["purpose"] == "signup":
        background_tasks.add_task(send_signup_otp_email, otp["email"], new_code)
    else:
        background_tasks.add_task(send_login_otp_email, otp["email"], new_code)

    return {
        "message": "OTP resent to your email",
        "expiresAt": new_expires.isoformat(),
    }


@router.get("/me", response_model=dict)
async def get_current_user_info(current_user: dict = Depends(get_current_user)) -> dict[str, Any]:
    """Get current user info"""
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT id, email, full_name FROM users WHERE id = %s", (current_user["id"],))
    user = cur.fetchone()
    cur.close()
    conn.close()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return {"id": user["id"], "email": user["email"], "fullName": user.get("full_name", "User")}


# NEW: UPDATE PROFILE ENDPOINT
# Purpose: Allow users to change name (and optionally email) from Settings page
@router.put("/profile", response_model=dict)
async def update_profile(
    profile: UpdateProfileSchema, current_user: dict = Depends(get_current_user)
) -> dict[str, Any]:
    """Update user profile (name/email) - Settings page"""
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # Check if email already exists (if changing email)
    if profile.email and profile.email != current_user.get("sub", ""):
        cur.execute("SELECT id FROM users WHERE email = %s AND id != %s", (profile.email, current_user["id"]))
        if cur.fetchone():
            cur.close()
            conn.close()
            raise HTTPException(status_code=400, detail="Email already taken")

    # Build update query
    update_fields = []
    values = []

    if profile.full_name:
        update_fields.append("full_name = %s")
        values.append(profile.full_name)

    if profile.email:
        update_fields.append("email = %s")
        values.append(profile.email)

    if not update_fields:
        cur.close()
        conn.close()
        raise HTTPException(status_code=400, detail="No fields to update")

    values.extend([current_user["id"]])

    # nosec B608
    query = f""" 
        UPDATE users 
        SET {", ".join(update_fields)}
        WHERE id = %s 
        RETURNING id, email, full_name
    """

    cur.execute(query, values)
    updated_user = cur.fetchone()

    if not updated_user:
        cur.close()
        conn.close()
        raise HTTPException(status_code=404, detail="User not found")

    conn.commit()
    cur.close()
    conn.close()

    return {
        "user": {"id": updated_user["id"], "email": updated_user["email"], "fullName": updated_user["full_name"]},
        "message": "Profile updated successfully",
    }


# New GET endpoint for fetching profile
@router.get("/profile", response_model=dict)
async def get_profile(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:  # noqa: B008
    return {
        "user": {"id": current_user["id"], "email": current_user["sub"], "full_name": current_user.get("full_name", "")}
    }
