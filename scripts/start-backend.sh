#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ ! -f ".env" ]]; then
  echo "Missing .env. Copy .env.example to .env and fill the keys first."
  exit 1
fi

if [[ ! -x "backend/.venv/bin/python" ]]; then
  echo "Missing backend virtualenv. Run: bash ./scripts/bootstrap-mimoroot.sh"
  exit 1
fi

cd backend
exec .venv/bin/python run.py
