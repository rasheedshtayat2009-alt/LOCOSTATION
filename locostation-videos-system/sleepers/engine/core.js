// Rasheed History · engine core
// Deterministic Canvas-2D primitives shared by every scene: tokens, easing, seeded noise, text with QC registration,
// graded image drawing with an upscale/aspect guard, physically plausible lift shadows, paper, grain, lighting.
// Nothing in this file knows about a story.

export let T = null;                    // design tokens (engine/tokens.json)
export let W = 1920, H = 1080;
export let X = null;                    // current 2D context (transitions swap it for an offscreen buffer)
export let MAIN = null;
export const IMG = {}, META = {}, DATA = {};
export let FR = 0, TIME = 0;
export let OPTS = {};                   // film-level switches (film.json), e.g. tags: true shows on-screen source tags (off by default)
export function setOpts(o) { OPTS = o || {}; }
export const setFrame = (t, fps) => { TIME = t; FR = Math.floor(t * fps); };
export const setCtx = c => { X = c; };

// ── maths & easing ──
export const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
export const seg = (t, a, b) => b === a ? (t >= b ? 1 : 0) : clamp((t - a) / (b - a));
export const lerp = (a, b, k) => a + (b - a) * k;
export const ei = k => k * k * k, eo = k => 1 - Math.pow(1 - k, 3);
export const eio = k => k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
export const ess = k => k * k * (3 - 2 * k);                                   // smoothstep for camera blends
export const eoq = k => 1 - Math.pow(1 - k, 5);                                // long settle
export function rnd(s) { return function () { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
export const hash = (n) => { let h = (n | 0) * 374761393; h = (h ^ (h >>> 13)) * 1274126177; return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };

// ── QC registry: every text, image and panel drawn while recording is logged with its screen box ──
let REC = null;
export const qcBegin = () => { REC = { texts: [], images: [], panels: [] }; };
export const qcEnd = () => { const r = REC; REC = null; return r; };
export const qcOn = () => !!REC;
let QC_MUTE = 0; export const qcMute = (f) => { QC_MUTE++; try { f(); } finally { QC_MUTE--; } };
function screenBox(x0, y0, x1, y1) {           // local box → screen box through the current transform
  const m = X.getTransform(); const p = [[x0, y0], [x1, y0], [x0, y1], [x1, y1]].map(([x, y]) => [m.a * x + m.c * y + m.e, m.b * x + m.d * y + m.f]);
  const xs = p.map(q => q[0]), ys = p.map(q => q[1]); return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
}
const scaleOf = () => { const m = X.getTransform(); return Math.sqrt(Math.abs(m.a * m.d - m.b * m.c)); };
// edgeA(): 0..1 for a local box — 1 when it sits inside the title-safe frame, falling to 0 as it reaches the safe edge (40 px ramp).
// Overlays (labels, chips) use it so a moving camera never cuts type at the frame edge: they fade out on the way.
export function edgeA(x0, y0, x1, y1, ramp = 40) { const b = screenBox(x0, y0, x1, y1), s = T.layout.margin * .5;
  const d = Math.min(b[0] - s, b[1] - s, W - s - b[2], H - s - b[3]); return Math.max(0, Math.min(1, d / ramp)); }
const quad = (x0, y0, x1, y1) => { const m = X.getTransform(); return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]].map(([x, y]) => [m.a * x + m.c * y + m.e, m.b * x + m.d * y + m.f]); };
export function qcPanel(id, x, y, w, h, o = {}) { if (!REC || QC_MUTE) return; const b = screenBox(x, y, x + w, y + h); REC.panels.push({ id, box: b, layer: o.layer || 'panel', allowText: !!o.allowText }); }

// ── colour helpers ──
export function hexRgb(h) { h = h.replace('#', ''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); }
export function rgba(h, a) { const [r, g, b] = hexRgb(h); return `rgba(${r},${g},${b},${a})`; }
export function lum(h) { const c = hexRgb(h).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }); return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]; }
export const contrast = (a, b) => { const la = lum(a), lb = lum(b); return (Math.max(la, lb) + .05) / (Math.min(la, lb) + .05); };

