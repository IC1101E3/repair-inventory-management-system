@echo off
echo.
echo =====================================================
echo   ReTech PRO API - Setup Script (uv version)
echo =====================================================
echo.

:: Check uv
uv --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] uv is not installed! 
    echo Install it with: powershell -c "irm https://astral.sh | iex"
    pause
    exit /b
)

:: Backend Setup
echo [*] Setting up Backend with uv...
cd backend
call uv sync

if not exist ".env" (
    if exist ".env.example" copy .env.example .env
)
cd ..

:: Frontend Setup (npm)
echo.
echo [*] Setting up Frontend...
cd frontend
call npm install
if not exist ".env" (
    if exist ".env.example" copy .env.example .env
)
cd ..

echo.
echo [+] Setup complete!
echo.
echo Next steps:
echo 1. Run Backend: cd backend ^&^& uv run uvicorn app.main:app --reload
echo 2. Run Frontend: cd frontend ^&^& npm start
pause












