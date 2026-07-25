#!/usr/bin/env bash
# Build DRZAuthenticator single-file executable with PyInstaller.
# Run from the project root: ./build.sh

set -euo pipefail

echo "=== DRZAuthenticator Build ==="

# Ensure pyinstaller is installed
if ! python3 -c "import PyInstaller" 2>/dev/null; then
    echo "Installing PyInstaller..."
    python3 -m pip install --user pyinstaller 2>/dev/null \
        || python3 -m pip install --user --break-system-packages pyinstaller
fi

# Clean previous builds
rm -rf build/ dist/

echo "Building executable..."
python3 -m PyInstaller drz_authenticator.spec --noconfirm

echo ""
echo "=== Build complete ==="
echo "Output: dist/drz-authenticator"
ls -lh dist/drz-authenticator 2>/dev/null || true
