import uuid

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_user_journey_flow(db_session):
    """
    Full integration test: Registration -> Login -> Create task
    """
    # Using ASGITransport to work with the latest versions of HTTPX
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # --- STEP 1: REGISTRATION ---
        unique_email = f"test_{uuid.uuid4().hex[:6]}@example.com"
        user_data = {"email": unique_email, "password": "strongpassword123", "full_name": "Integration Tester"}

        reg_response = await ac.post("/api/auth/register", json=user_data)
        assert reg_response.status_code == 200, f"Registration failed: {reg_response.text}"

        # --- STEP 2: LOGIN ---
        # Your endpoint expects a JSON (dict) with the key 'email'
        login_payload = {"email": user_data["email"], "password": user_data["password"]}

        login_response = await ac.post("/api/auth/login", json=login_payload)
        assert login_response.status_code == 200, f"Login failed: {login_response.text}"

        login_json = login_response.json()
        token = login_json["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # --- STEP 3: CREATE A TASK ---
        task_data = {
            "title": "Test Integration Task",
            "description": "Verify that tasks are created via API",
            "status": "pending",
        }

        # We assume that tasks_router is connected as /api/tasks or similar
        # If the prefix is ​​different, correct the path below.
        task_response = await ac.post("/api/tasks", json=task_data, headers=headers)

        assert task_response.status_code in [200, 201], f"Task creation failed: {task_response.text}"

        created_task = task_response.json()
        assert created_task["title"] == task_data["title"]
        print(f"\n✅ Integration test passed for user: {unique_email}")