// ── text ──
const FAM = () => ({ display: T.type.display, label: T.type.label, mono: T.type.mono, type: T.type.typewriter, band: T.type.band });
export function font(o = {}) { const f = FAM()[o.f || 'label'] || o.f; return `${o.it ? 'italic ' : ''}${o.w || 500} ${o.s || 24}px "${f}"`; }
export function tw(s, o = {}) { X.save(); X.font = font(o); X.letterSpacing = (o.ls || 0) + 'px'; const w = X.measureText(s).width; X.restore(); return w; }
// txt(): draws one line. o: f (role), s (px), w (weight), c (colour), al, ls, a (alpha), id (register for readcheck), bg (surface colour for contrast QC),
// pass (not meant to be read in full), maxW (QC flags overflow), shadow (soft drop shadow for type over pictures)
export function txt(s, x, y, o = {}) {
  X.save(); X.font = font(o); X.fillStyle = o.c || T.color.text; X.globalAlpha *= (o.a ?? 1); X.textAlign = o.al || 'left'; X.textBaseline = 'alphabetic'; X.letterSpacing = (o.ls || 0) + 'px';
  if (o.shadow) { X.shadowColor = 'rgba(0,0,0,0.75)'; X.shadowBlur = o.shadow; }
  if (o.edge) { const w0 = X.measureText(s).width, sz = o.s || 24, x0 = o.al === 'right' ? x - w0 : o.al === 'center' ? x - w0 / 2 : x; X.globalAlpha *= edgeA(x0, y - sz * .82, x0 + w0, y + sz * .24); }
  if (X.globalAlpha > 0.003) X.fillText(s, x, y);
  const w = X.measureText(s).width; const ga = X.globalAlpha; X.restore();
  if (REC && !QC_MUTE && o.id && ga > 0.5) {
    const sz = o.s || 24, x0 = o.al === 'right' ? x - w : o.al === 'center' ? x - w / 2 : x;
    const b = screenBox(x0, y - sz * .82, x0 + w, y + sz * .24);
    REC.texts.push({ id: o.id, text: s, x0: b[0], y0: b[1], x1: b[2], y1: b[3], q: quad(x0, y - sz * .82, x0 + w, y + sz * .24), px: sz * scaleOf(), c: o.c || T.color.text, bg: o.bg || null, pass: !!o.pass, maxW: o.maxW ? o.maxW * scaleOf() : null, w: w * scaleOf() });
  }
  return w;
}
export function wrap(s, maxW, o) { const out = []; let line = ''; for (const tk of s.split(/(?<= )/)) { if (tw(line + tk, o) > maxW && line) { out.push(line.trimEnd()); line = tk.trimStart(); } else line += tk; } if (line) out.push(line.trimEnd()); return out; }
export function para(s, x, y, maxW, lh, o) { const L = wrap(s, maxW, o); L.forEach((l, i) => txt(l, x, y + i * lh, { ...o, id: o.id ? o.id + ':' + i : null })); return L.length; }

