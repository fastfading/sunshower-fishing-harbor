import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

/* ------------------------------------------------------------------ *
 *  Sunshower Fishing Harbor — web viewer (Three.js r187)
 *  Blender (x, y, z) -> glTF / Three.js (x, z, -y)
 * ------------------------------------------------------------------ */
const B = (x, y, z) => new THREE.Vector3(x, z, -y);
const $ = (s) => document.querySelector(s);
const rand = (a, b) => a + Math.random() * (b - a);
const clamp = THREE.MathUtils.clamp;
const DEG = Math.PI / 180;

// ---- quality / delivery mode (mobile auto-detection, override with ?quality=low|high) ----
const QUERY = new URLSearchParams(location.search);
const QUALITY_Q = QUERY.get('quality');
const IS_FILE = location.protocol === 'file:';
const EMBED_Q = QUERY.get('offline') === '1' || QUERY.get('src') === 'embedded';
const COARSE_POINTER = window.matchMedia('(pointer: coarse)').matches;
const IS_MOBILE_UA = window.matchMedia('(max-width: 820px)').matches || /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent || '') || (COARSE_POINTER && Math.min(screen.width, screen.height) <= 1080);
const LOW_END_DEVICE = (navigator.deviceMemory && navigator.deviceMemory <= 4) || (navigator.connection && (navigator.connection.saveData || /(^|-)2g$/.test(navigator.connection.effectiveType || '')));
const LOW_POWER = QUALITY_Q === 'low' ? true : (QUALITY_Q === 'high' ? false : (IS_MOBILE_UA || !!LOW_END_DEVICE));
const SCENE_SRC = (IS_FILE || EMBED_Q)
  ? { type: 'embedded', low: false, url: null }
  : { type: 'fetch', low: LOW_POWER, url: LOW_POWER ? 'scene-mobile.glb' : 'scene.glb' };
try { if (LOW_POWER) document.documentElement.classList.add('low-power'); } catch (e) { /* ignore */ }

// direction TOWARD the sun (Blender SUN_DIR (0.36,-0.84,0.40) mapped to Three)
const SUN_DIR = new THREE.Vector3(0.36, 0.40, 0.84).normalize();

const PRESETS = {
  hero:       { label: '全景', pos: B(24.0, -75.0, 16.0), target: B(-9.0, 3.0, 9.6),   lens: 24.0 },
  market:     { label: '鱼市', pos: B(6.2, -7.8, 5.0),    target: B(-11.2, 5.8, 4.35), lens: 29.0 },
  pier:       { label: '栈桥', pos: B(-1.0, -16.6, 3.25), target: B(3.4, 6.5, 5.6),   lens: 25.0 },
  lighthouse: { label: '灯塔', pos: B(-13.5, 2.2, 4.35),  target: B(-37.4, -34.5, 9.4), lens: 31.0 },
  boats:      { label: '渔船', pos: B(24.6, -28.2, 3.25), target: B(9.2, -11.8, 3.25), lens: 34.0 },
  overview:   { label: '俯瞰', pos: B(38.0, -72.0, 46.0), target: B(-8.0, 4.0, 17.0), lens: 26.0 },
};
const PRESET_KEYS = ['hero', 'market', 'pier', 'lighthouse', 'boats', 'overview'];

const state = { preset: 'hero', rotate: false, rain: true, rainbow: true, bloom: !LOW_POWER, ready: false };
let renderer, scene, camera, controls, composer, renderPass, bloomPass, outputPass;
let currentLens = PRESETS.hero.lens;
let dpr = 1, maxDpr = 1.5;
let tween = null;
let modelRoot = null;
let skyMesh, skyMat, waterMat, rainbowMesh, sunLight;
let rainSystem = null, rippleSystem = null;
let fpsValue = 0, fpsAcc = 0, fpsFrames = 0, slowSamples = 0, readyTime = 0;
const stats = { triangles: 0, meshes: 0, materials: 0, bytes: 0 };
const rawMaterials = new Map();
const bobbers = [], flyers = [];
const clock = { last: 0, elapsed: 0 };

/* ---------------------------- loader UI ---------------------------- */
function setLoader(pct, text) {
  const bar = $('#loader-bar'), p = $('#loader-pct'), t = $('#loader-text');
  if (bar) bar.style.width = pct + '%';
  if (p) p.textContent = Math.round(pct) + '%';
  if (t && text) t.textContent = text;
}
function hideLoader() {
  const l = $('#loader'); if (l) l.classList.add('hidden');
  setTimeout(() => { if (l) l.style.display = 'none'; }, 950);
}
function fail(msg) {
  const e = $('#error'); const m = $('#error-msg');
  if (m) m.textContent = msg;
  if (e) e.classList.remove('hidden');
  const l = $('#loader'); if (l) l.classList.add('hidden');
  console.error('[viewer]', msg);
}

/* ---------------------------- renderer ----------------------------- */
function initRenderer() {
  const canvas = $('#scene');
  const mobile = window.matchMedia('(max-width: 820px)').matches;
  // low-power mode (phones / tablets / ?quality=low): native AA canvas, no HDR composer, 1× DPR
  maxDpr = LOW_POWER ? Math.min(window.devicePixelRatio || 1, 1.0) : Math.min(window.devicePixelRatio || 1, mobile ? 1.25 : 1.5);
  dpr = maxDpr;
  renderer = new THREE.WebGLRenderer({ canvas, antialias: LOW_POWER, alpha: false, stencil: false, powerPreference: 'high-performance' });
  renderer.setPixelRatio(dpr);
  renderer.setSize(window.innerWidth, window.innerHeight, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.02;
  renderer.setClearColor(0x9fc6e8, 1);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = LOW_POWER ? THREE.PCFShadowMap : THREE.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate = false;   // static daytime shadows: rendered once for speed

  scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0xb9d1e2, 0.0021);

  camera = new THREE.PerspectiveCamera(38, window.innerWidth / window.innerHeight, 0.1, 1000);
  camera.position.copy(PRESETS.hero.pos);

  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.07;
  controls.rotateSpeed = 0.55;
  controls.zoomSpeed = 0.85;
  controls.panSpeed = 0.8;
  controls.screenSpacePanning = false;
  controls.minDistance = 2.0;
  controls.maxDistance = 180;
  controls.minPolarAngle = 0.06;
  controls.maxPolarAngle = Math.PI * 0.497;
  controls.autoRotateSpeed = 0.42;
  controls.target.copy(PRESETS.hero.target);
  controls.update();

  canvas.addEventListener('pointerdown', () => { if (tween) cancelTween(); }, { capture: true });
  canvas.addEventListener('wheel', () => { if (tween) cancelTween(); }, { capture: true, passive: true });
}

function initPost() {
  const w = window.innerWidth, h = window.innerHeight;
  const rt = new THREE.WebGLRenderTarget(Math.floor(w * dpr), Math.floor(h * dpr), { type: THREE.HalfFloatType, samples: 4 });
  rt.texture.name = 'EffectComposer.rt1';
  composer = new EffectComposer(renderer, rt);
  composer._width = w; composer._height = h;
  composer.setPixelRatio(dpr);
  renderPass = new RenderPass(scene, camera);
  bloomPass = new UnrealBloomPass(new THREE.Vector2(w, h), 0.24, 0.55, 0.92);
  outputPass = new OutputPass();
  composer.addPass(renderPass);
  composer.addPass(bloomPass);
  composer.addPass(outputPass);
  composer.setSize(w, h);
}

