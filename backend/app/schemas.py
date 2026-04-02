"""
ReTech PRO API - Data Validation Schemas (Pure SQL Implementation)

This module defines Pydantic models used to validate incoming request payloads
and format API responses. Since the system uses direct PostgreSQL queries via
'psycopg2' (without an ORM), these models act as the primary security layer
ensuring data integrity before it reaches the database.

### Key Features:
- **Strict Payload Validation**: Prevents malformed data from reaching SQL
  execution blocks, reducing the risk of runtime database errors.
- **Type Casting**: Automatically converts incoming JSON strings into Python
  'datetime' and 'EmailStr' objects, which are then passed as parameters to
  psycopg2 cursors.
- **Data Consistency**: Ensures that task priorities, statuses, and user
  credentials follow the required schema before any INSERT or UPDATE operations.

### Sections:
- **User/Auth**: OTP-based registration and login flows.
- **Task Management**: CRUD operations for inventory and client tasks.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

# ==================== USER MODELS ====================


class UserCreate(BaseModel):
    """Schema for creating a new user account."""

    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8)


class UserResponse(BaseModel):
    """Schema for returning user information."""

    id: int
    email: EmailStr
    full_name: str

    model_config = ConfigDict(from_attributes=True)


class UpdateProfileSchema(BaseModel):
    """Schema for partial profile updates."""

    full_name: str | None = None
    email: EmailStr | None = None


# ==================== TASK MODELS ====================


class TaskCreate(BaseModel):
    """Schema for creating a new task."""

    title: str = Field(..., min_length=1)
    description: str | None = None
    priority: str = "medium"  # low, medium, high
    status: str = "in_progress"
    due_date: datetime | None = None  # Automated parsing to datetime object
    serial_number: str | None = None
    client_name: str | None = None
    client_email: EmailStr | None = None
    # Basic phone validation: digits, spaces, +, -, ()
    client_phone: str | None = Field(None, pattern=r"^\+?[\d\s\-\(\)]+$")


class TaskUpdate(BaseModel):
    """Schema for updating an existing task (all fields optional)."""

    title: str | None = None
    description: str | None = None
    priority: str | None = None
    status: str | None = None
    due_date: datetime | None = None
    serial_number: str | None = None
    client_name: str | None = None
    client_email: EmailStr | None = None
    client_phone: str | None = None


class TaskResponse(BaseModel):
    """Full task schema for API responses."""

    id: int
    user_id: int
    title: str
    description: str | None
    priority: str
    status: str
    due_date: datetime | None
    serial_number: str | None
    client_name: str | None
    client_email: EmailStr | None
    client_phone: str | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ==================== OTP MODELS ====================


class OTPRequestSignup(UserCreate):
    """Request for OTP during registration (inherits from UserCreate)."""

    full_name: str
    email: EmailStr
    password: str


class OTPRequestLogin(BaseModel):
    """Request for OTP during login."""

    email: EmailStr
    password: str


class OTPVerifySignup(BaseModel):
    """Verification schema for new user registration."""

    otp_id: int
    code: str
    full_name: str
    email: EmailStr
    password: str


class OTPVerifyLogin(BaseModel):
    """Verification schema for existing user login."""

    otp_id: int
    code: str


class OTPResend(BaseModel):
    """Schema to request a new OTP code."""

    otp_id: int
