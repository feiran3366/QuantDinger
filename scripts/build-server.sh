#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
BACKEND_DIR="$PROJECT_ROOT/backend_api_python"
DIST_DIR="$PROJECT_ROOT/backend_dist"

echo "=== Building axiquant-server (PyInstaller) ==="

# Ensure dist directory exists
mkdir -p "$DIST_DIR"

# Build from backend directory
cd "$BACKEND_DIR"

# Check if .venv exists
if [ ! -d ".venv" ]; then
    echo "ERROR: .venv not found. Run 'uv venv .venv && source .venv/bin/activate && uv pip install -r requirements.txt' first."
    exit 1
fi

# Activate venv and install PyInstaller if not present
source .venv/bin/activate
uv pip install pyinstaller 2>/dev/null || true

# Run PyInstaller
echo "Running PyInstaller..."
pyinstaller axiquant-server.spec --clean --noconfirm

# Check result — onefile mode puts binary in backend_api_python/dist/
if [ -f "$BACKEND_DIR/dist/axiquant-server" ]; then
    echo "SUCCESS: onefile binary built at $BACKEND_DIR/dist/axiquant-server"
    ls -lh "$BACKEND_DIR/dist/axiquant-server"
    # Copy to project-level backend_dist for convenience
    mkdir -p "$DIST_DIR"
    cp "$BACKEND_DIR/dist/axiquant-server" "$DIST_DIR/axiquant-server"
    echo "Copied to $DIST_DIR/axiquant-server"
elif [ -d "$BACKEND_DIR/dist/axiquant-server" ]; then
    # onedir mode puts binary + dependencies in a directory
    echo "SUCCESS: onedir build at $BACKEND_DIR/dist/axiquant-server/"
    ls -lh "$BACKEND_DIR/dist/axiquant-server/"
    mkdir -p "$DIST_DIR"
    cp -r "$BACKEND_DIR/dist/axiquant-server/" "$DIST_DIR/"
    echo "Copied to $DIST_DIR/"
else
    echo "ERROR: Build failed. Check PyInstaller output above."
    exit 1
fi