// ── lines & shapes ──
export function line(x0, y0, x1, y1, c, w = 1, dash) { X.save(); X.strokeStyle = c || T.color.hair; X.lineWidth = w; X.lineCap = 'round'; if (dash) X.setLineDash(dash); X.beginPath(); X.moveTo(x0, y0); X.lineTo(x1, y1); X.stroke(); X.restore(); }
export function rect(x, y, w, h, c, lw = 1, dash) { X.save(); X.strokeStyle = c || T.color.hair; X.lineWidth = lw; if (dash) X.setLineDash(dash); X.strokeRect(x + .5, y + .5, w - 1, h - 1); X.restore(); }
export function fill(x, y, w, h, c) { X.fillStyle = c; X.fillRect(x, y, w, h); }
export function poly(pts, k = 1) { // partial polyline by arc length (0..1) – leaders, routes, threads
  if (pts.length < 2) return; let L = 0; const d = []; for (let i = 1; i < pts.length; i++) { const l = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); d.push(l); L += l; }
  let rem = L * clamp(k); X.beginPath(); X.moveTo(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length && rem > 0; i++) { const f = Math.min(1, rem / d[i - 1]); X.lineTo(lerp(pts[i - 1][0], pts[i][0], f), lerp(pts[i - 1][1], pts[i][1], f)); rem -= d[i - 1]; }
  return L;
}
// red ring drawn clockwise (evidence circle). k: 0..1 progress. Ellipse allowed (rx, ry).
// the red evidence ring, as a felt marker draws it: one confident stroke, clockwise from about eleven o'clock, a slight hand tilt,
// a barely-there wobble, the pen pressing in and lifting out (tapered ends), and a short overlap that tucks just inside the start
// so the two ends never sit on top of each other. Deterministic (the wobble is seeded by the ring's position), drawn on over k 0→1.
export function ring(cx, cy, rx, ry, k, o = {}) { if (k <= 0) return; const e = eo(clamp(k)), w = o.w || 3, rot = o.rot ?? -.045;
  const a0 = -Math.PI / 2 - .62, sweep = Math.PI * 2 * 1.075, n = Math.max(56, Math.round((rx + ry) * .45)), m = Math.max(2, Math.round(n * e));
  const sd = (Math.round(cx * 7 + cy * 13) % 997) * .37, cr = Math.cos(rot), sr = Math.sin(rot);
  const pt = f => { const a = a0 + sweep * f, wob = 1 + .011 * Math.sin(a * 2 + sd) + .006 * Math.sin(a * 3 + sd * 1.7), tuck = 1 - .03 * clamp((f - .93) / .07);
    const x = Math.cos(a) * rx * wob * tuck, y = Math.sin(a) * ry * wob * tuck; return [cx + x * cr - y * sr, cy + x * sr + y * cr]; };
  const width = f => w * (.42 + .58 * Math.min(1, f / .07, (1 - f) / .09 + .25));
  X.save(); X.strokeStyle = o.c || T.color.red; X.lineCap = 'round'; X.lineJoin = 'round'; X.globalAlpha *= o.a ?? 1;
  let q = pt(0); for (let i = 1; i <= m; i++) { const p2 = pt(i / m * e);
    X.lineWidth = o.flat ? w : width((i - .5) / m * e); X.beginPath(); X.moveTo(q[0], q[1]); X.lineTo(p2[0], p2[1]); X.stroke(); q = p2; }
  X.restore(); }
// red ring around a whole box (x0,y0)-(x1,y1): the tightest hand-drawn ellipse that clears every corner of the box by `pad`
// (and the hand tilt), so the ring encloses all the words and the marker it marks, snugly, never cutting through a letter
export function ringBox(x0, y0, x1, y1, k, o = {}) { const pad = o.pad ?? 12, hw = (x1 - x0) / 2 + pad, hh = (y1 - y0) / 2 + pad * .8, rot = o.rot ?? -.045;
  let ry = Math.max(hh * 1.36, hh + 10), rx = Math.max(hw / Math.sqrt(1 - (hh / ry) ** 2), ry * .9);
  // exact clearance: every padded corner, seen in the tilted ellipse's own frame, must stay inside the narrowest the pen gets there
  // (wobble everywhere; the tuck of the closing overlap only at the upper left, where the stroke starts and ends)
  let sc = 1; for (const [cx_, cy_] of [[-hw, -hh], [hw, -hh], [hw, hh], [-hw, hh]]) { const c = Math.cos(-rot), s_ = Math.sin(-rot), x = cx_ * c - cy_ * s_, y = cx_ * s_ + cy_ * c;
    const v = Math.sqrt((x / rx) ** 2 + (y / ry) ** 2), lim = 1 - .017 - (cx_ < 0 && cy_ < 0 ? .03 : 0); sc = Math.max(sc, v / lim); }
  rx *= sc; ry *= sc; ring((x0 + x1) / 2, (y0 + y1) / 2, rx, ry, k, { ...o, rot }); return { cx: (x0 + x1) / 2, cy: (y0 + y1) / 2, rx, ry }; }
