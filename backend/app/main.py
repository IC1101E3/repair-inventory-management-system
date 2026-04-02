"""
ReTech PRO - Core Application Module

This module serves as the entry point and configuration hub for the ReTech
Inventory Management System backend. It initializes the FastAPI application,
manages lifecycle events, configures security headers, and attaches routers.

### Core Responsibilities:
- **Lifecycle Management**: Uses an async lifespan context manager to initialize
  the database connection and start/stop the APScheduler background tasks.
- **CORS Configuration**: Implements a dynamic Cross-Origin Resource Sharing (CORS)
  policy supporting local development (localhost) and production domains via
  environment variables and regex.
- **Routing**: Centralizes API endpoints by including sub-routers for
  Authentication (AUTH) and Task Management (TASKS).
- **Health Monitoring**: Provides root and '/api/health' endpoints for
  service status verification.

### Tech Stack:
- **Framework**: FastAPI (Asynchronous Server Gateway Interface).
- **Database Driver**: psycopg2 for PostgreSQL access.
- **Security**: jose/passlib for JWT handling and bcrypt password hashing.
- **Task Scheduling**: APScheduler for background reminders and automated jobs.

### Environment Variables:
- `CORS_ORIGINS`: Comma-separated list of allowed origins.
- `CORS_ORIGIN_REGEX`: Regex pattern for flexible domain matching.

Usage:
    Run the application using an ASGI server (e.g., uvicorn):
    $ uvicorn app.main:app --reload
"""

import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import datetime

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers.auth import router as auth_router
from app.api.routers.tasks import router as tasks_router
from app.core.scheduler import scheduler
from app.db.database import startup_event

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    # --- AT START-UP ---
    await startup_event()  # Database initialization
    scheduler.start()  # Launch the scheduler here
    print("⏰ Scheduler started")
    yield
    # --- WHEN TURNED OFF ---
    scheduler.shutdown()  # It is important to stop it when shutting down the server.
    print("⏰ Scheduler shut down")


# App factory: exposes OpenAPI and route table used by the React client
app = FastAPI(title="ReTech PRO", version="1.0.0", lifespan=lifespan)


# CORS configuration
# Purpose: allow front-end origins during development/preview and production
# Why: Browser requests require explicit origin permissions for API calls
# How: Allow list + regex cover localhost
cors_origins_env = os.getenv("CORS_ORIGINS", "").strip()
allow_origins = (
    [o.strip() for o in cors_origins_env.split(",") if o.strip()]
    if cors_origins_env
    else ["http://localhost:3000", "http://127.0.0.1:3000"]
)


# Allow all preview + production domains by default.
# You can override with CORS_ORIGIN_REGEX (e.g. https://(www\\.)?yourdomain\\.com)
allow_origin_regex = os.getenv("CORS_ORIGIN_REGEX")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_origin_regex=allow_origin_regex,
    # You're using JWT in Authorization header (not cookies), so credentials are not required.
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# CONNECTING ROUTERS
app.include_router(auth_router)
app.include_router(tasks_router)


@app.get("/")
async def root() -> dict[str, str]:
    """Health check endpoint"""
    return {"message": "ReTech PRO: Repair Inventory Management System", "version": "1.0.0", "status": "active"}


@app.get("/api/health")
async def health_check() -> dict[str, str]:
    """API health check"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}
