// Shared helpers for engine/scenes/*.mjs scene modules.
// Not a public scene type itself — imported by the five scene builders below.
//
// Visual tokens now come from engine/style/tokens.mjs (the single source of truth for palette/
// type/motion constants), which didn't exist yet when this file was first written.
import { colors as COLORS, fonts as TOKEN_FONTS } from '../style/tokens.mjs';
export { COLORS };

export const FONTS = {
  title: `'${TOKEN_FONTS.headline.family}', "Arial Narrow", sans-serif`,
  body: `'${TOKEN_FONTS.body.family}', Helvetica, Arial, sans-serif`,
  mono: `'${TOKEN_FONTS.technical.family}', "Courier New", monospace`,
};

// engine/assets/fonts/ as a file:// base URL, resolved relative to this module's own location
// (engine/scenes/_shared.mjs -> ../assets/fonts/), so pages opened directly via file:// still
// find the real font files once another process has fetched them there.
import { fileURLToPath, pathToFileURL } from 'url';
import path from 'path';
const FONTS_DIR_URL = pathToFileURL(path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../assets/fonts/')).href + '/';

// @font-face pointing at the (possibly-not-yet-fetched) font files. Browsers fail a @font-face
// load silently and fall back to the next family in the font stack, so a missing file here never
// hard-fails render() — it just renders in the system fallback until the real files land.
export function fontFaceCss() {
  const u = FONTS_DIR_URL;
  // File names/formats match what engine/style/tokens.mjs actually pins (real .ttf files, not
  // .woff2 — those never existed on disk and silently fell back to system fonts until this fix).
  // Inter ships from google/fonts as one variable file; declaring a weight range lets the browser
  // interpolate 400/600 (and anything between) from that single file.
  return `
@font-face { font-family: 'Barlow Condensed'; src: url('${u}BarlowCondensed-Regular.ttf') format('truetype'); font-weight: 400; font-display: swap; }
@font-face { font-family: 'Barlow Condensed'; src: url('${u}BarlowCondensed-SemiBold.ttf') format('truetype'); font-weight: 600; font-display: swap; }
@font-face { font-family: 'Barlow Condensed'; src: url('${u}BarlowCondensed-Bold.ttf') format('truetype'); font-weight: 700; font-display: swap; }
@font-face { font-family: 'Inter'; src: url('${u}Inter-Variable.ttf') format('truetype-variations'), url('${u}Inter-Variable.ttf') format('truetype'); font-weight: 100 900; font-display: swap; }
@font-face { font-family: 'IBM Plex Mono'; src: url('${u}IBMPlexMono-Regular.ttf') format('truetype'); font-weight: 400; font-display: swap; }
@font-face { font-family: 'IBM Plex Mono'; src: url('${u}IBMPlexMono-Medium.ttf') format('truetype'); font-weight: 500; font-display: swap; }
`;
}

// Wraps a module-script body into a complete standalone HTML document with a full-bleed
// #stage canvas at 1920x1080, per the render contract (window.DUR / window.render(t)).
export function pageTemplate({ title = 'scene', extraStyle = '', bodyScript }) {
  return `<!doctype html>
<html><head><meta charset="utf-8"><title>${escapeHtml(title)}</title>
<style>
${fontFaceCss()}
html,body{margin:0;background:${COLORS.steelBlack};overflow:hidden}
#stage{display:block}
${extraStyle}
</style></head>
<body>
<canvas id="stage" width="1920" height="1080"></canvas>
<script type="module">
${bodyScript}
</script>
</body></html>`;
}

export function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

// JS-source helpers injected verbatim into the page's <script type="module">. Kept as a string
// (rather than imported at runtime) because the output HTML must be a fully standalone document
// with no further module resolution once written to disk.
export const RUNTIME_HELPERS_SRC = `
const W = 1920, H = 1080;
const COLORS = ${JSON.stringify(COLORS)};
const FONTS = ${JSON.stringify(FONTS)};

function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
function lerp(a, b, p) { return a + (b - a) * p; }
function easeInOut(p) { p = clamp(p, 0, 1); return p < 0.5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2; }
function easeOut(p) { p = clamp(p, 0, 1); return 1 - Math.pow(1 - p, 3); }
function seg(t, a, b) { return b > a ? clamp((t - a) / (b - a), 0, 1) : (t >= a ? 1 : 0); }

// deterministic pseudo-random (mulberry32) so grain is reproducible across frames/runs
function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// a fixed noise tile, generated once, tiled with a per-frame random offset for a cheap but
// genuinely-varying procedural grain (cost of tiling a small canvas instead of relighting 1920x1080
// random pixels every frame).
const GRAIN_TILE = (() => {
  const c = document.createElement('canvas'); c.width = 256; c.height = 256;
  const g = c.getContext('2d'); const img = g.createImageData(256, 256);
  const rnd = mulberry32(20260401);
  for (let i = 0; i < 256 * 256; i++) {
    const v = Math.floor(rnd() * 255);
    img.data[i * 4] = v; img.data[i * 4 + 1] = v; img.data[i * 4 + 2] = v; img.data[i * 4 + 3] = 255;
  }
  g.putImageData(img, 0, 0);
  return c;
})();
function drawGrain(ctx, t, opacity) {
  const rnd = mulberry32(Math.floor(t * 1000) + 7);
  const ox = Math.floor(rnd() * 256), oy = Math.floor(rnd() * 256);
  ctx.save();
  ctx.globalAlpha = opacity;
  ctx.globalCompositeOperation = 'overlay';
  for (let y = -256; y < H + 256; y += 256) for (let x = -256; x < W + 256; x += 256) {
    ctx.drawImage(GRAIN_TILE, x + ox, y + oy);
  }
  ctx.restore();
}

function drawVignette(ctx, strength = 0.45) {
  const g = ctx.createRadialGradient(W / 2, H / 2, H * 0.32, W / 2, H / 2, H * 0.82);
  g.addColorStop(0, 'rgba(0,0,0,0)');
  g.addColorStop(1, 'rgba(0,0,0,' + strength + ')');
  ctx.save(); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H); ctx.restore();
}

// cover-fit draw: fills (x,y,w,h) keeping aspect, cropping, focal point (fx,fy in 0..1), optional zoom
function coverFit(ctx, media, mw, mh, x, y, w, h, fx = 0.5, fy = 0.5, zoom = 1) {
  if (!mw || !mh) return;
  const s = Math.max(w / mw, h / mh) * zoom, dw = mw * s, dh = mh * s;
  const ox = clamp(x + w / 2 - fx * dw, x + w - dw, x);
  const oy = clamp(y + h / 2 - fy * dh, y + h - dh, y);
  ctx.drawImage(media, ox, oy, dw, dh);
}

// Picks the largest font size at or below baseSize (down to minSize) that keeps the given text
// within maxWidth, using the given weight/family (e.g. '600 ' + FONTS.title). Sets ctx.font to the
// result and returns the chosen size. Found necessary via real testing: several title-card scenes
// (chapter-transition.mjs and others) drew a headline at a single fixed large font size with no
// check against the text's actual measured width, so a long title ran off both edges of the
// frame -- this makes that failure mode structurally impossible for any caller that uses it.
function fitFontSize(ctx, text, maxWidth, baseSize, family, weight = '600', minSize = 36) {
  let size = baseSize;
  while (size > minSize) {
    ctx.font = weight + ' ' + size + 'px ' + family;
    if (ctx.measureText(text).width <= maxWidth) break;
    size -= 2;
  }
  ctx.font = weight + ' ' + size + 'px ' + family;
  return size;
}

// a thin Steel-Black-at-60%-opacity bar, IBM Plex Mono caption text, Historical Ivory. Shrinks
// the font down to a floor to keep a long caption on one line; if it still doesn't fit even at
// the floor size, truncates with an ellipsis rather than silently running text off-canvas (found
// via real testing: a caption long enough to describe a source in full overflowed the frame's
// right edge with no wrapping, shrinking or truncation at all -- the tail of the string was simply
// drawn past x=1920 and invisible, with no error of any kind).
function drawLowerThirdCaption(ctx, text, opts = {}) {
  if (!text) return;
  const baseSize = opts.size || 26, minSize = 16, padX = 36, barH = 64, y = H - (opts.bottom ?? 90);
  const maxWidth = W - padX * 2;
  let size = baseSize;
  ctx.font = '500 ' + size + 'px ' + FONTS.mono;
  while (size > minSize && ctx.measureText(text).width > maxWidth) {
    size -= 1;
    ctx.font = '500 ' + size + 'px ' + FONTS.mono;
  }
  let drawText = text;
  if (ctx.measureText(drawText).width > maxWidth) {
    while (drawText.length > 1 && ctx.measureText(drawText + '…').width > maxWidth) {
      drawText = drawText.slice(0, -1);
    }
    drawText += '…';
  }
  ctx.save();
  ctx.fillStyle = 'rgba(16,24,32,0.6)';
  ctx.fillRect(0, y, W, barH);
  ctx.fillStyle = COLORS.historicalIvory;
  ctx.font = '500 ' + size + 'px ' + FONTS.mono;
  ctx.textBaseline = 'middle';
  ctx.fillText(drawText, padX, y + barH / 2 + 1);
  ctx.restore();
}

// resolves once the <video> has a decoded first frame ready to draw
function waitVideoReady(video) {
  return new Promise((resolve, reject) => {
    if (video.readyState >= 2) { resolve(); return; }
    const onReady = () => { video.removeEventListener('loadeddata', onReady); video.removeEventListener('error', onErr); resolve(); };
    const onErr = () => { video.removeEventListener('loadeddata', onReady); video.removeEventListener('error', onErr); reject(new Error('video failed to load: ' + video.src)); };
    video.addEventListener('loadeddata', onReady);
    video.addEventListener('error', onErr);
  });
}

// seeks a <video> to time t and resolves once that exact frame has been decoded (the 'seeked'
// event), with a fallback timeout in case the browser never fires it (e.g. seeking to the time
// it is already parked at).
function seekVideo(video, t) {
  const target = clamp(t, 0, Math.max(0, (video.duration || t) - 1 / 120));
  return new Promise(resolve => {
    if (Math.abs(video.currentTime - target) < 1 / 120) { resolve(); return; }
    let done = false;
    const finish = () => { if (done) return; done = true; video.removeEventListener('seeked', onSeeked); resolve(); };
    const onSeeked = () => finish();
    video.addEventListener('seeked', onSeeked);
    video.currentTime = target;
    setTimeout(finish, 400);
  });
}

function loadImage(src) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error('image failed to load: ' + src));
    img.src = src;
  });
}
`;
