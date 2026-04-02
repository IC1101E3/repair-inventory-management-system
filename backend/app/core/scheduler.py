# File is a concise module for managing delayed operations in a FastAPI application.

import logging
from zoneinfo import ZoneInfo

from apscheduler.events import EVENT_JOB_ERROR, EVENT_JOB_EXECUTED
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.schedulers.asyncio import AsyncIOScheduler

# 1. Setting up logging (to see success/errors in the console)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("scheduler")

# 2. Storage configuration (currently in memory, but can be easily replaced with a DB)
jobstores = {"default": MemoryJobStore()}

# 3. Initializing the scheduler with UTC timezone reference
scheduler = AsyncIOScheduler(jobstores=jobstores, timezone=ZoneInfo("UTC"))


# 4. Listener function for monitoring task status
def job_listener(event):
    if event.exception:
        logger.error(f"❌ Task {event.job_id} completed with an error: {event.exception}")
    else:
        logger.info(f"✅ Task {event.job_id} successfully completed.")


# 5. Connecting the listener to the scheduler
scheduler.add_listener(job_listener, EVENT_JOB_EXECUTED | EVENT_JOB_ERROR)