function applyLens(lens = currentLens) {
  currentLens = lens;
  const hf = 2 * Math.atan(18 / lens);
  const vf = 2 * Math.atan(Math.tan(hf / 2) / camera.aspect);
  camera.fov = THREE.MathUtils.radToDeg(vf);
  camera.updateProjectionMatrix();
}

function onResize() {
  const w = window.innerWidth, h = window.innerHeight;
  renderer.setPixelRatio(dpr);
  renderer.setSize(w, h, false);
  if (composer) { composer.setPixelRatio(dpr); composer.setSize(w, h); }
  if (camera) { camera.aspect = w / h; applyLens(currentLens); }
}

/* --------------------- shared sky GLSL (dome + water) --------------- */
const SKY_COMMON_GLSL = `
float hash13(vec3 p3){ p3 = fract(p3 * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
float vnoise(vec3 x){
  vec3 i = floor(x); vec3 f = fract(x); f = f * f * (3.0 - 2.0 * f);
  float n000 = hash13(i);
  float n100 = hash13(i + vec3(1.0, 0.0, 0.0));
  float n010 = hash13(i + vec3(0.0, 1.0, 0.0));
  float n110 = hash13(i + vec3(1.0, 1.0, 0.0));
  float n001 = hash13(i + vec3(0.0, 0.0, 1.0));
  float n101 = hash13(i + vec3(1.0, 0.0, 1.0));
  float n011 = hash13(i + vec3(0.0, 1.0, 1.0));
  float n111 = hash13(i + vec3(1.0, 1.0, 1.0));
  return mix(mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y), mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y), f.z);
}
float fbm3(vec3 p){
  float a = 0.52; float s = 0.0;
  for (int i = 0; i < 5; i++) { s += a * vnoise(p); p = p * 2.04 + vec3(1.7, 9.2, 3.1); a *= 0.5; }
  return s;
}
vec3 toLin(vec3 c){ return pow(c, vec3(2.2)); }
float stormFactor(vec3 d){ return smoothstep(0.0, 0.50, (-d.z) + 0.20 * d.x + 0.18); }
vec4 cloudInfo(vec3 d, float t){
  vec3 p = vec3((d.x + 1.3) * 3.4, (-d.z + 0.5) * 3.4, (d.y * 1.45 + 0.2) * 3.4);
  p += vec3(0.004 * t, 0.0015 * t, 0.0);
  vec3 w = vec3(vnoise(p * 0.55 + 3.1), vnoise(p * 0.55 + 7.7), vnoise(p * 0.55 + 11.3)) - 0.5;
  p += 0.30 * w;
  float n1 = fbm3(p);
  float n2 = fbm3(p * 0.62 + vec3(4.1, 1.7, 9.3));
  float m1 = smoothstep(0.435, 0.595, n1);
  float m2 = smoothstep(0.385, 0.635, n2);
  float mask = mix(m1, max(m1, m2), 0.55);
  return vec4(clamp(mask, 0.0, 1.0), n1, n2, m1);
}
vec3 skyColor(vec3 d, float t, out float cloudOut){
  float el = d.y;
  vec3 cHor = toLin(vec3(1.0, 0.86, 0.70));
  vec3 cLite = toLin(vec3(0.62, 0.81, 0.96));
  vec3 cMid = toLin(vec3(0.25, 0.56, 0.92));
  vec3 cZen = toLin(vec3(0.06, 0.23, 0.62));
  vec3 sky = mix(cHor, cLite, smoothstep(0.0, 0.09, el));
  sky = mix(sky, cMid, smoothstep(0.08, 0.28, el));
  sky = mix(sky, cZen, smoothstep(0.28, 0.88, el));
  vec3 below = mix(toLin(vec3(0.74, 0.82, 0.88)), cHor, smoothstep(-0.32, -0.01, el));
  sky = mix(below, sky, smoothstep(-0.03, 0.02, el));
  vec4 ci = cloudInfo(d, t);
  float hfade = smoothstep(0.018, 0.085, el);
  float cloudAmt = clamp(ci.x * hfade * 0.95, 0.0, 1.0);
  float storm = stormFactor(d);
  vec3 sunlit = toLin(vec3(1.0, 0.86, 0.70));
  vec3 stormC = toLin(vec3(0.16, 0.21, 0.34));
  vec3 cc = mix(sunlit, stormC, storm);
  float shade = mix(0.42, 1.28, smoothstep(0.45, 0.72, ci.y));
  cc *= shade;
  vec3 col = mix(sky, cc, cloudAmt);
  float wg = clamp(-0.85 * d.x + 0.30, 0.0, 1.0) * (1.0 - smoothstep(0.0, 0.22, el)) * 0.30;
  col = mix(col, toLin(vec3(1.0, 0.82, 0.64)), wg);
  // warm sun glow on the southern horizon (visible when orbiting around)
  vec3 sd = normalize(vec3(0.36, 0.40, 0.84));
  float sdot = max(dot(d, sd), 0.0);
  vec3 sunGlow = vec3(1.0, 0.60, 0.28) * (pow(sdot, 8.0) * 0.26 + pow(sdot, 48.0) * 0.65 + pow(sdot, 900.0) * 5.5);
  col += sunGlow * (1.0 - 0.35 * cloudAmt);
  cloudOut = cloudAmt;
  return col;
}
`;

function initSky() {
  skyMat = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, depthTest: false, fog: false,
    uniforms: { uTime: { value: 0 } },
    vertexShader: `
      varying vec3 vDir;
      void main(){ vDir = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }
    `,
    fragmentShader: `
      uniform float uTime;
      varying vec3 vDir;
      ${SKY_COMMON_GLSL}
      void main(){
        vec3 d = normalize(vDir);
        float cl;
        vec3 col = skyColor(d, uTime, cl);
        gl_FragColor = vec4(col, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }
    `,
  });
  skyMesh = new THREE.Mesh(new THREE.SphereGeometry(480, 48, 32), skyMat);
  skyMesh.frustumCulled = false;
  skyMesh.renderOrder = -100;
  scene.add(skyMesh);
}

/* ------------------------- environment / lights -------------------- */
function envSkyColorJS(d) {
  const s2l = (c) => Math.pow(c, 2.2);
  const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  const mix3 = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
  const cHor = [1.0, 0.86, 0.70].map(s2l), cL = [0.62, 0.81, 0.96].map(s2l), cM = [0.25, 0.56, 0.92].map(s2l), cZ = [0.06, 0.23, 0.62].map(s2l);
  const el = d.y;
  let col = mix3(cHor, cL, smooth(0.0, 0.09, el));
  col = mix3(col, cM, smooth(0.08, 0.28, el));
  col = mix3(col, cZ, smooth(0.28, 0.88, el));
  const storm = smooth(0.0, 0.5, (-d.z) + 0.20 * d.x + 0.18);
  const dark = [0.11, 0.15, 0.26].map(s2l);
  col = mix3(col, dark, clamp(storm * 0.72, 0, 0.78));
  const wg = clamp(-0.85 * d.x + 0.30, 0, 1) * (1 - smooth(0, 0.22, el)) * 0.45;
  col = mix3(col, [1.0, 0.80, 0.60].map(s2l), wg);
  return col;
}

