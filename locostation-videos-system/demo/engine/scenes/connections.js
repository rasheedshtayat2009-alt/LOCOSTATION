// Evidence connections (and, with an end card, the final resolution): the case's material laid out on one large desk —
// prints and papers at world positions — joined by threads pinned at their tops. Paper threads for the ordinary links, one red
// thread for the decisive chain. The camera travels the desk by keys (world coordinates; z < 1 shows more desk than the frame).
// p: {nodes:[{id, asset, crop, kind:'print'|'paper', x, y, w, rot, at, label}], edges:[{a, b, at, red, label}], keys:[{t,x,y,z}],
//     end:{at, wordmark, line, sub}, statement:{lines, at}}
import { X, W, H, T, IMG, clamp, seg, lerp, eo, eoq, ess, rgba, fill, line, txt, tw, desk, paperObj, grain } from '../core.js';
import { Camera } from '../camera.js';
import { apply, reset, print, srcTag, rawCrop, statement, M } from './common.js';

function nodeBox(n) { const c = rawCrop(n.asset, n.crop), h = n.w * c.sh / c.sw; return { ...c, h, pin: [n.x, n.y - h / 2 - (n.kind === 'paper' ? 0 : n.w * .035) + 14] }; }
function thread(a, b, k, red) { const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2 + Math.hypot(b[0] - a[0], b[1] - a[1]) * .08;
  X.save(); X.strokeStyle = red ? T.color.red : rgba(T.color.paper, .72); X.lineWidth = red ? 3 : 2; X.lineCap = 'round'; X.shadowColor = 'rgba(0,0,0,0.6)'; X.shadowBlur = 8; X.shadowOffsetX = 5; X.shadowOffsetY = 8;
  X.beginPath(); const N = 30; for (let i = 0; i <= N * clamp(k); i++) { const t = i / N, x = (1 - t) * (1 - t) * a[0] + 2 * (1 - t) * t * mx + t * t * b[0], y = (1 - t) * (1 - t) * a[1] + 2 * (1 - t) * t * my + t * t * b[1]; i ? X.lineTo(x, y) : X.moveTo(x, y); } X.stroke(); X.restore(); }
function pin(p, red) { X.save(); X.shadowColor = 'rgba(0,0,0,0.6)'; X.shadowBlur = 6; X.shadowOffsetX = 3; X.shadowOffsetY = 5; X.beginPath(); X.arc(p[0], p[1], 9, 0, Math.PI * 2); X.fillStyle = red ? T.color.red : '#BDB49F'; X.fill(); X.restore();
  X.beginPath(); X.arc(p[0] - 3, p[1] - 3, 3, 0, Math.PI * 2); X.fillStyle = 'rgba(255,255,255,0.35)'; X.fill(); }

export default {
  camera(sc) { return new Camera(sc.p.keys, { drift: T.motion.drift * .3, seed: 9 }); },
  events(sc) { const p = sc.p, ev = []; for (const e of p.edges || []) ev.push({ t: e.at, k: e.red ? 'thread_red' : 'thread' }); if (p.end) ev.push({ t: p.end.at, k: 'end' }); return ev; },
  draw(u, sc, cam) {
    const p = sc.p, endK = p.end ? ess(seg(u, p.end.at, p.end.at + .8)) : 0;
    apply(cam, .6); desk(cam.x, cam.y - 200, 2200);
    apply(cam, 1);
    const B = {};
    for (const n of p.nodes) { const b = nodeBox(n); B[n.id] = b; const k = eo(seg(u, n.at ?? 0, (n.at ?? 0) + .7)); if (k <= 0) continue;
      if (n.kind === 'paper') { X.save(); X.globalAlpha = k; X.translate(n.x, n.y); X.rotate(n.rot ?? 0); paperObj(n.asset, -n.w / 2, -b.h / 2, n.w, { sx: b.sx, sy: b.sy, sw: b.sw, sh: b.sh, elev: .06, qid: sc.id + '.' + n.id, recap: true }); X.restore(); }
      else print(n.asset, n.x, n.y, n.w, { sx: b.sx, sy: b.sy, sw: b.sw, sh: b.sh, rot: n.rot ?? 0, a: k, elev: .08, qid: sc.id + '.' + n.id, recap: true });
      if (n.label) txt(n.label.toUpperCase(), n.x - n.w / 2, n.y + b.h / 2 + 44, { f: 'label', s: n.ls ?? 24, w: 600, ls: 3, edge: true, c: T.color.text, a: ess(seg(u, (n.at ?? 0) + .4, (n.at ?? 0) + 1)), id: sc.id + '.l.' + n.id, shadow: 8 }); }
    for (const e of p.edges || []) { const k = eo(seg(u, e.at, e.at + (e.dur ?? .9))); if (k <= 0 || !B[e.a] || !B[e.b]) continue; thread(B[e.a].pin, B[e.b].pin, k, e.red); }
    for (const n of p.nodes) if (B[n.id] && u >= (n.at ?? 0) + .3 && (p.edges || []).some(e => (e.a === n.id || e.b === n.id) && u >= e.at)) pin(B[n.id].pin, (p.edges || []).some(e => e.red && (e.a === n.id || e.b === n.id) && u >= e.at));
    reset();
    if (p.statement) statement(p.statement.lines, M(), H - M() - 40 - (p.statement.lines.length - 1) * 52, u, { at: p.statement.at, s: 42, id: sc.id + '.st', shadow: 18 });
    // end card: the desk dims, the channel's wordmark settles; small and quiet
    if (p.end && endK > 0) { X.save(); X.globalAlpha = endK * .86; fill(0, 0, W, H, T.color.black); X.restore();
      const e = p.end, k = eoq(seg(u, e.at + .15, e.at + .9));
      if (e.line) { X.save(); X.beginPath(); X.rect(0, H / 2 - 150, W, 90); X.clip(); txt(e.line, W / 2, H / 2 - 82 + (1 - k) * 40, { f: 'display', s: 46, w: 500, it: true, al: 'center', c: T.color.text, id: sc.id + '.endline' }); X.restore(); }
      line(W / 2 - 40 * k, H / 2 - 10, W / 2 + 40 * k, H / 2 - 10, T.color.red, 2);
      txt((e.wordmark || T.slug.toUpperCase()), W / 2, H / 2 + 52, { f: 'label', s: 30, w: 600, ls: 12, al: 'center', c: T.color.text, a: ess(seg(u, e.at + .45, e.at + 1.05)), id: sc.id + '.wm' });
      if (e.sub) txt(e.sub.toUpperCase(), W / 2, H / 2 + 96, { f: 'mono', s: 15, ls: 2, al: 'center', c: T.color.text2, a: ess(seg(u, e.at + .7, e.at + 1.3)), id: sc.id + '.endsub', pass: true }); }
  },
};
