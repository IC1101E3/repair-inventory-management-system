"""
This file defines a FastAPI router for managing a Task Management System.
It provides a full CRUD (Create, Read, Update, Delete) interface for tasks,
integrated with an email notification system and a task scheduler.
"""

from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from psycopg2.extras import RealDictCursor

from app.core.scheduler import scheduler
from app.core.security import get_current_user
from app.db.database import get_db_connection
from app.email_service import (
    send_task_completed_email,
    send_task_created_email,
    send_task_deleted_email,
    send_task_reminder_email,
)
from app.schemas import TaskCreate

router = APIRouter(prefix="/api", tags=["Tasks"])

# ==================== TASK ENDPOINTS ====================
# CRUD endpoints bound to authenticated user_id with notification hooks


@router.get("/tasks", response_model=list[dict])
async def get_tasks(current_user: dict = Depends(get_current_user)) -> list[dict[str, Any]]:
    """Get all tasks for current user"""
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute(
        """
        SELECT 
        id, title, description, priority, status, due_date, 
        client_name, client_email, client_phone, 
        created_at, updated_at, user_id 
        FROM tasks
        WHERE user_id = %s
        ORDER BY created_at DESC
        """,
        (current_user["id"],),
    )
    tasks = cur.fetchall()
    cur.close()
    conn.close()

    return [dict(task) for task in tasks]


@router.post("/tasks", response_model=dict)
async def create_task(
    task: TaskCreate, background_tasks: BackgroundTasks, current_user: dict = Depends(get_current_user)
) -> dict[str, Any]:
    """Create a new task"""
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # Get user email
    cur.execute("SELECT email FROM users WHERE id = %s", (current_user["id"],))
    user = cur.fetchone()
    user_email = user["email"]

    # Create task
    cur.execute(
        """
        INSERT INTO tasks (
            title, description, priority, status, due_date, user_id,
            serial_number, client_name, client_email, client_phone
        ) 
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) 
        RETURNING *
        """,
        (
            task.title,
            task.description,
            task.priority,
            task.status,
            task.due_date,
            current_user["id"],
            task.serial_number,
            task.client_name,
            task.client_email,
            task.client_phone,
        ),
    )
    new_task = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()

    # Send immediate notification
    background_tasks.add_task(
        send_task_created_email, user_email, new_task["title"], new_task["description"] or "", new_task["due_date"]
    )

    # Schedule reminder email after 1 minute
    # scheduler = request.app.state.scheduler
    run_at = datetime.now(UTC) + timedelta(minutes=1)

    scheduler.add_job(
        send_task_reminder_email,
        "date",
        run_date=run_at,
        args=[user_email, new_task["title"], new_task["description"] or ""],
        id=f"email_reminder_{new_task['id']}",
    )

    return dict(new_task)


@router.put("/tasks/{task_id}", response_model=dict)
async def update_task(
    task_id: int, task_update: dict, background_tasks: BackgroundTasks, current_user: dict = Depends(get_current_user)
) -> dict[str, Any]:
    """Update a task"""
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # Get user email and old task status
    cur.execute("SELECT email FROM users WHERE id = %s", (current_user["id"],))
    user = cur.fetchone()
    user_email = user["email"]

    cur.execute("SELECT status, title FROM tasks WHERE id = %s AND user_id = %s", (task_id, current_user["id"]))
    old_task = cur.fetchone()

    if not old_task:
        cur.close()
        conn.close()
        raise HTTPException(status_code=404, detail="Task not found")

    old_status = old_task["status"]
    task_title = old_task["title"]

    # Build update query dynamically
    update_fields = []
    values = []

    if "title" in task_update and task_update["title"]:
        update_fields.append("title = %s")
        values.append(task_update["title"])
        task_title = task_update["title"]

    if "serial_number" in task_update:
        update_fields.append("serial_number = %s")
        values.append(task_update["serial_number"])

    if "description" in task_update:
        update_fields.append("description = %s")
        values.append(task_update["description"])

    if "priority" in task_update and task_update["priority"]:
        update_fields.append("priority = %s")
        values.append(task_update["priority"])

    if "status" in task_update and task_update["status"]:
        update_fields.append("status = %s")
        values.append(task_update["status"])

        # Send completion email if status changed to completed
        if old_status != "completed" and task_update["status"] == "completed":
            background_tasks.add_task(send_task_completed_email, user_email, task_title)

    if "due_date" in task_update:
        update_fields.append("due_date = %s")
        values.append(task_update["due_date"])

    if "client_name" in task_update:
        update_fields.append("client_name = %s")
        values.append(task_update["client_name"])

    if "client_email" in task_update:
        update_fields.append("client_email = %s")
        values.append(task_update["client_email"])

    if "client_phone" in task_update:
        update_fields.append("client_phone = %s")
        values.append(task_update["client_phone"])

    if not update_fields:
        cur.close()
        conn.close()
        return dict(old_task)

    update_fields.append("updated_at = CURRENT_TIMESTAMP")
    values.extend([task_id, current_user["id"]])

    # nosec B608
    query = f"""
        UPDATE tasks 
        SET {", ".join(update_fields)}
        WHERE id = %s AND user_id = %s 
        RETURNING id, title, serial_number, description, priority, status, 
                  due_date, client_name, client_email, client_phone,
                  created_at, updated_at, user_id
    """

    cur.execute(query, values)
    updated_task = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()

    return dict(updated_task)


@router.delete("/tasks/{task_id}")
async def delete_task(
    task_id: int, background_tasks: BackgroundTasks, current_user: dict = Depends(get_current_user)
) -> dict[str, Any]:
    """Delete a task"""
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # Get user email and task title
    cur.execute("SELECT email FROM users WHERE id = %s", (current_user["id"],))
    user = cur.fetchone()
    user_email = user["email"]

    cur.execute("SELECT title FROM tasks WHERE id = %s AND user_id = %s", (task_id, current_user["id"]))
    task = cur.fetchone()

    if not task:
        cur.close()
        conn.close()
        raise HTTPException(status_code=404, detail="Task not found")

    task_title = task["title"]

    # Delete task
    cur.execute("DELETE FROM tasks WHERE id = %s AND user_id = %s", (task_id, current_user["id"]))
    deleted = cur.rowcount > 0
    conn.commit()
    cur.close()
    conn.close()

    if not deleted:
        raise HTTPException(status_code=404, detail="Task not found")

    # Send deletion notification
    background_tasks.add_task(send_task_deleted_email, user_email, task_title)

    return {"message": "Task deleted successfully", "deleted": True}