function buildDayEnvironment(renderer) {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const es = new THREE.Scene();
  const geo = new THREE.SphereGeometry(40, 32, 20);
  const pos = geo.attributes.position; const colors = new Float32Array(pos.count * 3);
  const dir = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    dir.fromBufferAttribute(pos, i).normalize();
    const c = envSkyColorJS(dir);
    if (dir.y < 0) { const t = clamp(-dir.y * 2.0, 0, 1); c[0] *= (1 - 0.45 * t); c[1] *= (1 - 0.42 * t); c[2] *= (1 - 0.38 * t); }
    colors[i * 3] = c[0]; colors[i * 3 + 1] = c[1]; colors[i * 3 + 2] = c[2];
  }
  geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  es.add(new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide })));
  const sun = new THREE.Mesh(new THREE.SphereGeometry(2.2, 16, 12), new THREE.MeshBasicMaterial({ color: new THREE.Color(1.0, 0.70, 0.38).multiplyScalar(10) }));
  sun.position.copy(SUN_DIR).multiplyScalar(34); es.add(sun);
  const panel = (hex, mult, w, h, p, look) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(hex).multiplyScalar(mult), side: THREE.DoubleSide }));
    m.position.copy(p); m.lookAt(look); es.add(m);
  };
  const O = new THREE.Vector3(0, 2, 0);
  panel(0xffc98a, 2.0, 30, 9, new THREE.Vector3(6, 8, 30), O);
  panel(0xffe2b8, 1.4, 20, 5, new THREE.Vector3(-12, 5, 26), O);
  panel(0x9cc4ff, 1.15, 34, 34, new THREE.Vector3(0, 32, 0), O);
  panel(0x24365a, 1.0, 28, 14, new THREE.Vector3(-4, 18, -30), O);
  panel(0xd9efff, 1.4, 26, 8, new THREE.Vector3(-30, 12, 8), O);
  const tex = pmrem.fromScene(es, 0.04).texture;
  pmrem.dispose();
  es.traverse((o) => { if (o.isMesh) { o.geometry.dispose(); o.material.dispose(); } });
  return tex;
}

function setupLighting() {
  scene.environment = buildDayEnvironment(renderer);
  scene.environmentIntensity = 0.85;
  scene.add(new THREE.HemisphereLight(0xa9c9ff, 0x6b6450, 0.95));
  sunLight = new THREE.DirectionalLight(0xffc07a, 3.25);
  const center = B(0, 2, -2);
  sunLight.position.copy(center).addScaledVector(SUN_DIR, 90);
  sunLight.target.position.copy(center);
  sunLight.castShadow = true;
  const shadowSize = LOW_POWER ? 1024 : 2048;
  sunLight.shadow.mapSize.set(shadowSize, shadowSize);
  const sc = sunLight.shadow.camera;
  sc.left = -82; sc.right = 82; sc.top = 76; sc.bottom = -76; sc.near = 10; sc.far = 210;
  sunLight.shadow.bias = -0.0004; sunLight.shadow.normalBias = LOW_POWER ? 0.075 : 0.055; sunLight.shadow.radius = 2.0;
  scene.add(sunLight.target); scene.add(sunLight);
  const fill = new THREE.DirectionalLight(0x86b4ff, 0.5);
  fill.position.copy(B(-42, 30, -6)); fill.target.position.copy(B(-4, 2, 2));
  scene.add(fill.target); scene.add(fill);
  const pt = (pos, color, intensity, dist, decay = 2) => {
    const l = new THREE.PointLight(color, intensity, dist, decay); l.position.copy(pos); scene.add(l); return l;
  };
  // gentle warm accents (market hall, harbor office lantern, lighthouse lantern) — skipped on low-power devices
  if (!LOW_POWER) {
    pt(B(-21.5, 5.6, 5.1), 0xffb168, 38, 9.5);
    pt(B(-14.4, 5.6, 5.1), 0xffb168, 42, 9.5);
    pt(B(-6.8, 5.6, 5.1), 0xffb168, 36, 9.5);
    pt(B(32.4, 4.9, -5.0), 0xffc078, 20, 7.0);
    pt(B(-37.4, -36.4, 17.4), 0xffd69a, 70, 16);
  }
}

/* --------------------------- material tuning ----------------------- */
function tuneMaterials(root) {
  root.traverse((o) => {
    if (!o.isMesh) return;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    for (const m of mats) {
      if (!m || rawMaterials.has(m)) continue;
      rawMaterials.set(m, { name: m.name });
      if (!m.isMeshStandardMaterial) continue;
      const n = (m.name || '').replace(/^WEB_/, '');
      m.envMapIntensity = 0.7;
      if (/SeaWater/.test(n)) {
        m.color.setRGB(0.006, 0.035, 0.045); m.roughness = 0.08; m.metalness = 0.05; m.envMapIntensity = 1.3;
      } else if (/QuayStone/.test(n)) {
        m.color.setRGB(0.185, 0.150, 0.108); m.roughness = 0.36; m.metalness = 0.06; m.envMapIntensity = 0.85;
      } else if (/QuayWall/.test(n)) {
        m.roughness = 0.62; m.metalness = 0.0; m.envMapIntensity = 0.4;
      } else if (/Puddle/.test(n)) {
        m.color.setRGB(0.035, 0.058, 0.074); m.roughness = 0.035; m.metalness = 0.55; m.envMapIntensity = 1.45;
      } else if (/TerrainGrass/.test(n)) {
        m.color.setRGB(0.074, 0.132, 0.030); m.roughness = 0.92; m.envMapIntensity = 0.26;
      } else if (/FarRidge/.test(n)) {
        m.color.setRGB(0.026, 0.062, 0.052); m.roughness = 1.0; m.envMapIntensity = 0.06;
      } else if (/Rock/.test(n)) {
        m.color.multiplyScalar(0.92); m.roughness = 0.84; m.metalness = 0.0; m.envMapIntensity = 0.26;
      } else if (/WoodPier|WoodLight|WoodCream|BoatDeck/.test(n)) {
        m.roughness = 0.46; m.envMapIntensity = 0.5;
      } else if (/WoodDockDark|WoodTeal|WoodRed|WoodBlue|BarrelWood/.test(n)) {
        m.roughness = 0.5; m.envMapIntensity = 0.45;
      } else if (/Roof/.test(n)) {
        m.roughness = 0.55; m.envMapIntensity = 0.45;
      } else if (/Hull/.test(n)) {
        m.roughness = 0.32; m.envMapIntensity = 0.9;
      } else if (/WindowGlass|WindowSky|BoatWindow/.test(n)) {
        m.roughness = 0.08; m.metalness = 0.5; m.envMapIntensity = 1.25;
      } else if (/WindowWarm|WindowRose/.test(n)) {
        m.emissiveIntensity = 0.72; m.roughness = 0.4;
      } else if (/LighthouseLamp/.test(n)) {
        m.emissiveIntensity = 2.6;
      } else if (/BulbWarm/.test(n)) {
        m.emissiveIntensity = 2.2;
      } else if (/LampGlass/.test(n)) {
        m.emissiveIntensity = 0.85;
      } else if (/LanternRed/.test(n)) {
        m.emissiveIntensity = 1.0;
      } else if (/Steel|Iron|Brass|Gold|Copper/.test(n)) {
        m.envMapIntensity = 0.95;
      } else if (/Leaf|Flower/.test(n)) {
        m.roughness = 0.72; m.envMapIntensity = 0.35;
      } else if (/House|Trim|Cabin|Shutter|Door|Sign|Awning|Stone|Tower|Spire|Clock/.test(n)) {
        m.envMapIntensity = 0.5;
      }
      if (/GlassClear|Glass$|UmbrellaClear/.test(n)) {
        m.transparent = true; m.depthWrite = false; m.roughness = 0.06; m.metalness = 0.0; m.envMapIntensity = 1.35;
        m.opacity = /UmbrellaClear/.test(n) ? 0.42 : 0.14;
        m.side = THREE.DoubleSide; m.needsUpdate = true;
      }
      if (/Umbrella/.test(n) && !/UmbrellaClear/.test(n)) {
        m.side = THREE.DoubleSide; m.roughness = 0.52; m.envMapIntensity = 0.5;
      }
      if (/IceBed/.test(n)) { m.transparent = true; m.opacity = 0.90; m.roughness = 0.22; m.envMapIntensity = 1.0; m.depthWrite = false; }
      if (/IceChunk/.test(n)) { m.transparent = true; m.opacity = 0.70; m.roughness = 0.15; m.envMapIntensity = 1.1; m.depthWrite = false; }
      if (/SeaFoamSoft/.test(n)) { m.transparent = true; m.opacity = 0.45; m.depthWrite = false; m.roughness = 0.7; }
      // clamp any unexpected very strong emissives so ACES/bloom stay tasteful in daylight
      if (m.emissive && (m.emissive.r + m.emissive.g + m.emissive.b) > 0.02 && m.emissiveIntensity > 3.0) m.emissiveIntensity = 3.0;
      m.needsUpdate = true;
    }
  });
}

