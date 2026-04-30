#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [ ! -x ".venv/bin/python" ]; then
  echo "No existe .venv. Crea el entorno e instala dependencias:"
  echo "python -m venv .venv"
  echo "source .venv/bin/activate"
  echo "pip install -r requirements.txt"
  exit 1
fi

if [ ! -f ".env" ]; then
  echo "No existe .env. Copia .env.example y configura NVIDIA_API_KEY:"
  echo "cp .env.example .env"
  exit 1
fi

HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8000}"

exec .venv/bin/uvicorn app.main:app --host "$HOST" --port "$PORT" --reload
