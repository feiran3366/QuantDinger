#!/bin/bash
# Start Axi Quant in Electron dev mode
# Usage: ./scripts/electron-dev.sh
set -e

cd "$(dirname "$0")/.."

# Start Flask backend in background
echo "Starting Flask backend..."
cd backend_api_python
source .venv/bin/activate
python run.py &
FLASK_PID=$!
echo "Flask PID: $FLASK_PID"

# Wait for Flask to be ready (max 30s)
echo "Waiting for Flask to start..."
for i in $(seq 1 30); do
  if curl -s http://localhost:5000/api/health > /dev/null 2>&1; then
    echo "Flask is ready!"
    break
  fi
  sleep 1
done

# Build and start Electron
echo "Starting Electron..."
cd electron
pnpm run build
npx electron .

# Cleanup
kill $FLASK_PID 2>/dev/null
echo "Done."