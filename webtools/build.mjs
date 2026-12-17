import { build } from 'esbuild';
import fs from 'node:fs';
import zlib from 'node:zlib';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const webDir = path.resolve(here, '../web');
const srcDir = path.resolve(here, 'src');
fs.mkdirSync(webDir, { recursive: true });

const gz = (buf) => zlib.gzipSync(buf, { level: 9 });
const mb = (n) => (n / 1048576).toFixed(2) + ' MB';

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
for (const f of ['index.html', 'style.css', 'sw.js']) {
  fs.copyFileSync(path.join(srcDir, f), path.join(webDir, f));
}

const appPath = path.join(webDir, 'app.js');
const htmlPath = path.join(webDir, 'index.html');
const cssPath = path.join(webDir, 'style.css');
const appBytes = fs.statSync(appPath).size;
const miscBytes = fs.statSync(htmlPath).size + fs.statSync(cssPath).size;
const appGzip = gz(fs.readFileSync(appPath)).length;
const miscGzip = gz(fs.readFileSync(htmlPath)).length + gz(fs.readFileSync(cssPath)).length + 300;

const glbPath = path.join(webDir, 'scene.glb');
const mobPath = path.join(webDir, 'scene-mobile.glb');
let desktop = null, mobile = null;
let dataSize = 0;

if (fs.existsSync(glbPath)) {
  const glb = fs.readFileSync(glbPath);
  const g = gz(glb);
  desktop = { raw: glb.length, gzip: g.length };
  // embedded base64 bundle is only used for file:// double-click (offline) mode
  const b64 = g.toString('base64');
  const head = '/* embedded gzip scene.glb (base64) — offline/file:// fallback only; no WASM needed */\nwindow.__SCENE_GLB_GZIP_B64__="';
  dataSize = Buffer.byteLength(head + b64 + '";\nwindow.__SCENE_WEB_BYTES__=' + (appBytes + miscBytes + b64.length + 160) + ';\n');
  fs.writeFileSync(path.join(webDir, 'scene-data.js'), head + b64 + '";\nwindow.__SCENE_WEB_BYTES__=' + (appBytes + miscBytes + dataSize) + ';\n');
  console.log('[web] desktop scene.glb', mb(desktop.raw), '-> gzip', mb(desktop.gzip), '-> scene-data.js (file:// fallback)', mb(dataSize));
}
if (fs.existsSync(mobPath)) {
  const m = fs.readFileSync(mobPath);
  const mg = gz(m);
  mobile = { raw: m.length, gzip: mg.length };
  console.log('[web] mobile  scene-mobile.glb', mb(mobile.raw), '-> gzip', mb(mobile.gzip));
}

const meta = {
  desktop: desktop,
  mobile: mobile,
  appGzip: appGzip,
  miscGzip: miscGzip,
  webBytesEmbedded: appBytes + miscBytes + dataSize,
};
fs.writeFileSync(path.join(webDir, 'scene-meta.js'), 'window.__SCENE_META__=' + JSON.stringify(meta) + ';\n');
const metaGzip = gz(fs.readFileSync(path.join(webDir, 'scene-meta.js'))).length;

if (desktop) console.log('[web] first-load over HTTP (gzip, GitHub Pages) — desktop ≈', mb(desktop.gzip + appGzip + miscGzip + metaGzip), '| mobile ≈', mobile ? mb(mobile.gzip + appGzip + miscGzip + metaGzip) : 'n/a');
if (desktop) console.log('[web] first-load file:// embedded ≈', mb(appBytes + miscBytes + dataSize));

for (const f of ['index.html', 'style.css', 'scene-meta.js', 'app.js', 'sw.js', 'scene.glb', 'scene-mobile.glb', 'scene-data.js']) {
  const p = path.join(webDir, f);
  if (fs.existsSync(p)) console.log('  ', f.padEnd(18), (fs.statSync(p).size / 1024).toFixed(1), 'KB');
}
