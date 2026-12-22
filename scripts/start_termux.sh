#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

if [ ! -f pyproject.toml ] || [ ! -d src/aashu_quantum ]; then
  echo "Run this script from the AASHU-QUANTUM-OS repository root."
  exit 1
fi

python -m pip install -e .
echo "Starting paper-only API on http://127.0.0.1:8000"
exec python -m aashu_quantum.api.server
