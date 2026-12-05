// engine/scenes/cinematic-opening-montage.mjs
// A calm-documentary opening sequence: cross-dissolves through a handful of archival clips/
// photos, each held at least motion.holdMinSeconds (never an MTV-style fast cut), finishing on
// the film's title card settling in over the final still frame.
//
// params:
//   clips      [{ videoPath? or imagePath?, holdSeconds? }] (required, >=1) — each item is either
//              a still image or a video; holdSeconds defaults to the shared motion.holdMinSeconds
//              floor if omitted or given smaller than that floor.
//   title      film title text (required)
//   subtitle   optional smaller line under the title
//   duration   total seconds (required) — clip holds + dissolves are rescaled to fit exactly
import { pathToFileURL } from 'url';
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';
import { motion } from '../style/tokens.mjs';

export function buildPage(params = {}) {
  const { clips = [], title = '', subtitle = '', duration = 12 } = params;
  if (!clips.length) throw new Error('cinematic-opening-montage: params.clips must have at least one entry');

  const HOLD_FLOOR = motion.holdMinSeconds;
  const DISSOLVE = motion.dissolveSeconds;

  // Resolve each clip's media kind + absolute file:// URL up front (build time, in Node).
  const resolved = clips.map((c, i) => {
    const isVideo = !!c.videoPath;
    const srcPath = c.videoPath || c.imagePath;
    if (!srcPath) throw new Error(`cinematic-opening-montage: clips[${i}] needs videoPath or imagePath`);
    return {
      kind: isVideo ? 'video' : 'image',
      url: pathToFileURL(srcPath).href,
      hold: Math.max(HOLD_FLOOR, Number(c.holdSeconds) || HOLD_FLOOR),
    };
  });

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
const TITLE = ${JSON.stringify(title)};
const SUBTITLE = ${JSON.stringify(subtitle)};
const CLIPS = ${JSON.stringify(resolved)};
const DISSOLVE = ${JSON.stringify(DISSOLVE)};
const TOTAL_REQUESTED = ${JSON.stringify(duration)};

// Rescale clip holds proportionally so (holds + dissolves between them) sums to TOTAL_REQUESTED.
const n = CLIPS.length;
const dissolveTotal = Math.max(0, n - 1) * DISSOLVE;
const holdSumRequested = CLIPS.reduce((s, c) => s + c.hold, 0);
const availableForHolds = Math.max(holdSumRequested * 0.4, TOTAL_REQUESTED - dissolveTotal);
const scale = holdSumRequested > 0 ? availableForHolds / holdSumRequested : 1;
CLIPS.forEach(c => { c.hold = c.hold * scale; });

// Build a timeline of [start, end] "fully visible" windows per clip, with DISSOLVE-second
// cross-fade overlaps between consecutive clips.
let cursor = 0;
CLIPS.forEach((c, i) => {
  c.start = cursor;
  c.end = cursor + c.hold;
  cursor = c.end + (i < n - 1 ? DISSOLVE : 0);
});
window.DUR = TOTAL_REQUESTED;

// Load all media up front.
async function loadClip(c) {
  if (c.kind === 'image') {
    c.media = await loadImage(c.url);
    c.mw = c.media.naturalWidth; c.mh = c.media.naturalHeight;
  } else {
    const v = document.createElement('video');
    v.src = c.url; v.muted = true; v.playsInline = true; v.preload = 'auto';
    document.body.appendChild(v);
    await waitVideoReady(v);
    c.media = v; c.mw = v.videoWidth; c.mh = v.videoHeight; c.vdur = v.duration || c.hold;
  }
}
await Promise.all(CLIPS.map(loadClip));

// slow, restrained push-in per clip (per motion.pushInSpeed, applied over each clip's own hold)
function clipZoom(c, tLocal) {
  return 1 + Math.min(0.08, ${JSON.stringify(motion.pushInSpeed)} * Math.max(0, tLocal));
}

async function drawClip(c, t, alpha) {
  if (alpha <= 0) return;
  const tLocal = clamp(t - c.start, 0, c.hold);
  if (c.kind === 'video') {
    const vt = clamp(tLocal, 0, Math.max(0, (c.vdur || c.hold) - 1 / 60));
    await seekVideo(c.media, vt);
  }
  ctx.save();
  ctx.globalAlpha = alpha;
  coverFit(ctx, c.media, c.mw, c.mh, 0, 0, W, H, 0.5, 0.5, clipZoom(c, tLocal));
  ctx.restore();
}

window.render = async function render(t) {
  ctx.fillStyle = COLORS.steelBlack;
  ctx.fillRect(0, 0, W, H);

  // find which clip(s) are visible at t (at most two, during a dissolve overlap)
  for (let i = 0; i < CLIPS.length; i++) {
    const c = CLIPS[i];
    const next = CLIPS[i + 1];
    let alpha = 0;
    if (t >= c.start && t <= c.end) alpha = 1;
    else if (next && t > c.end && t < next.start) {
      // in the dissolve window between c and next: c fades out
      alpha = 1 - clamp((t - c.end) / Math.max(DISSOLVE, 1e-6), 0, 1);
    } else if (i > 0 && t >= CLIPS[i - 1].end && t < c.start) {
      // c fading in during previous dissolve window
      alpha = clamp((t - CLIPS[i - 1].end) / Math.max(DISSOLVE, 1e-6), 0, 1);
    }
    if (alpha > 0) await drawClip(c, t, alpha);
  }

  drawVignette(ctx, ${JSON.stringify(motion.vignetteStrength + 0.1)});
  drawGrain(ctx, t, ${JSON.stringify(motion.grainOpacity)});

  // title card settles in near the end, over the final held frame
  const lastStart = CLIPS[CLIPS.length - 1].start;
  const titleT0 = Math.max(lastStart + 0.4, window.DUR - 3.2);
  const p = easeOut(seg(t, titleT0, titleT0 + 0.9));
  if (p > 0) {
    ctx.save();
    ctx.fillStyle = 'rgba(16,24,32,' + (0.5 * p) + ')';
    ctx.fillRect(0, 0, W, H);
    ctx.globalAlpha = p;
    ctx.textAlign = 'center';
    ctx.fillStyle = COLORS.historicalIvory;
    fitFontSize(ctx, TITLE, W - 240, 118, FONTS.title);
    ctx.fillText(TITLE, W / 2, H / 2 + (1 - p) * 20);
    if (SUBTITLE) {
      ctx.font = '500 32px ' + FONTS.mono;
      ctx.fillStyle = COLORS.warmCopper;
      ctx.fillText(SUBTITLE.toUpperCase(), W / 2, H / 2 + 60);
    }
    ctx.restore();
  }
};

window.TEXTS = function TEXTS(t) {
  const lastStart = CLIPS[CLIPS.length - 1].start;
  const titleT0 = Math.max(lastStart + 0.4, window.DUR - 3.2);
  if (t < titleT0 + 0.9) return [];
  const out = [{ id: 'title', text: TITLE, x0: 0, y0: H / 2 - 60, x1: W, y1: H / 2 + 40 }];
  if (SUBTITLE) out.push({ id: 'subtitle', text: SUBTITLE, x0: 0, y0: H / 2 + 40, x1: W, y1: H / 2 + 90 });
  return out;
};

window.READY = true;
`;

  return pageTemplate({ title: 'cinematic-opening-montage', bodyScript });
}
