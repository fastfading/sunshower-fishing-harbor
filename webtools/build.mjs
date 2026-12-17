import { build } from 'esbuild';
import fs from 'node:fs';
import zlib from 'node:zlib';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const webDir = path.resolve(here, '../web');
const srcDir = path.resolve(here, 'src');
fs.mkdirSync(webDir, { recursive: true });

console.log('[web] bundling Three.js viewer…');
await build({
  entryPoints: [path.join(srcDir, 'main.js')],
  bundle: true,
  format: 'iife',
  minify: true,
  target: ['es2020'],
  outfile: path.join(webDir, 'app.js'),
  legalComments: 'none',
  logLevel: 'warning',
});
fs.copyFileSync(path.join(srcDir, 'index.html'), path.join(webDir, 'index.html'));
fs.copyFileSync(path.join(srcDir, 'style.css'), path.join(webDir, 'style.css'));

const glbPath = path.join(webDir, 'scene.glb');
if (fs.existsSync(glbPath)) {
  const glb = fs.readFileSync(glbPath);
  const gz = zlib.gzipSync(glb, { level: 9 });
  const b64 = gz.toString('base64');
  const appBytes = fs.statSync(path.join(webDir, 'app.js')).size;
  const miscBytes = fs.statSync(path.join(webDir, 'index.html')).size + fs.statSync(path.join(webDir, 'style.css')).size;
  const dataSize = ('/* embedded gzip scene.glb (base64) — no WASM needed; works from file:// */\nwindow.__SCENE_GLB_GZIP_B64__="' + b64 + '";\nwindow.__SCENE_WEB_BYTES__=' + (appBytes + miscBytes + b64.length + 150) + ';\n').length;
  fs.writeFileSync(path.join(webDir, 'scene-data.js'), '/* embedded gzip scene.glb (base64) — no WASM needed; works from file:// */\nwindow.__SCENE_GLB_GZIP_B64__="' + b64 + '";\nwindow.__SCENE_WEB_BYTES__=' + (appBytes + miscBytes + dataSize) + ';\n');
  console.log('[web] scene.glb', (glb.length / 1048576).toFixed(2), 'MB -> gzip', (gz.length / 1048576).toFixed(2), 'MB -> scene-data.js', (fs.statSync(path.join(webDir, 'scene-data.js')).size / 1048576).toFixed(2), 'MB');
  console.log('[web] first-load payload ≈', ((appBytes + miscBytes + dataSize) / 1048576).toFixed(2), 'MB');
}
for (const f of ['index.html', 'style.css', 'app.js', 'scene.glb', 'scene-data.js']) {
  const p = path.join(webDir, f);
  if (fs.existsSync(p)) console.log('  ', f.padEnd(15), (fs.statSync(p).size / 1024).toFixed(1), 'KB');
}