/* ------------------------------ ocean ------------------------------ */
function setupOcean(seaMesh) {
  waterMat = new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    uniforms: {
      uTime: { value: 0 },
      uSunDir: { value: SUN_DIR.clone() },
      uFogColor: { value: scene.fog.color.clone() },
      uFogDensity: { value: scene.fog.density * 1.15 },
    },
    vertexShader: `
      varying vec3 vWorld;
      void main(){
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorld = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform float uTime; uniform vec3 uSunDir; uniform vec3 uFogColor; uniform float uFogDensity;
      varying vec3 vWorld;
      ${SKY_COMMON_GLSL}
      float fbmLow(vec3 p){
        float a = 0.55; float s = 0.0;
        for (int i = 0; i < 3; i++) { s += a * vnoise(p); p = p * 2.07 + vec3(1.3, 7.1, 4.2); a *= 0.5; }
        return s;
      }
      vec3 skyReflect(vec3 d, float mott){
        float el = max(d.y, 0.0);
        vec3 hor = toLin(vec3(0.48, 0.70, 0.84));
        vec3 mid = toLin(vec3(0.22, 0.50, 0.86));
        vec3 zen = toLin(vec3(0.07, 0.25, 0.62));
        vec3 c = mix(hor, mid, smoothstep(0.02, 0.26, el));
        c = mix(c, zen, smoothstep(0.24, 0.85, el));
        float storm = smoothstep(0.0, 0.5, (-d.z) + 0.2 * d.x + 0.18);
        vec3 cl = mix(toLin(vec3(0.86, 0.82, 0.78)), toLin(vec3(0.17, 0.23, 0.35)), storm);
        c = mix(c, cl, 0.18 + 0.48 * storm);
        c *= mix(0.88, 1.05, mott);
        float sd = max(dot(d, uSunDir), 0.0);
        c += vec3(1.0, 0.66, 0.36) * (pow(sd, 6.0) * 0.22 + pow(sd, 48.0) * 0.9);
        return c * 0.94;
      }
      void main(){
        vec2 p = vWorld.xz;
        float t = uTime;
        vec2 d1 = normalize(vec2(1.0, 0.35));
        vec2 d2 = normalize(vec2(-0.4, 1.0));
        vec2 d3 = normalize(vec2(0.8, -0.6));
        vec2 d4 = normalize(vec2(0.25, 0.9));
        vec2 d5 = normalize(vec2(-0.8, -0.3));
        vec2 g = vec2(0.0);
        g += d1 * cos(dot(p, d1) * 0.16 + t * 0.85) * 0.16 * 0.55;
        g += d2 * cos(dot(p, d2) * 0.27 + t * 1.10) * 0.27 * 0.38;
        g += d3 * cos(dot(p, d3) * 0.48 + t * 1.55) * 0.48 * 0.24;
        g += d4 * cos(dot(p, d4) * 0.85 + t * 2.10) * 0.85 * 0.12;
        g += d5 * cos(dot(p, d5) * 1.45 + t * 2.80) * 1.45 * 0.06;
        vec2 q = p * 0.55 + vec2(t * 0.22, t * 0.16);
        float nC = vnoise(vec3(q, t * 0.25));
        float nX = vnoise(vec3(q + vec2(0.35, 0.0), t * 0.25));
        float nZ = vnoise(vec3(q + vec2(0.0, 0.35), t * 0.25));
        g += vec2(nX - nC, nZ - nC) * 0.42;
        vec3 N = normalize(vec3(-g.x * 0.17, 1.0, -g.y * 0.17));
        vec3 V = normalize(cameraPosition - vWorld);
        float fres = pow(1.0 - clamp(dot(N, V), 0.0, 1.0), 4.0);
        fres = mix(0.045, 0.94, fres);
        vec3 R = reflect(-V, N); R.y = max(R.y, 0.03); R = normalize(R);
        vec3 refl = skyReflect(R, nC);
        vec3 deep = toLin(vec3(0.030, 0.185, 0.225));
        vec3 shallow = toLin(vec3(0.060, 0.36, 0.37));
        float basin = (1.0 - smoothstep(4.0, 52.0, vWorld.z)) * (1.0 - smoothstep(34.0, 52.0, abs(vWorld.x)));
        float bodyMix = clamp(0.22 + 0.48 * basin + 0.20 * (nC - 0.5), 0.0, 1.0);
        vec3 body = mix(deep, shallow, bodyMix);
        vec3 col = mix(body, refl, clamp(fres * 0.76 + 0.06, 0.0, 0.82));
        float sr = max(dot(R, uSunDir), 0.0);
        col += vec3(1.0, 0.72, 0.42) * (pow(sr, 260.0) * 2.8 + pow(sr, 22.0) * 0.13);
        float soft = fbmLow(vec3(p.x * 0.55, p.y * 1.05, t * 0.28));
        float shore = (1.0 - smoothstep(0.12, 1.35, vWorld.z)) * step(0.0, vWorld.z);
        float foam = shore * smoothstep(0.36, 0.70, soft + 0.16) * 0.55;
        float crest = smoothstep(0.60, 0.86, soft);
        col += vec3(0.55, 0.70, 0.72) * crest * 0.05;
        col = mix(col, vec3(0.86, 0.93, 0.93), foam);
        float dist = length(cameraPosition - vWorld);
        float fogF = 1.0 - exp(-uFogDensity * uFogDensity * dist * dist);
        col = mix(col, uFogColor, clamp(fogF * 0.9, 0.0, 1.0));
        gl_FragColor = vec4(col, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }
    `,
  });
  seaMesh.material = waterMat;
  seaMesh.castShadow = false; seaMesh.receiveShadow = false;
  seaMesh.frustumCulled = false;
}

