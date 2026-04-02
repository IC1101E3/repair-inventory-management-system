# Using a standard lightweight Python image
FROM python:3.12-alpine

# Copy the uv binary files from the official image
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# 1. Install curl (required for healthcheck to work in docker-compose)
RUN apk add --no-cache curl

# 2. Set the working directory
WORKDIR /app

# 3. First, we copy only the dependency files
COPY pyproject.toml uv.lock ./

# 4. Synchronizing dependencies
RUN uv sync --frozen --no-cache

# 5. Copy the rest of the application's source code
COPY . .

# 6. Opening the port
EXPOSE 8000

# 7. Launch the application via uv
# Use --no-dev if you don't need development tools.
CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