// leader + label: from a point to an elbow, then a caption plate (paper text on charcoal, or ink on paper)
export function leader(px, py, ex, ey, k, label, o = {}) {
  if (k <= 0) return; X.save(); X.strokeStyle = o.c || T.color.red; X.lineWidth = o.lw || 2; X.globalAlpha *= o.a ?? 1;
  const kk = eo(clamp(k / .6)); poly([[px, py], [ex, ey], [ex + (o.side || 1) * 26, ey]], kk); X.stroke(); X.restore();
  const ka = seg(k, .55, .85); if (ka <= 0 || !label) return;
  const side = o.side || 1, s = o.s || 26, tx = ex + side * 36;
  const w = tw(label, { s, w: 600, f: 'label' }); const bx = side > 0 ? tx - 12 : tx - w - 12;
  X.save(); X.globalAlpha *= ka * (o.a ?? 1); fill(bx, ey - s * .95, w + 24, s * 1.5, rgba(T.color.black, .86)); X.restore();
  txt(label, tx, ey + s * .28, { s, w: 600, f: 'label', al: side > 0 ? 'left' : 'right', a: ka * (o.a ?? 1), id: o.id, bg: T.color.black });
  if (o.sub) txt(o.sub, tx, ey + s * 1.35, { s: 16, f: 'mono', c: T.color.text2, al: side > 0 ? 'left' : 'right', a: ka * (o.a ?? 1), id: o.id ? o.id + '.s' : null, bg: T.color.black, shadow: 8 });
}
// source tag: small chip + "TYPE · SOURCE" in mono. status 'authentic' (paper chip), 'illustrative'/'reconstruction' (dashed yellow chip + word)
export function tag(s, x, y, o = {}) {
  const st = o.status || 'authentic'; const chip = st === 'authentic' ? T.color.paper : st === 'modern' ? T.color.text2 : T.color.yellow;
  const label = st === 'illustrative' ? s + ' · ILLUSTRATIVE' : st === 'reconstruction' ? s + ' · RECONSTRUCTION' : s;
  X.save(); X.globalAlpha *= o.a ?? 1;
  // backing plate: the tag must stay legible over newsprint or a photograph, so it always sits on a soft black slip
  if (o.plate !== false) { const w = tw(label.toUpperCase(), { s: o.s || T.type.sizes.tag, f: 'mono', w: 500, ls: 1.2 }); X.save(); X.globalAlpha *= .78; X.beginPath(); X.roundRect(x - 10, y - 19, w + 37, 28, 3); X.fillStyle = T.color.black; X.fill(); X.restore(); }
  if (st === 'authentic' || st === 'modern') fill(x, y - 12, 7, 14, chip); else rect(x, y - 12, 7, 14, chip, 1.5);
  X.restore();
  return txt(label.toUpperCase(), x + 17, y, { s: o.s || T.type.sizes.tag, f: 'mono', w: 500, ls: 1.2, c: o.c || T.color.text2, a: o.a ?? 1, id: o.id, bg: o.bg || T.color.black, pass: o.pass });
}