/* ------------------------------ rainbow ---------------------------- */
function setupRainbow() {
  const a = SUN_DIR.clone().negate().normalize();
  const up = new THREE.Vector3(0, 1, 0);
  const u = up.clone().sub(a.clone().multiplyScalar(up.dot(a))).normalize();
  const right = new THREE.Vector3().crossVectors(u, a).normalize();
  const D = 360.0;
  const A0 = 40.35 * DEG, A1 = 42.68 * DEG;
  const NB = 160, NC = 8;
  const positions = [], uvs = [], indices = [];
  const dir = new THREE.Vector3(), tmp = new THREE.Vector3();
  for (let j = 0; j <= NB; j++) {
    const beta = (-88 + 176 * j / NB) * DEG;
    const cb = Math.cos(beta), sb = Math.sin(beta);
    for (let i = 0; i <= NC; i++) {
      const uu = i / NC;
      const alpha = A0 + (A1 - A0) * uu;
      dir.copy(a).multiplyScalar(Math.cos(alpha));
      tmp.copy(u).multiplyScalar(cb).addScaledVector(right, sb).multiplyScalar(Math.sin(alpha));
      dir.add(tmp).normalize();
      positions.push(dir.x * D, dir.y * D, dir.z * D);
      uvs.push(uu, j / NB);
    }
  }
  for (let j = 0; j < NB; j++) {
    for (let i = 0; i < NC; i++) {
      const p0 = j * (NC + 1) + i, p1 = p0 + 1, p2 = p0 + (NC + 1), p3 = p2 + 1;
      indices.push(p0, p2, p1, p1, p2, p3);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  const mat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, depthTest: true, side: THREE.DoubleSide, fog: false,
    uniforms: { uOpacity: { value: 0.80 } },
    vertexShader: `
      varying vec2 vUv;
      void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }
    `,
    fragmentShader: `
      uniform float uOpacity;
      varying vec2 vUv;
      vec3 toLin(vec3 c){ return pow(c, vec3(2.2)); }
      void main(){
        float u = clamp(vUv.x, 0.0, 1.0);
        vec3 c = toLin(vec3(0.52, 0.25, 0.95));
        c = mix(c, toLin(vec3(0.21, 0.40, 1.00)), smoothstep(0.05, 0.22, u));
        c = mix(c, toLin(vec3(0.15, 0.80, 0.90)), smoothstep(0.20, 0.36, u));
        c = mix(c, toLin(vec3(0.30, 0.92, 0.36)), smoothstep(0.34, 0.50, u));
        c = mix(c, toLin(vec3(0.99, 0.90, 0.25)), smoothstep(0.48, 0.64, u));
        c = mix(c, toLin(vec3(0.99, 0.55, 0.16)), smoothstep(0.62, 0.78, u));
        c = mix(c, toLin(vec3(0.96, 0.20, 0.15)), smoothstep(0.76, 0.93, u));
        float edge = smoothstep(0.0, 0.08, u) * (1.0 - smoothstep(0.92, 1.0, u));
        gl_FragColor = vec4(c, edge * uOpacity);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }
    `,
  });
  rainbowMesh = new THREE.Mesh(geo, mat);
  rainbowMesh.frustumCulled = false;
  rainbowMesh.renderOrder = 3;
  rainbowMesh.visible = state.rainbow;
  scene.add(rainbowMesh);
}

/* --------------------------- rain streaks -------------------------- */
function makeStreakSeeds(count, opt) {
  const out = [];
  for (let i = 0; i < count; i++) {
    out.push({
      x: rand(opt.minX, opt.maxX), z: rand(opt.minZ, opt.maxZ),
      top: opt.top, bottom: opt.bottom,
      len: rand(opt.lenMin, opt.lenMax), speed: rand(opt.speedMin, opt.speedMax),
      phase: Math.random(), slantX: opt.slantX, slantZ: opt.slantZ,
    });
  }
  return out;
}
class StreakSet {
  constructor(seeds, color, opacity) {
    this.seeds = seeds; this.n = seeds.length;
    this.pos = new Float32Array(this.n * 6);
    const geom = new THREE.BufferGeometry();
    geom.setAttribute('position', new THREE.BufferAttribute(this.pos, 3));
    const mat = new THREE.LineBasicMaterial({ color, transparent: true, opacity, depthWrite: false, toneMapped: false, fog: false });
    this.lines = new THREE.LineSegments(geom, mat);
    this.lines.frustumCulled = false; this.lines.renderOrder = 6;
  }
  update(t) {
    const { seeds, pos } = this;
    for (let i = 0; i < this.n; i++) {
      const s = seeds[i]; const range = s.top - s.bottom + s.len;
      const u = (s.phase * range + t * s.speed) % range;
      const y = s.top - u;
      const j = i * 6;
      if (y + s.len <= s.bottom) { pos[j + 1] = -90; pos[j + 4] = -90; continue; }
      const yb = Math.max(y, s.bottom), yt = y + s.len;
      pos[j] = s.x + s.slantX * (yt - yb); pos[j + 1] = yb; pos[j + 2] = s.z + s.slantZ * (yt - yb);
      pos[j + 3] = s.x; pos[j + 4] = yt; pos[j + 5] = s.z;
    }
    this.lines.geometry.attributes.position.needsUpdate = true;
  }
}
function setupRain() {
  const slantX = 0.11, slantZ = 0.17;
  // broad rain curtain across harbor + town (Three coords: x east, z south positive over the sea)
  const nAmb = LOW_POWER ? 620 : 1350, nWarm = LOW_POWER ? 140 : 330, nNear = LOW_POWER ? 120 : 260;
  const amb = makeStreakSeeds(nAmb, { minX: -46, maxX: 48, minZ: -12, maxZ: 74, top: 25, bottom: 0.15, lenMin: 0.35, lenMax: 0.95, speedMin: 14.5, speedMax: 20.5, slantX, slantZ });
  const warm = makeStreakSeeds(nWarm, { minX: -36, maxX: 46, minZ: -8, maxZ: 66, top: 24, bottom: 0.2, lenMin: 0.5, lenMax: 1.25, speedMin: 15.5, speedMax: 21.5, slantX, slantZ });
  const near = makeStreakSeeds(nNear, { minX: -10, maxX: 10, minZ: -10, maxZ: 10, top: 11.5, bottom: 0.15, lenMin: 0.24, lenMax: 0.58, speedMin: 15.0, speedMax: 20.0, slantX, slantZ });
  rainSystem = {
    ambient: new StreakSet(amb, 0xdcf0ff, 0.40),
    warm: new StreakSet(warm, 0xfff0d2, 0.46),
    near: new StreakSet(near, 0xffffff, 0.34),
  };
  scene.add(rainSystem.ambient.lines, rainSystem.warm.lines, rainSystem.near.lines);
}

