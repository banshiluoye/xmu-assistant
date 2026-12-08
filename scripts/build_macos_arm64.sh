#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

VERSION="$(PYTHONPATH="$ROOT/xmu-rollcall-cli" python3 -c "import xmu_rollcall; print(xmu_rollcall.__version__)")"
ARCH="$(uname -m)"
OUT_DIR="$ROOT/dist/macos-beta"
rm -rf "$OUT_DIR"
mkdir -p "$OUT_DIR"

echo "=== [1/5] Generating macOS .icns icon from assets/xmu-university.png ==="
ICONSET_DIR="$ROOT/build/xmu-assistant.iconset"
rm -rf "$ICONSET_DIR"
mkdir -p "$ICONSET_DIR"
SRC_PNG="$ROOT/assets/xmu-university.png"
for sz in 16 32 128 256 512; do
  sips -z "$sz" "$sz" "$SRC_PNG" --out "$ICONSET_DIR/icon_${sz}x${sz}.png" >/dev/null
  sz2=$((sz * 2))
  sips -z "$sz2" "$sz2" "$SRC_PNG" --out "$ICONSET_DIR/icon_${sz}x${sz}@2x.png" >/dev/null
done
iconutil -c icns "$ICONSET_DIR" -o "$ROOT/assets/xmu-assistant.icns"

echo "=== [2/5] Building XMU-Assistant.app ($VERSION, $ARCH) ==="
python3 -m PyInstaller --noconfirm --clean xmu-assistant.spec
test -d "$ROOT/dist/XMU-Assistant.app"
test -x "$ROOT/dist/XMU-Assistant.app/Contents/MacOS/XMU-Assistant"

echo "=== [3/5] Packaging DMG ==="
DMG_STAGING="$ROOT/build/dmg-staging"
rm -rf "$DMG_STAGING"
mkdir -p "$DMG_STAGING"
cp -R "$ROOT/dist/XMU-Assistant.app" "$DMG_STAGING/"
ln -s /Applications "$DMG_STAGING/Applications"
DMG_NAME="XMU-Assistant-${VERSION}-macOS-${ARCH}-beta.dmg"
hdiutil create \
  -volname "XMU Assistant ${VERSION} Beta" \
  -srcfolder "$DMG_STAGING" \
  -ov \
  -format UDZO \
  "$OUT_DIR/$DMG_NAME"

echo "=== [4/5] Building standalone MCP ($VERSION, $ARCH) ==="
python3 -m PyInstaller --noconfirm --clean scripts/xmu-mcp.spec
MCP_BIN="$ROOT/dist/xmu-study-mcp-${VERSION}"
test -x "$MCP_BIN"

echo "=== [4.5/5] Smoke-testing built MCP binary ==="
"$MCP_BIN" --version
"$MCP_BIN" --print-config all >/dev/null

MCP_STAGE="$ROOT/build/mcp-macos-bundle"
rm -rf "$MCP_STAGE"
mkdir -p "$MCP_STAGE"
cp "$MCP_BIN" "$MCP_STAGE/"
cp "$ROOT/ai-integration/install-mcp.sh" "$MCP_STAGE/"
chmod +x "$MCP_STAGE/install-mcp.sh" "$MCP_STAGE/xmu-study-mcp-${VERSION}"
cp "$ROOT/ai-integration/README.md" "$MCP_STAGE/README.md"
cp "$ROOT/LICENSE" "$MCP_STAGE/LICENSE"
cp -R "$ROOT/ai-integration/skills" "$MCP_STAGE/"

MCP_ZIP="XMU-Study-MCP-${VERSION}-macOS-${ARCH}-beta.zip"
(cd "$MCP_STAGE" && zip -r -q "$OUT_DIR/$MCP_ZIP" .)

echo "=== [5/5] Generating SHA256SUMS ==="
(cd "$OUT_DIR" && shasum -a 256 "$DMG_NAME" "$MCP_ZIP" > "SHA256SUMS-macOS-${ARCH}-beta.txt")
cat "$OUT_DIR/SHA256SUMS-macOS-${ARCH}-beta.txt"
ls -lh "$OUT_DIR"