// ── images ──
// img(): draw a source rectangle of an asset into a destination rectangle. Guards: aspect must match (no stretched photographs),
// and the on-screen scale per *source* pixel is logged for QC (the max allowed is per asset kind, tokens.qc.max_upscale).
export function img(id, sx, sy, sw, sh, dx, dy, dw, dh, o = {}) {
  const im = IMG[id]; if (!im) { fill(dx, dy, dw, dh, '#300'); return; }
  X.save(); X.globalAlpha *= o.a ?? 1; if (o.filter) X.filter = o.filter;
  X.drawImage(im, sx, sy, sw, sh, dx, dy, dw, dh); X.restore();
  if (REC && !QC_MUTE && (o.a ?? 1) * X.globalAlpha > 0.2) {
    const m = META[id] || {}; const s = scaleOf(); const per = m.src_per_px || 1;
    REC.images.push({ id, box: screenBox(dx, dy, dx + dw, dy + dh), aspectErr: Math.abs((sw / sh) / (dw / dh) - 1), upscale: (dw * s) / (sw * per), max: m.max_scale || 1.6, status: m.status, tagged: !!o.tagged || !!o.decor, decor: !!o.decor, recap: !!o.recap });
  }
}
// cover(): fill a box without stretching (focus fx, fy in 0..1, extra zoom z ≥ 1). Returns source→screen mapping for marks.
export function cover(id, x, y, w, h, o = {}) {
  const im = IMG[id]; if (!im) return (px, py) => [x, y];
  const iw = im.width, ih = im.height, z = o.z || 1; let sw = iw, sh = iw * h / w; if (sh > ih) { sh = ih; sw = ih * w / h; } sw /= z; sh /= z;
  const sx = clamp((iw - sw) * (o.fx ?? .5), 0, iw - sw), sy = clamp((ih - sh) * (o.fy ?? .5), 0, ih - sh);
  img(id, sx, sy, sw, sh, x, y, w, h, o); const k = w / sw;
  return (px, py) => [x + (px - sx) * k, y + (py - sy) * k];
}
// contain(): whole image inside a box, centred; returns {x,y,w,h,map}
export function contain(id, x, y, w, h, o = {}) {
  const im = IMG[id]; if (!im) return { x, y, w, h, map: () => [x, y] };
  const k = Math.min(w / im.width, h / im.height), dw = im.width * k, dh = im.height * k, dx = x + (w - dw) * (o.ax ?? .5), dy = y + (h - dh) * (o.ay ?? .5);
  img(id, 0, 0, im.width, im.height, dx, dy, dw, dh, o); return { x: dx, y: dy, w: dw, h: dh, k, map: (px, py) => [dx + px * k, dy + py * k] };
}

// ── materials: grain, paper, lift shadow, light pool, vignette ──
let GRAIN = [], PAPER = null, FIBRE = null;
export function buildMaterials() {
  GRAIN = []; for (let g = 0; g < T.grain.tiles; g++) { const c = document.createElement('canvas'); c.width = c.height = 256; const gx = c.getContext('2d'); const d = gx.createImageData(256, 256); const r = rnd(g * 131 + 17);
    for (let i = 0; i < d.data.length; i += 4) { const v = 128 + (r() + r() + r() - 1.5) * 118; d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 255; } gx.putImageData(d, 0, 0); GRAIN.push(c); }
  // paper fibre tile (multiplied over paper surfaces): low-frequency mottling + fine fibres
  PAPER = document.createElement('canvas'); PAPER.width = PAPER.height = 512; const p = PAPER.getContext('2d'); const r = rnd(4242);
  p.fillStyle = '#fff'; p.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 240; i++) { const x = r() * 512, y = r() * 512, rr = 20 + r() * 90; const g = p.createRadialGradient(x, y, 0, x, y, rr); const a = .025 + r() * .035; g.addColorStop(0, `rgba(120,100,70,${a})`); g.addColorStop(1, 'rgba(120,100,70,0)'); p.fillStyle = g; p.fillRect(x - rr, y - rr, rr * 2, rr * 2); }
  p.strokeStyle = 'rgba(90,75,55,0.06)'; p.lineWidth = .6; for (let i = 0; i < 900; i++) { const x = r() * 512, y = r() * 512, a = r() * Math.PI, l = 3 + r() * 12; p.beginPath(); p.moveTo(x, y); p.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); p.stroke(); }
}
export function grain(x, y, w, h, amt) { if (!GRAIN.length || amt <= 0) return; X.save(); X.beginPath(); X.rect(x, y, w, h); X.clip(); X.globalCompositeOperation = 'overlay'; X.globalAlpha *= amt;
  const g = GRAIN[FR % GRAIN.length], ox = (FR * 37) % 256, oy = (FR * 91) % 256; for (let gy = y - oy; gy < y + h; gy += 256) for (let gx = x - ox; gx < x + w; gx += 256) X.drawImage(g, gx, gy); X.restore(); }