/* ------------------------------ ripples ---------------------------- */
function makeRingTexture() {
  const c = document.createElement('canvas'); c.width = 128; c.height = 128;
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(64, 64, 22, 64, 64, 63);
  g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(0.52, 'rgba(255,255,255,0.04)');
  g.addColorStop(0.70, 'rgba(255,255,255,0.85)'); g.addColorStop(0.80, 'rgba(255,255,255,0.32)');
  g.addColorStop(0.90, 'rgba(255,255,255,0.55)'); g.addColorStop(1, 'rgba(255,255,255,0)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t;
}
function setupRipples() {
  const ringTex = makeRingTexture();
  const geo = new THREE.PlaneGeometry(1, 1);
  const group = new THREE.Group(); group.name = 'SunshowerRipples'; scene.add(group);
  const items = [];
  const spawn = (it, initial = false) => {
    const z = Math.random();
    if (z < 0.44) {            // stone quay / yard (Three z negative on land)
      it.x = rand(-42, 42); it.z = rand(-12.5, -0.5); it.y = 2.035;
    } else if (z < 0.60) {     // wooden pier
      it.x = rand(-4.8, 4.8); it.z = rand(0.8, 19.0); it.y = 1.555;
    } else {                   // harbor water
      it.x = rand(-32, 38); it.z = rand(1.2, 40.0); it.y = 0.045;
    }
    it.t = initial ? Math.random() * 1.5 : 0; it.dur = rand(1.0, 2.0); it.maxScale = rand(0.45, 1.25);
    it.mesh.position.set(it.x, it.y, it.z);
  };
  const nRipples = LOW_POWER ? 16 : 34;
  for (let i = 0; i < nRipples; i++) {
    const mat = new THREE.MeshBasicMaterial({ map: ringTex, color: 0xeaf6ff, transparent: true, opacity: 0, depthWrite: false, toneMapped: false, fog: false });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.rotation.x = -Math.PI / 2; mesh.renderOrder = 4; group.add(mesh);
    const it = { mesh, mat, t: 0, dur: 1.5, maxScale: 1, x: 0, z: 0, y: 0 };
    spawn(it, true); items.push(it);
  }
  rippleSystem = { group, items, spawn };
}
function updateWeather(dt) {
  if (rainSystem) {
    rainSystem.ambient.lines.visible = state.rain;
    rainSystem.warm.lines.visible = state.rain;
    rainSystem.near.lines.visible = state.rain && camera.position.y < 26;
    if (rainSystem.near.lines.visible) rainSystem.near.lines.position.set(camera.position.x, 0, camera.position.z);
    if (state.rain) {
      rainSystem.ambient.update(clock.elapsed);
      rainSystem.warm.update(clock.elapsed);
      if (rainSystem.near.lines.visible) rainSystem.near.update(clock.elapsed);
    }
  }
  if (rippleSystem) {
    rippleSystem.group.visible = state.rain;
    if (state.rain) {
      for (const it of rippleSystem.items) {
        it.t += dt;
        if (it.t >= it.dur) rippleSystem.spawn(it, false);
        const u = clamp(it.t / it.dur, 0, 1);
        const s = 0.16 + u * it.maxScale;
        it.mesh.scale.set(s, s, 1);
        it.mat.opacity = Math.sin(Math.PI * Math.pow(u, 0.72)) * (1 - 0.30 * u) * 0.46;
      }
    }
  }
}

/* ----------------------------- model load -------------------------- */
async function gunzipBuffer(gzBuffer) {
  if (typeof DecompressionStream === 'undefined') {
    throw new Error('当前浏览器不支持 gzip 解压，请通过本地 HTTP 服务打开（将自动回退加载 scene.glb）。');
  }
  const stream = new Blob([gzBuffer]).stream().pipeThrough(new DecompressionStream('gzip'));
  return await new Response(stream).arrayBuffer();
}
function loadScript(src) {
  return new Promise((resolve, reject) => {
    const s = document.createElement('script');
    s.src = src; s.async = true;
    s.onload = resolve;
    s.onerror = () => reject(new Error('无法加载 ' + src));
    document.head.appendChild(s);
  });
}
async function loadSceneBuffer() {
  // ---- file:// double-click mode: use the embedded gzip base64 bundle (scene-data.js) ----
  if (SCENE_SRC.type === 'embedded') {
    setLoader(10, '加载内嵌场景数据（离线模式）…');
    await new Promise((r) => setTimeout(r, 16));
    await loadScript('scene-data.js');
    if (!window.__SCENE_GLB_GZIP_B64__) throw new Error('内嵌场景数据缺失（scene-data.js）');
    const b64 = window.__SCENE_GLB_GZIP_B64__;
    setLoader(30, '解码内嵌场景数据…');
    await new Promise((r) => setTimeout(r, 16));
    const bin = atob(b64);
    const len = bin.length;
    const bytes = new Uint8Array(len);
    for (let i = 0; i < len; i += 16384) {
      const end = Math.min(len, i + 16384);
      for (let j = i; j < end; j++) bytes[j] = bin.charCodeAt(j);
    }
    window.__SCENE_GLB_GZIP_B64__ = null;
    stats.gzipBytes = len;
    setLoader(46, '解压场景数据（无需 WASM）…');
    await new Promise((r) => setTimeout(r, 10));
    stats.source = 'embedded';
    return await gunzipBuffer(bytes.buffer);
  }
  // ---- HTTP(S) mode: stream the right GLB (phones get the light mobile model) ----
  const url = SCENE_SRC.url;
  setLoader(8, SCENE_SRC.low ? '连接渔港（手机轻量模型）…' : '连接渔港（完整模型）…');
  let resp;
  try {
    resp = await fetch(url, { credentials: 'same-origin' });
  } catch (e) {
    throw new Error('网络请求失败，请检查网络后重试（' + url + '）');
  }
  if (!resp.ok) throw new Error('无法读取 ' + url + ' (' + resp.status + ')');
  const meta = window.__SCENE_META__ || {};
  const variant = SCENE_SRC.low ? meta.mobile : meta.desktop;
  const estRaw = (variant && variant.raw) || (SCENE_SRC.low ? 4070000 : 8400000);
  const reader = resp.body && resp.body.getReader ? resp.body.getReader() : null;
  if (!reader) {
    const buf = await resp.arrayBuffer();
    stats.source = url;
    return buf;
  }
  const chunks = []; let received = 0; let lastPct = 8;
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value); received += value.length;
    const frac = 1 - Math.exp(-1.25 * received / estRaw);
    const pct = Math.min(70, 10 + 60 * frac);
    if (pct - lastPct > 1.2) {
      lastPct = pct;
      setLoader(pct, '正在加载渔港 ' + (received / 1048576).toFixed(1) + ' MB' + (SCENE_SRC.low ? '（轻量版）' : '') + '…');
    }
  }
  const all = new Uint8Array(received); let off = 0;
  for (const c of chunks) { all.set(c, off); off += c.length; }
  stats.source = url; stats.rawBytes = received;
  return all.buffer;
}
async function loadModel() {
  const buf = await loadSceneBuffer();
  stats.bytes = buf.byteLength;
  const meta = window.__SCENE_META__ || {};
  let loadBytes = 0;
  if (SCENE_SRC.type === 'embedded') {
    loadBytes = window.__SCENE_WEB_BYTES__ || meta.webBytesEmbedded || 0;
  } else {
    const v = SCENE_SRC.low ? meta.mobile : meta.desktop;
    loadBytes = ((v && v.gzip) || 0) + (meta.appGzip || 0) + (meta.miscGzip || 0);
  }
  stats.webBytes = loadBytes;
  stats.variant = SCENE_SRC.type === 'embedded' ? 'embedded' : (SCENE_SRC.low ? 'mobile' : 'desktop');
  stats.lowPower = LOW_POWER;
  setLoader(76, LOW_POWER ? '解析轻量模型并搭建渔港…' : '搭建灯塔、鱼市、渔船与山坡小镇…');
  await new Promise((r) => setTimeout(r, 20));
  const loader = new GLTFLoader();
  const gltf = await new Promise((resolve, reject) => loader.parse(buf, '', resolve, reject));
  modelRoot = gltf.scene;
  modelRoot.name = 'SunshowerHarborScene';
  scene.add(modelRoot);
  const matSet = new Set();
  let tris = 0, meshes = 0;
  modelRoot.traverse((o) => {
    if (!o.isMesh) return;
    meshes++;
    const g = o.geometry;
    const count = g.index ? g.index.count : (g.attributes.position ? g.attributes.position.count : 0);
    tris += Math.floor(count / 3);
    const ms = Array.isArray(o.material) ? o.material : [o.material];
    ms.forEach((m) => m && matSet.add(m));
  });
  stats.triangles = tris; stats.meshes = meshes; stats.materials = matSet.size;
  tuneMaterials(modelRoot);
  prepareModel();
  const triEl = $('#stat-tri'), sizeEl = $('#stat-size'), detEl = $('#stat-detail');
  if (triEl) triEl.textContent = (tris / 1000).toFixed(0) + 'K TRI';
  const mb = buf.byteLength / 1048576;
  const webMb = (stats.webBytes || 0) / 1048576;
  if (sizeEl) {
    sizeEl.textContent = webMb > 0 ? '≈' + webMb.toFixed(1) + ' MB LOAD' : mb.toFixed(1) + ' MB GLB';
    if (SCENE_SRC.type === 'embedded') {
      sizeEl.title = '离线内嵌模式首屏约 ' + webMb.toFixed(1) + ' MB；解压后 GLB ' + mb.toFixed(1) + ' MB';
    } else {
      const v = SCENE_SRC.low ? meta.mobile : meta.desktop;
      sizeEl.title = '首屏传输约 ' + webMb.toFixed(1) + ' MB（按 GitHub Pages gzip 后估算：模型 ' + ((v && v.gzip ? v.gzip : 0) / 1048576).toFixed(2) + ' MB + 查看器约 ' + (((meta.appGzip || 0) + (meta.miscGzip || 0)) / 1048576).toFixed(2) + ' MB）；模型原始大小 ' + mb.toFixed(1) + ' MB';
    }
  }
  if (detEl) detEl.textContent = (tris / 1000).toFixed(0) + 'K tris · ' + meshes + ' 图元 · ' + matSet.size + ' 材质 · GLB ' + mb.toFixed(1) + ' MB' + (webMb > 0 ? (SCENE_SRC.type === 'embedded' ? ' · 内嵌首屏约 ' : ' · 首屏传输约 ') + webMb.toFixed(1) + ' MB' : '') + (LOW_POWER ? ' · 轻量模式' : '');
  return gltf;
}

