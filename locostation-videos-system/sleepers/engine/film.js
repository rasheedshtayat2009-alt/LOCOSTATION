// Rasheed History · film runner
// Reads film.json (the story: produced by tools/timeline.py from edit.json + the narration timings) and plays its scenes.
// A scene is {id, type, t0, t1, cam, trans, p}. The type names a module in engine/scenes/; p is that module's data (all times local to the scene).
// Transitions overlap the cut point (B.t0 ± dur/2): both scenes are drawn into offscreen buffers and composited by transitions.js.
// The page contract for the library's render tools: window.READY, window.render(t), window.DUR, window.EV, window.TEXTS(t), plus window.QC(t).
import * as C from './core.js';
import { TRANS } from './transitions.js';
import { preset, reset } from './camera.js';
import { SCENES } from './scenes/index.js';

let FILM = null, BUF = [];
const mk = () => { const c = document.createElement('canvas'); c.width = C.W; c.height = C.H; return { c, x: c.getContext('2d') }; };

export async function start(canvas) {
  await C.boot(canvas);
  FILM = await C.loadJSON('film', 'film.json'); C.setOpts(FILM);
  for (const sc of FILM.scenes) {
    const mod = SCENES[sc.type]; if (!mod) throw new Error(`scene ${sc.id}: unknown type "${sc.type}"`);
    sc.dur = sc.t1 - sc.t0; sc.p = sc.p || {}; sc.mod = mod;
    if (mod.load) await mod.load(sc);
    sc.camera = mod.camera ? mod.camera(sc) : preset(sc.cam || {}, sc.dur);
  }
  BUF = [mk(), mk()];
  window.DUR = FILM.dur;
  window.EV = collectEvents();
  window.render = render; window.TEXTS = texts; window.QC = qc;   // render/TEXTS/QC are async: a scene may first load what it draws (footage frames)
  window.READY = true;
}

function collectEvents() {
  const ev = [];
  for (const sc of FILM.scenes) {
    if (sc.trans && sc.trans.type !== 'cut') ev.push({ t: +(sc.t0 - (sc.trans.dur || 0) / 2).toFixed(3), k: 'trans:' + sc.trans.type, scene: sc.id });
    for (const e of (sc.mod.events ? sc.mod.events(sc) : [])) ev.push({ ...e, t: +(sc.t0 + e.t).toFixed(3), scene: sc.id });
  }
  for (const e of FILM.events || []) ev.push(e);
  return ev.sort((a, b) => a.t - b.t);
}

function drawScene(sc, t, ctx) {
  const prev = C.X; C.setCtx(ctx); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.filter = 'none'; ctx.globalCompositeOperation = 'source-over';
  C.ground(C.T.color.black);
  const u = t - sc.t0, cam = sc.camera.at(u);
  sc.mod.draw(u, sc, cam);
  reset(ctx); ctx.globalAlpha = 1;
  if (sc.p.vignette !== 0) C.vignette(sc.p.vignette ?? C.T.light.vignette);
  C.setCtx(prev);
}

// which scenes are on screen at t, and the transition progress if two are
function active(t) {
  const S = FILM.scenes;
  for (let i = 0; i < S.length; i++) {
    const B = S[i], d = (B.trans && B.trans.type !== 'cut') ? (B.trans.dur || .6) : 0;
    if (i > 0 && d > 0 && t >= B.t0 - d / 2 && t < B.t0 + d / 2) return { A: S[i - 1], B, k: (t - (B.t0 - d / 2)) / d, tr: B.trans };
  }
  for (let i = S.length - 1; i >= 0; i--) if (t >= S[i].t0) return { A: S[i] };
  return { A: S[0] };
}

// scenes that stream their pictures (footage) get the frame on screen decoded before the draw
async function prepare(t) {
  const a = active(t), L = a.B ? [a.A, a.B] : [a.A];
  await Promise.all(L.filter(sc => sc.mod.prepare).map(sc => sc.mod.prepare(sc, t - sc.t0)));
}
async function render(t) { t = Math.max(0, Math.min(t, FILM.dur - 1e-4)); await prepare(t); paint(t); }
function paint(t) {
  C.setFrame(t, FILM.fps); const X = C.MAIN; X.setTransform(1, 0, 0, 1, 0, 0); X.globalAlpha = 1;
  const a = active(t);
  if (!a.B) { drawScene(a.A, t, X); }
  else {
    drawScene(a.A, t, BUF[0].x); drawScene(a.B, t, BUF[1].x);
    C.setCtx(X); X.setTransform(1, 0, 0, 1, 0, 0); X.globalAlpha = 1;
    (TRANS[a.tr.type] || TRANS.dissolve)(BUF[0].c, BUF[1].c, C.clamp(a.k), a.tr);
  }
  C.setCtx(X); X.setTransform(1, 0, 0, 1, 0, 0);
  // the film-wide finish: one fine grain over everything, so cut-ins share a texture
  C.grain(0, 0, C.W, C.H, FILM.grain ?? .045);
  // fade in from black at the head, out at the tail
  const fi = 1 - C.clamp(t / (FILM.fade_in ?? .35)), fo = C.clamp((t - (FILM.dur - (FILM.fade_out ?? 1.2))) / (FILM.fade_out ?? 1.2));
  if (fi > 0 || fo > 0) { X.save(); X.globalAlpha = Math.max(fi, C.ess(fo)); C.fill(0, 0, C.W, C.H, '#000'); X.restore(); }
}

// QC capture: render with the registry on; text boxes behind a transition only count from the incoming scene once it dominates
async function capture(t) { t = Math.max(0, Math.min(t, FILM.dur - 1e-4)); await prepare(t); C.qcBegin(); paint(t); return C.qcEnd(); }
async function texts(t) { return (await capture(t)).texts.map(({ id, text, x0, y0, x1, y1, pass }) => ({ id, text, x0, y0, x1, y1, pass })); }
async function qc(t) { const r = await capture(t); const a = active(t); r.scene = a.B ? (a.k < .5 ? a.A.id : a.B.id) : a.A.id; r.transition = !!a.B; return r; }
export const film = () => FILM;
