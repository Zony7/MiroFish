#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"
NODE_BIN="${NODE_BIN:-npm}"

cd "$ROOT_DIR"

echo "[1/3] checking .env"
if [[ ! -f ".env" ]]; then
  echo "Missing .env. Copy .env.example to .env and fill the keys first."
  exit 1
fi

echo "[2/3] setting up backend venv with ${PYTHON_BIN}"
"${PYTHON_BIN}" -m venv backend/.venv
source backend/.venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r backend/requirements-mimoroot.txt
deactivate

echo "[3/3] installing frontend dependencies"
cd frontend
"${NODE_BIN}" install

echo
echo "Bootstrap complete."
echo "Run backend with: bash ./scripts/start-backend.sh"
echo "Run frontend with: bash ./scripts/start-frontend.sh"