export function paperTex(x, y, w, h, a = 1) { X.save(); X.beginPath(); X.rect(x, y, w, h); X.clip(); X.globalCompositeOperation = 'multiply'; X.globalAlpha *= a; for (let gy = y; gy < y + h; gy += 512) for (let gx = x; gx < x + w; gx += 512) X.drawImage(PAPER, gx, gy); X.restore(); }
// lift shadow: an object lying on a surface at height `elev` (0..1) under a key light from the upper left. Soft, offset down-right, never a hard glow.
export function liftShadow(x, y, w, h, elev = .15, a = 1) {
  const [lx, ly] = T.light.key_dir; const off = 6 + elev * 60, blur = 10 + elev * 70;
  X.save(); X.globalAlpha *= a; X.shadowColor = T.light.shadow_rgba; X.shadowBlur = blur; X.shadowOffsetX = -lx * off; X.shadowOffsetY = -ly * off; X.fillStyle = '#000'; X.fillRect(x, y, w, h); X.restore();
  X.save(); X.globalAlpha *= a * .5; X.shadowColor = 'rgba(0,0,0,0.55)'; X.shadowBlur = 3; X.shadowOffsetX = -lx * 1.5; X.shadowOffsetY = -ly * 1.5; X.fillStyle = '#000'; X.fillRect(x, y, w, h); X.restore();   // contact shadow
}
// a desk under a single warm key light: charcoal surface, pool of light, faint wood-free texture (no props)
export function desk(cx = W * .42, cy = H * .38, r = 1250, a = 1) {
  X.save(); X.setTransform(1, 0, 0, 1, 0, 0); fill(0, 0, W, H, T.color.desk); X.restore(); X.save(); X.globalAlpha *= a;
  const g = X.createRadialGradient(cx, cy, 0, cx, cy, r); g.addColorStop(0, T.light.pool); g.addColorStop(.55, 'rgba(232,223,202,0.025)'); g.addColorStop(1, 'rgba(0,0,0,0)'); X.fillStyle = g; X.fillRect(cx - r, cy - r, r * 2, r * 2); X.restore();
  X.save(); X.setTransform(1, 0, 0, 1, 0, 0); grain(0, 0, W, H, .05); X.restore();
}
export function ground(c) { fill(0, 0, W, H, c || T.color.black); }
export function vignette(a = T.light.vignette) { const g = X.createRadialGradient(W / 2, H * .46, H * .35, W / 2, H / 2, W * .72); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, `rgba(0,0,0,${a})`); X.save(); X.fillStyle = g; X.fillRect(0, 0, W, H); X.restore(); }
// flash: a white pop capped by tokens (a full white frame reads as a dropped frame)
export function flash(k, x = 0, y = 0, w = W, h = H) { if (k <= 0) return; X.save(); X.globalAlpha = Math.min(T.motion.flash_cap, k); fill(x, y, w, h, '#fff'); X.restore(); }
// highlight wipe over a document line (multiply). colour: yellow for document highlighting, red only for the decisive contradiction.
export function highlight(x, y, w, h, k, c) { if (k <= 0) return; X.save(); X.globalCompositeOperation = 'multiply'; X.fillStyle = c || rgba(T.color.yellow, .78);
  const ww = w * eo(clamp(k)); X.beginPath(); X.moveTo(x, y + 2); X.lineTo(x + ww, y); X.lineTo(x + ww, y + h - 1); X.lineTo(x, y + h); X.closePath(); X.fill(); X.restore(); }
