// engine/scenes/archival-film-presentation.mjs
// Presents a piece of archival film as a *presented reel*, not as full-bleed in-scene footage
// (that's fullscreen-footage.mjs). The visual language here says "watch this archival reel":
// the picture sits inset inside a thin frame with a letterboxed, procedurally-drawn sprocket-edge
// treatment along both sides, plus a corner running-timestamp readout. The sprocket/frame-line
// marks are drawn shapes meant to evoke a projection presentation, not a texture claiming to BE
// real scanned film grain/edge-code (that would be dishonest about what's actually on screen).
//
// params:
//   videoPath    absolute local file path to the video (required)
//   duration     seconds to play (defaults to the video's own duration)
//   frameStyle   'projector' | 'plain' (default 'projector') — 'plain' drops the sprocket/timestamp
//                dressing and just shows the inset frame + letterbox
//   caption      optional technical label string (date/location), drawn as a lower-third
import { pathToFileURL } from 'url';
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const { videoPath, duration = null, frameStyle = 'projector', caption = '' } = params;
  if (!videoPath) throw new Error('archival-film-presentation: params.videoPath is required');
  const videoUrl = pathToFileURL(videoPath).href;

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
const CAPTION = ${JSON.stringify(caption)};
const FRAME_STYLE = ${JSON.stringify(frameStyle)};
const REQ_DUR = ${duration == null ? 'null' : JSON.stringify(duration)};

const video = document.createElement('video');
video.src = ${JSON.stringify(videoUrl)};
video.muted = true; video.playsInline = true; video.preload = 'auto';
document.body.appendChild(video);
await waitVideoReady(video);

window.DUR = REQ_DUR != null ? REQ_DUR : (video.duration || 1);

// Inset "presentation" frame: letterbox bars + a thin ivory border, well inside the full canvas,
// so this reads distinctly different from fullscreen-footage's edge-to-edge treatment.
const INSET_X = 150, INSET_Y_TOP = 150, INSET_Y_BOT = 150;
const FRAME_L = INSET_X, FRAME_T = INSET_Y_TOP, FRAME_R = W - INSET_X, FRAME_B = H - INSET_Y_BOT;

// Real digitized 16/35mm archival transfers very commonly carry a thin dark band baked into the
// extreme edge of the frame -- scanner/telecine gate or sprocket-area bleed, not scene content.
// Confirmed directly (not assumed) on this project's own steam_horizon_1936.mp4 source file by
// inspecting its raw decoded pixels: a solid ~8px black band on the left edge and ~7px on the
// bottom, present identically at every row/column sampled (proof it's baked-in content, not a
// clipping gap in our own render code). A small symmetric trim off all four source edges before
// the cover-fit crop removes this for any archival source, the same way a "clean aperture" crop
// removes scanner edge artifacts in broadcast post -- it is not hiding real picture content, only
// the few-pixel strip no real transfer uses for actual image.
const EDGE_TRIM = 0.015; // fraction of source width/height trimmed from each edge

function coverFitTrimmedSource(ctx, media, mw, mh, x, y, w, h, fx, fy, zoom, trimFrac) {
  const tx = mw * trimFrac, ty = mh * trimFrac;
  const sw = mw - 2 * tx, sh = mh - 2 * ty;
  const s = Math.max(w / sw, h / sh) * zoom, dw = sw * s, dh = sh * s;
  const ox = clamp(x + w / 2 - fx * dw, x + w - dw, x);
  const oy = clamp(y + h / 2 - fy * dh, y + h - dh, y);
  ctx.drawImage(media, tx, ty, sw, sh, ox, oy, dw, dh);
}

