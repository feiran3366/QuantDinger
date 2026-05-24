#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
ELECTRON_DIR="$PROJECT_ROOT/electron"
BACKEND_DIST="$PROJECT_ROOT/backend_dist"

echo "=== Building Axi Quant Electron App ==="

# Step 1: Ensure Flask binary exists
if [ ! -f "$BACKEND_DIST/axiquant-server" ]; then
    echo "Flask binary not found at $BACKEND_DIST/axiquant-server"
    echo "Attempting to build it..."
    if [ -f "$SCRIPT_DIR/build-server.sh" ]; then
        "$SCRIPT_DIR/build-server.sh"
    else
        echo "ERROR: build-server.sh not found. Cannot build Flask binary."
        echo "Please run scripts/build-server.sh manually first."
        exit 1
    fi
fi

# Verify Flask binary
if [ ! -f "$BACKEND_DIST/axiquant-server" ]; then
    echo "ERROR: Flask binary still not found after build attempt."
    exit 1
fi

echo "Flask binary found:"
ls -lh "$BACKEND_DIST/axiquant-server"

# Step 2: Generate macOS icon (.icns) from icon.png if missing
ICNS_PATH="$ELECTRON_DIR/resources/icon.icns"
PNG_PATH="$ELECTRON_DIR/resources/icon.png"
if [ ! -f "$ICNS_PATH" ] && [ -f "$PNG_PATH" ]; then
    echo "Generating icon.icns from icon.png..."
    # Create iconset directory with required sizes
    ICONSET_DIR="$ELECTRON_DIR/resources/icon.iconset"
    mkdir -p "$ICONSET_DIR"

    # macOS requires specific icon sizes in the iconset
    sips -z 16 16     "$PNG_PATH" --out "$ICONSET_DIR/icon_16x16.png"        2>/dev/null || true
    sips -z 32 32     "$PNG_PATH" --out "$ICONSET_DIR/icon_16x16@2x.png"     2>/dev/null || true
    sips -z 32 32     "$PNG_PATH" --out "$ICONSET_DIR/icon_32x32.png"        2>/dev/null || true
    sips -z 64 64     "$PNG_PATH" --out "$ICONSET_DIR/icon_32x32@2x.png"     2>/dev/null || true
    sips -z 128 128   "$PNG_PATH" --out "$ICONSET_DIR/icon_128x128.png"      2>/dev/null || true
    sips -z 256 256   "$PNG_PATH" --out "$ICONSET_DIR/icon_128x128@2x.png"   2>/dev/null || true
    sips -z 256 256   "$PNG_PATH" --out "$ICONSET_DIR/icon_256x256.png"      2>/dev/null || true
    sips -z 512 512   "$PNG_PATH" --out "$ICONSET_DIR/icon_256x256@2x.png"   2>/dev/null || true
    sips -z 512 512   "$PNG_PATH" --out "$ICONSET_DIR/icon_512x512.png"      2>/dev/null || true
    # 512x512@2x needs 1024 source — skip if source is only 256
    if command -v iconutil &>/dev/null; then
        iconutil -c icns "$ICONSET_DIR" -o "$ICNS_PATH"
        echo "Generated $ICNS_PATH"
    else
        echo "WARNING: iconutil not available. electron-builder will use fallback icon."
    fi
    rm -rf "$ICONSET_DIR"
fi

# Step 3: Install Electron dependencies
cd "$ELECTRON_DIR"
echo "Installing Electron dependencies..."
pnpm install

# Step 4: Build TypeScript
echo "Building Electron TypeScript..."
pnpm run build

# Step 5: Build Electron app (macOS DMG, unsigned)
echo "Running electron-builder for macOS (unsigned)..."
# Disable code signing discovery for unsigned builds
# Set ELECTRON_CACHE to reuse cached Electron binary (avoids GitHub download timeout)
export ELECTRON_CACHE="${ELECTRON_CACHE:-$HOME/Library/Caches/electron-builder/electron}"
CSC_IDENTITY_AUTO_DISCOVERY=false pnpm run dist:mac

echo "=== Build complete ==="

# Report output
if ls "$ELECTRON_DIR/dist/"*.dmg 1>/dev/null 2>&1; then
    echo "DMG produced:"
    ls -lh "$ELECTRON_DIR/dist/"*.dmg
elif [ -d "$ELECTRON_DIR/dist/mac-arm64" ]; then
    echo "mac-arm64 directory produced:"
    ls -lh "$ELECTRON_DIR/dist/mac-arm64/"
elif [ -d "$ELECTRON_DIR/dist/mac" ]; then
    echo "mac directory produced:"
    ls -lh "$ELECTRON_DIR/dist/mac/"
else
    echo "No DMG or app bundle found. Check $ELECTRON_DIR/dist/ for output."
    ls -lh "$ELECTRON_DIR/dist/" 2>/dev/null || true
fi