// photo plate: graded asset, grain, thin frame. Used for every photograph on a dark ground.
export function plate(id, x, y, w, h, o = {}) {
  X.save(); X.globalAlpha *= o.a ?? 1;
  if (o.shadow !== false) liftShadow(x, y, w, h, o.elev ?? .08, .9);
  const mp = cover(id, x, y, w, h, { fx: o.fx, fy: o.fy, z: o.z, tagged: o.tagged });
  grain(x, y, w, h, o.grain ?? T.grain.photo);
  if (o.border !== false) rect(x, y, w, h, o.borderC || rgba(T.color.paper, .18), 1);
  X.restore(); qcPanel(o.qid || id, x, y, w, h, { layer: 'image' });
  return mp;
}
// paper object (document/newspaper/print) lying on the desk: shadow, the scan, fibre, grain. Returns the mapping source px → local.
export function paperObj(id, x, y, w, o = {}) {
  const im = IMG[id]; if (!im) return null; const sx = o.sx || 0, sy = o.sy || 0, sw = o.sw || im.width, sh = o.sh || im.height; const h = w * sh / sw;
  X.save(); X.globalAlpha *= o.a ?? 1; X.translate(x, y); if (o.rot) X.rotate(o.rot);
  liftShadow(0, 0, w, h, o.elev ?? .05, 1);
  img(id, sx, sy, sw, sh, 0, 0, w, h, { tagged: o.tagged, recap: o.recap }); paperTex(0, 0, w, h, .55); grain(0, 0, w, h, T.grain.paper);
  if (o.edge !== false) { const g = X.createLinearGradient(0, 0, w, h); g.addColorStop(0, 'rgba(255,250,235,0.05)'); g.addColorStop(1, 'rgba(0,0,0,0.10)'); X.fillStyle = g; X.fillRect(0, 0, w, h); }
  X.restore(); qcPanel(o.qid || id, x, y, w, h, { layer: 'paper', allowText: true });
  const k = w / sw; return { w, h, k, map: (px, py) => [(px - sx) * k, (py - sy) * k] };
}

// ── assets ──
function load(src) { return new Promise(r => { const i = new Image(); i.onload = () => r(i); i.onerror = () => { console.warn('missing', src); r(null); }; i.src = src; }); }
export async function boot(canvas) {
  MAIN = canvas.getContext('2d'); X = MAIN; W = canvas.width; H = canvas.height;
  T = await (await fetch('engine/tokens.json')).json();
  // ?tokens=<name> merges engine/tokens.<name>.json over the tokens (comparison frames only, e.g. tokens=base)
  const ov = new URLSearchParams(location.search).get('tokens');
  if (ov && /^[a-z0-9-]+$/.test(ov)) { const o = await (await fetch(`engine/tokens.${ov}.json`)).json(); for (const [k, v] of Object.entries(o)) if (!k.startsWith('_')) T[k] = typeof v === 'object' && !Array.isArray(v) ? { ...T[k], ...v } : v; }
  const man = await (await fetch('assets/manifest.json')).json();
  const L = [];
  for (const [k, m] of Object.entries(man)) { META[k] = m; L.push(load(m.file).then(i => IMG[k] = i)); }
  const fams = [`500 20px "${T.type.display}"`, `italic 400 20px "${T.type.display}"`, `600 20px "${T.type.display}"`, `500 20px "${T.type.label}"`, `600 20px "${T.type.label}"`, `400 20px "${T.type.mono}"`, `500 20px "${T.type.mono}"`, `400 20px "${T.type.typewriter}"`, `700 20px "${T.type.typewriter}"`, `700 20px "${T.type.band}"`];
  for (const f of fams) L.push(document.fonts.load(f));
  await Promise.all(L); buildMaterials();
}
export async function loadJSON(k, url) { DATA[k] = await (await fetch(url)).json(); return DATA[k]; }
