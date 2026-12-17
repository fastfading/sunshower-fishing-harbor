#!/usr/bin/env bash
# Rebuild the lightweight web scenes + Three.js viewer from sunshower_fishing_harbor.blend
# Produces: web/scene.glb (desktop), web/scene-mobile.glb (phones/low-power),
#           web/scene-data.js (file:// offline fallback), web/scene-meta.js, app.js, index.html, style.css, sw.js
# Usage: bash scripts/build_web.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BLENDER_BIN="${BLENDER_BIN:-/Applications/Blender.app/Contents/MacOS/Blender}"
cd "$ROOT"

if [ ! -d "$ROOT/webtools/node_modules" ]; then
  (cd "$ROOT/webtools" && npm install --no-audit --no-fund >/dev/null 2>&1)
fi

echo "[1/5] Blender -> desktop raw GLB + quantize"
env -u PYTHONHOME -u PYTHONPATH "$BLENDER_BIN" -b sunshower_fishing_harbor.blend -P scripts/web_export.py > "$ROOT/webtools/export.log" 2>&1
grep -E '^\[WEB\] (variant|export|raw)' "$ROOT/webtools/export.log" || true
cd "$ROOT/webtools"
npx gltf-transform optimize "$ROOT/web/_raw_scene.glb" "$ROOT/web/scene.glb" --compress quantize --texture-compress false --palette false --simplify false --join false --flatten true >/dev/null 2>&1
rm -f "$ROOT/web/_raw_scene.glb"

echo "[2/5] Blender -> mobile raw GLB + quantize"
cd "$ROOT"
SH_WEB_VARIANT=mobile env -u PYTHONHOME -u PYTHONPATH "$BLENDER_BIN" -b sunshower_fishing_harbor.blend -P scripts/web_export.py > "$ROOT/webtools/export_mobile.log" 2>&1
grep -E '^\[WEB\] (variant|export|raw)' "$ROOT/webtools/export_mobile.log" || true
cd "$ROOT/webtools"
npx gltf-transform optimize "$ROOT/web/_raw_mobile.glb" "$ROOT/web/scene-mobile.glb" --compress quantize --texture-compress false --palette false --simplify false --join false --flatten true >/dev/null 2>&1
rm -f "$ROOT/web/_raw_mobile.glb"

echo "[3/5] Bundle Three.js viewer + gzip metadata"
node build.mjs
rm -f "$ROOT/web/scene.glb.gz"

echo "[4/5] Done — web/"
ls -lh "$ROOT/web/"