function prepareModel() {
  const BOB_CFG = {
    Boat_Trawler: { amp: 0.045, roll: 0.011, freq: 0.82 },
    Boat_Red:     { amp: 0.055, roll: 0.017, freq: 0.95 },
    Boat_Teal:    { amp: 0.065, roll: 0.024, freq: 1.15 },
    Boat_Orange:  { amp: 0.070, roll: 0.027, freq: 1.22 },
    Boat_Yellow:  { amp: 0.065, roll: 0.025, freq: 1.12 },
    Boat_Blue:    { amp: 0.060, roll: 0.022, freq: 1.08 },
    Boat_Coral:   { amp: 0.065, roll: 0.024, freq: 1.18 },
    Boat_Far:     { amp: 0.080, roll: 0.026, freq: 0.78 },
  };
  // configure every primitive mesh (shadows, ocean shader)
  modelRoot.traverse((o) => {
    if (!o.isMesh) return;
    const nm = o.name || '';
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    if (nm === 'WEB_Sea') { setupOcean(o); return; }
    const transparent = mats.some((m) => m && m.transparent);
    o.castShadow = !transparent && !/Gulls|SeaFoam|Sea$/.test(nm);
    o.receiveShadow = true;
  });
  // animate the logical group nodes (boats / flying gull flocks), never their primitive children
  let bi = 0, gi = 0;
  for (const node of modelRoot.children) {
    const nm = node.name || '';
    if (nm.startsWith('WEB_Boat_')) {
      const key = nm.replace(/^WEB_/, '');
      const cfg = BOB_CFG[key] || { amp: 0.05, roll: 0.02, freq: 1.0 };
      bobbers.push({ obj: node, basePos: node.position.clone(), baseRot: node.rotation.clone(), phase: (bi * 1.37) % (Math.PI * 2), cfg });
      bi++;
    } else if (nm.startsWith('WEB_Gulls_Fly')) {
      flyers.push({ obj: node, basePos: node.position.clone(), baseRot: node.rotation.clone(), phase: gi * 2.1 + 0.4, idx: gi });
      gi++;
    }
  }
  if (renderer) { renderer.shadowMap.needsUpdate = true; }
}

function updateLife(dt) {
  const t = clock.elapsed;
  for (const b of bobbers) {
    const c = b.cfg, p = b.phase;
    b.obj.position.y = b.basePos.y + Math.sin(t * c.freq + p) * c.amp;
    b.obj.rotation.z = b.baseRot.z + Math.sin(t * c.freq * 0.83 + p * 1.7) * c.roll;
    b.obj.rotation.x = b.baseRot.x + Math.sin(t * c.freq * 0.61 + p * 0.6) * c.roll * 0.55;
  }
  for (const g of flyers) {
    const p = g.phase, s = g.idx === 0 ? 1.0 : -1.0;
    g.obj.position.x = g.basePos.x + Math.sin(t * 0.11 + p) * 7.5 * s;
    g.obj.position.z = g.basePos.z + Math.cos(t * 0.15 + p) * 5.5;
    g.obj.position.y = g.basePos.y + Math.sin(t * 0.45 + p) * 1.1;
    g.obj.rotation.y = g.baseRot.y + Math.sin(t * 0.11 + p) * 0.22;
  }
}

/* ----------------------------- cameras ----------------------------- */
function easeInOutCubic(t) { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }
function setActivePresetButton(key) {
  document.querySelectorAll('.preset').forEach((b) => b.classList.toggle('active', b.dataset.preset === key));
}
function cancelTween() {
  if (!tween) return;
  tween = null; controls.enabled = true; controls.autoRotate = state.rotate;
}
function tweenTo(key, duration = 1500) {
  const p = PRESETS[key];
  tween = {
    key, start: performance.now(), dur: duration,
    fromPos: camera.position.clone(), toPos: p.pos.clone(),
    fromTarget: controls.target.clone(), toTarget: p.target.clone(),
    fromLens: currentLens, toLens: p.lens,
  };
  controls.enabled = false; controls.autoRotate = false;
}
function applyPreset(key, animate = true) {
  const p = PRESETS[key]; if (!p) return;
  state.preset = key; setActivePresetButton(key);
  controls.minDistance = 2.0;
  controls.maxDistance = key === 'overview' ? 240 : 180;
  controls.minPolarAngle = 0.06;
  controls.maxPolarAngle = Math.PI * 0.497;
  try { history.replaceState(null, '', '#' + key); } catch (e) { /* file:// may disallow */ }
  if (animate && state.ready) {
    tweenTo(key, 1550);
  } else {
    cancelTween();
    camera.position.copy(p.pos); controls.target.copy(p.target);
    applyLens(p.lens); controls.update();
    controls.autoRotate = state.rotate;
  }
}
function updateTween(now) {
  if (!tween) return;
  const u = clamp((now - tween.start) / tween.dur, 0, 1);
  const e = easeInOutCubic(u);
  camera.position.lerpVectors(tween.fromPos, tween.toPos, e);
  controls.target.lerpVectors(tween.fromTarget, tween.toTarget, e);
  applyLens(tween.fromLens + (tween.toLens - tween.fromLens) * e);
  if (u >= 1) {
    tween = null;
    controls.enabled = true; controls.autoRotate = state.rotate; controls.update();
  }
}

