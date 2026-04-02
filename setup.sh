#!/bin/bash
set -e

echo -e "🚀 Setting up ReTech PRO API with uv..."

# Проверка uv
if ! command -v uv &> /dev/null; then
    echo "uv not found. Installing..."
    curl -LsSf https://astral.sh | sh
    source $HOME/.cargo/env
fi

# Backend
echo "📦 Setting up Backend..."
cd backend
uv sync

if [ ! -f ".env" ]; then
    [ -f ".env.example" ] && cp .env.example .env
fi
cd ..

# Frontend
echo "📦 Setting up Frontend..."
cd frontend
npm install
[ ! -f ".env" ] && [ -f ".env.example" ] && cp .env.example .env
cd ..

echo -e "\n✅ Setup complete!"
echo "Run Backend: cd backend && uv run uvicorn app.main:app --reload"
echo "Run Frontend: cd frontend && npm start"