function drawSprocketColumn(x, t) {
  // a column of procedurally-drawn rounded rectangles, evenly spaced, slowly scrolling: reads as
  // a projector's sprocket holes/edge dressing. Explicitly a drawn graphic element, not a texture.
  const holeW = 20, holeH = 30, gap = 46, trackW = 56;
  const scroll = (t * 70) % gap;
  ctx.save();
  // the visible "film edge" track itself (Industrial Gray), so the holes punched into it (drawn
  // in Steel Black below) actually read against something -- against the Steel Black page
  // background alone the holes would be invisible, same color on same color.
  ctx.fillStyle = COLORS.industrialGray;
  ctx.globalAlpha = 0.9;
  ctx.fillRect(x - trackW / 2, 0, trackW, H);
  ctx.globalAlpha = 1;
  ctx.fillStyle = COLORS.steelBlack;
  for (let y = -gap + scroll; y < H + gap; y += gap) {
    ctx.beginPath();
    const r = 5;
    const hx = x - holeW / 2, hy = y - holeH / 2;
    ctx.moveTo(hx + r, hy);
    ctx.arcTo(hx + holeW, hy, hx + holeW, hy + holeH, r);
    ctx.arcTo(hx + holeW, hy + holeH, hx, hy + holeH, r);
    ctx.arcTo(hx, hy + holeH, hx, hy, r);
    ctx.arcTo(hx, hy, hx + holeW, hy, r);
    ctx.closePath();
    ctx.fill();
  }
  ctx.restore();
}

window.render = async function render(t) {
  const tt = clamp(t, 0, window.DUR - 1e-4);
  await seekVideo(video, tt);

  ctx.fillStyle = COLORS.steelBlack;
  ctx.fillRect(0, 0, W, H);

  // the presented picture, inset within the frame (not full-bleed)
  ctx.save();
  ctx.beginPath();
  ctx.rect(FRAME_L, FRAME_T, FRAME_R - FRAME_L, FRAME_B - FRAME_T);
  ctx.clip();
  coverFitTrimmedSource(ctx, video, video.videoWidth, video.videoHeight, FRAME_L - 1, FRAME_T - 1, (FRAME_R - FRAME_L) + 2, (FRAME_B - FRAME_T) + 2, 0.5, 0.5, 1.0, EDGE_TRIM);
  drawVignette(ctx, 0.5);
  drawGrain(ctx, tt, 0.05);
  ctx.restore();

  // thin ivory presentation border
  ctx.save();
  ctx.strokeStyle = COLORS.historicalIvory;
  ctx.lineWidth = 3;
  ctx.globalAlpha = 0.85;
  ctx.strokeRect(FRAME_L, FRAME_T, FRAME_R - FRAME_L, FRAME_B - FRAME_T);
  ctx.restore();

  if (FRAME_STYLE === 'projector') {
    drawSprocketColumn(FRAME_L - 60, tt);
    drawSprocketColumn(FRAME_R + 60, tt);

    // corner running-timestamp readout (IBM Plex Mono — a technical/instrument-style label,
    // consistent with the project's convention that mono = measured/technical data)
    const mm = Math.floor(tt / 60), ss = Math.floor(tt % 60), ff = Math.floor((tt % 1) * 24);
    const stamp = String(mm).padStart(2, '0') + ':' + String(ss).padStart(2, '0') + ':' + String(ff).padStart(2, '0');
    ctx.save();
    ctx.fillStyle = COLORS.warmCopper;
    ctx.font = '500 22px ' + FONTS.mono;
    ctx.textAlign = 'right';
    ctx.fillText('REEL TIME ' + stamp, FRAME_R, FRAME_T - 24);
    ctx.textAlign = 'left';
    ctx.fillStyle = COLORS.industrialGray;
    ctx.font = '500 20px ' + FONTS.mono;
    ctx.fillText('ARCHIVAL FILM — PRESENTED REEL', FRAME_L, FRAME_T - 24);
    ctx.restore();
  }

  drawLowerThirdCaption(ctx, CAPTION, { bottom: 60 });
};

window.TEXTS = function TEXTS(t) {
  const out = [];
  if (CAPTION) out.push({ id: 'caption', text: CAPTION, x0: 0, y0: H - 60 - 64, x1: W, y1: H - 60 });
  if (FRAME_STYLE === 'projector') out.push({ id: 'reeltime', text: 'REEL TIME', x0: FRAME_R - 320, y0: FRAME_T - 50, x1: FRAME_R, y1: FRAME_T - 20 });
  return out;
};

window.READY = true;
`;

  return pageTemplate({ title: 'archival-film-presentation', bodyScript });
}
