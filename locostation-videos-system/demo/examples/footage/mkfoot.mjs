// Footage lab: writes film.json from the test scenes below; each scene's length comes from its real frames (+ the freeze hold).
import fs from 'node:fs';
const root = new URL('../', import.meta.url), clip = c => JSON.parse(fs.readFileSync(new URL(`assets/clips/${c}/clip.json`, root)));
const len = p => { const C = clip(p.clip); let n = 0; p.shots.forEach((s, i) => { const m = C.shots[s.shot]; let n0 = Math.max(1, Math.round((s.a ?? 0) * C.fps) + 1), n1 = Math.min(m.n, s.b != null ? Math.round(s.b * C.fps) : m.n);
  if (i === p.shots.length - 1 && p.freeze?.frame) n1 = Math.min(n1, p.freeze.frame); n += n1 - n0 + 1; }); return n / C.fps + (p.freeze ? p.freeze.hold : 0) + (p.tail ?? 0); };

const S = [
  { id: 'eichmann', p: { clip: 'eichmann', mode: 'full', slug: 'JERUSALEM · APRIL 1961',
      shots: [{ shot: 'exterior', z: [1, 1.03] }, { shot: 'court', z: [1, 1.03] }, { shot: 'booth', z: [1.02, 1.06], fy: .4 }, { shot: 'stands', z: [1, 1.025], fy: .3 }],
      freeze: { frame: 150, hold: 4.6, name: 'Adolf Eichmann', role: 'On trial · Beit Ha’am, Jerusalem' } } },
  { id: 'hoover', trans: { type: 'dissolve', dur: .6 }, p: { clip: 'hoover', mode: 'full', slug: 'WASHINGTON, D.C. · 1937',
      shots: [{ shot: 'speaks', z: [1, 1.04], fy: .3 }],
      freeze: { frame: 140, hold: 4.2, name: 'J. Edgar Hoover', role: 'Director, FBI', side: 'right' } } },
  { id: 'quantico', trans: { type: 'dissolve', dur: .6 }, p: { clip: 'hoover', mode: 'print', slug: 'QUANTICO, VA. · 1937', caption: 'Firearms training at Quantico, Va., 1937',
      shots: [{ shot: 'range' }, { shot: 'pistol' }, { shot: 'line' }], tail: .5 } },
  { id: 'hauptmann', trans: { type: 'dissolve', dur: .6 }, p: { clip: 'hauptmann', mode: 'gate', slug: 'FLEMINGTON, N.J. · JANUARY 1935', slugAt: 5.4,
      shots: [{ shot: 'card' }, { shot: 'stand', z: [1, 1.035], fy: .35 }], tail: .3 } },
];
let t = 0; const scenes = S.map(s => { const d = len(s.p); const sc = { id: s.id, type: 'footage', t0: +t.toFixed(3), t1: +(t + d).toFixed(3), ...(s.trans ? { trans: s.trans } : {}), p: s.p }; t += d; return sc; });
fs.writeFileSync(new URL('film.json', root), JSON.stringify({ title: 'Footage lab · Rasheed History', fps: 24, dur: +t.toFixed(3), grain: .03, fade_in: .3, fade_out: .8, scenes }, null, 1));
console.log(scenes.map(s => `${s.id} ${s.t0}–${s.t1}`).join('\n'), '\ntotal', t.toFixed(2));
