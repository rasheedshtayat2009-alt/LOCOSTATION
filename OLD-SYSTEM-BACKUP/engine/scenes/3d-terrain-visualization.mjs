// engine/scenes/3d-terrain-visualization.mjs
// A real WebGL (three.js) scene — the project's FIRST 3D scene type. Renders a simple elevation
// profile: a copper ribbon following a route's recorded x/y position, raised to its recorded
// elevation, over a plain ground plane, with a slow orbital camera move. This is explicitly an
// ILLUSTRATIVE elevation profile built from whatever route points the caller supplies — it is
// NOT surveyed/measured terrain, and says so on screen (same honesty discipline as route-map.mjs
// and engineering-cutaway.mjs: never present a generated visualization as if it were sourced
// data unless it actually is).
//
// Rendering note: headless Chromium (as launched by engine/render/capture.mjs, no extra flags)
// DOES create a working WebGL2 context (verified empirically — see status/fragments/scenes-batch2.md).
// However, an ES module `<script type="module">` cannot `import` another module across a file://
// boundary (Chromium enforces module-fetch CORS even same-scheme on file://, confirmed empirically),
// so three.js's ESM build can't be loaded with a normal `import * as THREE from '...three.module.js'`
// once this page is written to disk and opened via file://. Fix used here: inline the full
// three.module.js source text (read at build time) into its OWN <script type="module"> tag (so its
// internal top-level identifiers can never collide with our own code's), have it hang the handful of
// classes we use off `window.THREE`, then start a SECOND <script type="module"> (opened by closing/
// reopening the tag inside the bodyScript string) for our own code + RUNTIME_HELPERS_SRC. three.js
// renders into an off-DOM <canvas> (never appended to the document), and each frame we
// ctx.drawImage() that WebGL canvas onto the page's real 2D `#stage` canvas, then draw the
// disclaimer/title/caption as normal 2D overlay on top. This keeps the render contract identical
// to every other scene (single #stage canvas, window.DUR + window.render(t)).
//
// params:
//   duration     seconds (required)
//   title        headline, e.g. "ELEVATION PROFILE — SIERRA GRADE"
//   routePoints  [{ x, y, elevation }] — x/y normalized 0-1 across the route's footprint,
//                elevation in arbitrary units (relative only; this is not survey data)
//   caption      optional technical lower-third label
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const THREE_SRC = fs.readFileSync(path.join(HERE, '../node_modules/three/build/three.module.js'), 'utf8');

// Classes our scene code actually needs, hung off window.THREE by the first <script type="module">
// so the second script (our own code) never needs an `import` statement at all.
const THREE_EXPOSE = [
  'Scene', 'Color', 'Fog', 'PerspectiveCamera', 'WebGLRenderer',
  'AmbientLight', 'DirectionalLight',
  'Vector3', 'CatmullRomCurve3', 'TubeGeometry', 'BufferGeometry', 'Float32BufferAttribute',
  'Mesh', 'MeshStandardMaterial', 'MeshBasicMaterial', 'LineBasicMaterial', 'Line',
  'PlaneGeometry', 'GridHelper', 'SphereGeometry',
];

