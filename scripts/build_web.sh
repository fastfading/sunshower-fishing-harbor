#!/usr/bin/env bash
# Rebuild the lightweight web scene + Three.js viewer from sunshower_fishing_harbor.blend
# Usage: bash scripts/build_web.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BLENDER_BIN="${BLENDER_BIN:-/Applications/Blender.app/Contents/MacOS/Blender}"
cd "$ROOT"

echo "[1/4] Blender -> simplified / decimated raw GLB"
env -u PYTHONHOME -u PYTHONPATH "$BLENDER_BIN" -b sunshower_fishing_harbor.blend -P scripts/web_export.py > "$ROOT/webtools/export.log" 2>&1
grep -E '^\[WEB\] (export|raw)' "$ROOT/webtools/export.log" || true

echo "[2/4] glTF-Transform: weld + dedup + quantize"
cd "$ROOT/webtools"
if [ ! -d node_modules ]; then npm install --no-audit --no-fund >/dev/null 2>&1; fi
npx gltf-transform optimize "$ROOT/web/_raw_scene.glb" "$ROOT/web/scene.glb" --compress quantize --texture-compress false --palette false --simplify false --join false --flatten true >/dev/null 2>&1
rm -f "$ROOT/web/_raw_scene.glb"

echo "[3/4] Bundle Three.js viewer + embed gzip scene"
node build.mjs
rm -f "$ROOT/web/scene.glb.gz"

echo "[4/4] Done"
ls -lh "$ROOT/web/"