/* ------------------------------- UI -------------------------------- */
function setToggleUI(btn, on) { if (btn) btn.classList.toggle('active', on); }
function bindUI() {
  document.querySelectorAll('.preset').forEach((btn) => {
    btn.addEventListener('click', () => { applyPreset(btn.dataset.preset, true); });
  });
  const tglRotate = $('#tgl-rotate'), tglRain = $('#tgl-rain'), tglRainbow = $('#tgl-rainbow'), tglBloom = $('#tgl-bloom');
  tglRotate && tglRotate.addEventListener('click', () => {
    state.rotate = !state.rotate; setToggleUI(tglRotate, state.rotate);
    controls.autoRotate = state.rotate && !tween;
  });
  tglRain && tglRain.addEventListener('click', () => {
    state.rain = !state.rain; setToggleUI(tglRain, state.rain);
    updateWeather(0);
  });
  tglRainbow && tglRainbow.addEventListener('click', () => {
    state.rainbow = !state.rainbow; setToggleUI(tglRainbow, state.rainbow);
    if (rainbowMesh) rainbowMesh.visible = state.rainbow;
  });
  tglBloom && tglBloom.addEventListener('click', () => {
    if (!bloomPass) return;
    state.bloom = !state.bloom; setToggleUI(tglBloom, state.bloom);
    bloomPass.enabled = state.bloom;
  });
  const fullBtn = $('#btn-full');
  const toggleFull = () => {
    try {
      if (!document.fullscreenElement) document.documentElement.requestFullscreen && document.documentElement.requestFullscreen();
      else document.exitFullscreen && document.exitFullscreen();
    } catch (e) { /* ignore */ }
  };
  fullBtn && fullBtn.addEventListener('click', toggleFull);
  window.addEventListener('keydown', (ev) => {
    if (ev.metaKey || ev.ctrlKey || ev.altKey) return;
    if (ev.key >= '1' && ev.key <= '6') { applyPreset(PRESET_KEYS[Number(ev.key) - 1], true); }
    else if (ev.key === 'r' || ev.key === 'R') tglRotate && tglRotate.click();
    else if (ev.key === 'p' || ev.key === 'P') tglRain && tglRain.click();
    else if (ev.key === 'k' || ev.key === 'K') tglRainbow && tglRainbow.click();
    else if (ev.key === 'b' || ev.key === 'B') tglBloom && tglBloom.click();
    else if (ev.key === 'f' || ev.key === 'F') toggleFull();
  });
  window.addEventListener('resize', onResize);
}

/* ------------------------------ loop ------------------------------- */
function updateFps(dt) {
  fpsAcc += dt; fpsFrames++;
  if (fpsAcc >= 0.5) {
    fpsValue = Math.round(fpsFrames / fpsAcc);
    const el = $('#fps'); if (el) el.textContent = fpsValue + ' FPS';
    fpsAcc = 0; fpsFrames = 0;
    const fpsFloor = LOW_POWER ? 38 : 28;
    const minDpr = LOW_POWER ? 0.75 : 1.0;
    if (state.ready && (performance.now() - readyTime) > 1500 && fpsValue < fpsFloor && dpr > minDpr) {
      slowSamples++;
      if (slowSamples >= 2) { dpr = Math.max(minDpr, dpr - (LOW_POWER ? 0.15 : 0.2)); slowSamples = 0; onResize(); }
    } else { slowSamples = 0; }
  }
}
function loop(now) {
  requestAnimationFrame(loop);
  if (!clock.last) clock.last = now;
  const dt = Math.min(0.05, Math.max(0.001, (now - clock.last) / 1000));
  clock.last = now; clock.elapsed += dt;
  if (tween) updateTween(now);
  if (controls.enabled) controls.update();
  if (skyMesh) { skyMesh.position.copy(camera.position); if (skyMat) skyMat.uniforms.uTime.value = clock.elapsed; }
  if (rainbowMesh) {
    rainbowMesh.position.copy(camera.position);
    if (waterMat) { waterMat.uniforms.uTime.value = clock.elapsed; }
  } else if (waterMat) { waterMat.uniforms.uTime.value = clock.elapsed; }
  if (state.ready) {
    updateLife(dt);
    updateWeather(dt);
    updateFps(dt);
  }
  if (composer) composer.render(dt); else renderer.render(scene, camera);
  if (state.ready && !document.documentElement.dataset.ready) document.documentElement.dataset.ready = '1';
}

/* ------------------------------- boot ------------------------------ */
async function boot() {
  try {
    initRenderer();
    if (!LOW_POWER) initPost();
    initSky();
    setupLighting();
    bindUI();
    camera.aspect = window.innerWidth / window.innerHeight;
    applyLens(PRESETS.hero.lens);
    const hashKey = (location.hash || '').replace('#', '');
    const startKey = PRESETS[hashKey] ? hashKey : 'hero';
    state.preset = startKey; setActivePresetButton(startKey);
    setLoader(6, '唤醒渲染器…');
    requestAnimationFrame(loop);
    await loadModel();
    setLoader(86, '布置太阳雨、彩虹与海浪…');
    await new Promise((r) => setTimeout(r, 20));
    setupRainbow();
    setupRain();
    setupRipples();
    const p = PRESETS[startKey];
    camera.position.copy(p.pos); controls.target.copy(p.target);
    camera.aspect = window.innerWidth / window.innerHeight;
    applyLens(p.lens); controls.update();
    controls.autoRotate = state.rotate;
    if (waterMat) { waterMat.uniforms.uFogColor.value.copy(scene.fog.color); }
    setLoader(97, '点亮阳光、彩虹与渔港灯火…');
    await new Promise((r) => setTimeout(r, 120));
    // first real frame (also renders the one-time static shadow map)
    renderer.shadowMap.needsUpdate = true;
    if (composer) composer.render(0.016); else renderer.render(scene, camera);
    state.ready = true; readyTime = performance.now();
    setLoader(100, LOW_POWER ? '欢迎来到太阳雨中的渔港（轻量模式）' : '欢迎来到太阳雨中的渔港');
    setTimeout(hideLoader, 260);
    // cache-first service worker for fast repeat visits on phones (HTTPS only)
    if ('serviceWorker' in navigator && location.protocol === 'https:') {
      navigator.serviceWorker.register('sw.js').then((reg) => {
        const urls = ['index.html', 'style.css', 'scene-meta.js', 'app.js'];
        if (SCENE_SRC.type === 'fetch' && SCENE_SRC.url) urls.push(SCENE_SRC.url);
        const warm = () => {
          const sw = navigator.serviceWorker.controller || reg.active || reg.waiting || reg.installing;
          if (sw) { try { sw.postMessage({ type: 'cache-urls', urls }); } catch (e) { /* ignore */ } }
        };
        navigator.serviceWorker.ready.then(() => {
          if (navigator.serviceWorker.controller) warm();
          else {
            navigator.serviceWorker.addEventListener('controllerchange', warm, { once: true });
            setTimeout(warm, 800);
          }
        });
      }).catch(() => {});
    }
  } catch (err) {
    console.error(err);
    fail((err && err.message) ? err.message : String(err));
  }
}

window.addEventListener('error', (e) => { if (!state.ready) console.error('[window error]', e.message); });
boot();

/* debug / automation hooks */
window.__viewer = {
  state, PRESETS, lowPower: LOW_POWER, sceneSrc: SCENE_SRC,
  go: (key, animate = false) => applyPreset(key, animate),
  ready: () => state.ready,
  get camera() { return camera; }, get controls() { return controls; }, get renderer() { return renderer; },
  get scene() { return scene; }, get composer() { return composer; }, get bloomPass() { return bloomPass; },
  get stats() { return stats; }, get fps() { return fpsValue; },
  get materials() { return rawMaterials; }, get rainbow() { return rainbowMesh; },
  get sky() { return skyMat; }, get water() { return waterMat; },
  get bobbers() { return bobbers; }, get flyers() { return flyers; },
};