export function buildPage(params = {}) {
  const { duration = 8, title = '', routePoints = [], caption = '' } = params;
  if (!Array.isArray(routePoints) || routePoints.length < 2) {
    throw new Error('3d-terrain-visualization: params.routePoints needs at least 2 points');
  }

  const threeModuleScript = `${THREE_SRC}\nwindow.THREE = { ${THREE_EXPOSE.join(', ')} };\n`;

  const ourScript = `
${RUNTIME_HELPERS_SRC}
const T = window.THREE;
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
window.DUR = ${JSON.stringify(duration)};
const TITLE = ${JSON.stringify(title)};
const CAPTION = ${JSON.stringify(caption)};
const ROUTE = ${JSON.stringify(routePoints)};

// off-DOM WebGL target canvas: never appended to the document, three.js only needs it as a
// render target, and keeping it off-DOM avoids capture.mjs's whole-page screenshot picking it up
// as a second visible element (the page contract is a single #stage canvas).
const glCanvas = document.createElement('canvas');
glCanvas.width = W; glCanvas.height = H;
const renderer = new T.WebGLRenderer({ canvas: glCanvas, antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W, H, false);
renderer.setPixelRatio(1);

const COPPER = ${JSON.stringify(parseInt('C69A52', 16))};
const STEEL = ${JSON.stringify(parseInt('101820', 16))};
const GRAY = ${JSON.stringify(parseInt('34434D', 16))};
const IVORY = ${JSON.stringify(parseInt('E7E2D6', 16))};

const scene = new T.Scene();
scene.background = new T.Color(STEEL);
scene.fog = new T.Fog(STEEL, 60, 220);

const camera = new T.PerspectiveCamera(42, W / H, 0.1, 1000);

scene.add(new T.AmbientLight(IVORY, 0.9));
const sun = new T.DirectionalLight(0xffffff, 1.1);
sun.position.set(40, 80, 30);
scene.add(sun);

// Map normalized route points into world space. Elevation is relative-only -- we normalize it
// against the route's own min/max so the ribbon always reads clearly regardless of unit scale,
// rather than assuming any real-world units.
const SPAN_X = 140, SPAN_Z = 80, MAX_HEIGHT = 30;
const elevs = ROUTE.map(p => p.elevation || 0);
const eMin = Math.min(...elevs), eMax = Math.max(...elevs);
const eRange = (eMax - eMin) || 1;
function worldOf(p) {
  const x = (p.x - 0.5) * SPAN_X;
  const z = (p.y - 0.5) * SPAN_Z;
  const y = ((p.elevation || 0) - eMin) / eRange * MAX_HEIGHT;
  return new T.Vector3(x, y, z);
}
const worldPts = ROUTE.map(worldOf);

// ground plane, plain and understated -- a reference surface, not a terrain mesh
const ground = new T.Mesh(
  new T.PlaneGeometry(SPAN_X * 1.6, SPAN_Z * 1.6),
  new T.MeshStandardMaterial({ color: GRAY, roughness: 1 })
);
ground.rotation.x = -Math.PI / 2;
ground.position.y = 0;
scene.add(ground);
const grid = new T.GridHelper(Math.max(SPAN_X, SPAN_Z) * 1.6, 24, STEEL, STEEL);
grid.position.y = 0.05;
grid.material.opacity = 0.35;
grid.material.transparent = true;
scene.add(grid);

// the route ribbon itself: a tube along a smooth curve through the (sparse) route points
const curve = new T.CatmullRomCurve3(worldPts, false, 'catmullrom', 0.2);
const tubeGeo = new T.TubeGeometry(curve, Math.max(64, worldPts.length * 8), 0.9, 8, false);
const tube = new T.Mesh(tubeGeo, new T.MeshStandardMaterial({ color: COPPER, roughness: 0.4, metalness: 0.3 }));
scene.add(tube);

// thin drop-lines from the ribbon down to the ground at each recorded point, so the elevation
// reads as a profile (how far above the plane each point sits), not just a floating ribbon
worldPts.forEach((p) => {
  const geo = new T.BufferGeometry();
  geo.setAttribute('position', new T.Float32BufferAttribute([p.x, p.y, p.z, p.x, 0, p.z], 3));
  const line = new T.Line(geo, new T.LineBasicMaterial({ color: GRAY, transparent: true, opacity: 0.6 }));
  scene.add(line);
  const marker = new T.Mesh(new T.SphereGeometry(0.7, 12, 12), new T.MeshBasicMaterial({ color: COPPER }));
  marker.position.copy(p);
  scene.add(marker);
});

const center = new T.Vector3(0, MAX_HEIGHT * 0.3, 0);

function updateCamera(t) {
  const p = clamp(t / Math.max(window.DUR, 1e-6), 0, 1);
  // slow orbital sweep (not a full revolution -- restrained, documentary camera) combined with a
  // gentle push-in, per the brief ("slow orbital or push-in camera move")
  const angle = lerp(-0.55, 0.55, easeInOut(p)) + Math.PI / 2;
  const dist = lerp(150, 118, easeInOut(p));
  const height = lerp(70, 52, easeInOut(p));
  camera.position.set(Math.cos(angle) * dist, height, Math.sin(angle) * dist);
  camera.lookAt(center);
}

window.render = function render(t) {
  updateCamera(t);
  renderer.render(scene, camera);

  ctx.fillStyle = COLORS.steelBlack;
  ctx.fillRect(0, 0, W, H);
  ctx.drawImage(glCanvas, 0, 0, W, H);

  // header band + title
  ctx.save();
  ctx.fillStyle = 'rgba(16,24,32,0.55)';
  ctx.fillRect(0, 0, W, 150);
  ctx.textAlign = 'center';
  ctx.fillStyle = COLORS.historicalIvory;
  ctx.font = '600 44px ' + FONTS.title;
  ctx.fillText(TITLE, W / 2, 80);
  ctx.font = '500 20px ' + FONTS.mono;
  ctx.fillStyle = COLORS.warmCopper;
  ctx.fillText('ILLUSTRATIVE ELEVATION PROFILE — NOT SURVEYED TERRAIN DATA, SCHEMATIC SCALE', W / 2, 118);
  ctx.restore();

  drawVignette(ctx, 0.3);
  drawGrain(ctx, t, 0.04);
  drawLowerThirdCaption(ctx, CAPTION);
};

window.TEXTS = function TEXTS(t) {
  const out = [{ id: 'title', text: TITLE, x0: 0, y0: 0, x1: W, y1: 150 }];
  if (CAPTION) out.push({ id: 'caption', text: CAPTION, x0: 0, y0: H - 90, x1: W, y1: H - 90 + 64 });
  return out;
};

window.READY = true;
`;

  // Stitch two independent <script type="module"> tags into the single bodyScript string that
  // pageTemplate() wraps: our injected text closes the first tag and opens the second itself, and
  // pageTemplate's own trailing "</script>" (from its template) closes that second tag -- so
  // nothing is unbalanced and no stray tag text ends up visible or inert.
  const bodyScript = `${threeModuleScript}\n</script><script type="module">\n${ourScript}`;

  return pageTemplate({ title: '3d-terrain-visualization', bodyScript });
}
