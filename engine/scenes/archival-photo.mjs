// engine/scenes/archival-photo.mjs
// A real photo with a slow, restrained Ken-Burns pan/zoom, same grain/vignette treatment as
// fullscreen-footage, optional lower-third caption.
//
// params:
//   imagePath     absolute local file path to the photo (required)
//   duration      seconds (required)
//   caption       optional technical label string
//   panDirection  'left'|'right'|'up'|'down'|'in'|'out' (default 'in'): total movement is subtle,
//                 3-6% of frame over the full duration
import { pathToFileURL } from 'url';
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const { imagePath, duration = 6, caption = '', panDirection = 'in' } = params;
  if (!imagePath) throw new Error('archival-photo: params.imagePath is required');
  const imageUrl = pathToFileURL(imagePath).href;

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
const CAPTION = ${JSON.stringify(caption)};
const PAN = ${JSON.stringify(panDirection)};
window.DUR = ${JSON.stringify(duration)};

const img = await loadImage(${JSON.stringify(imageUrl)});

// Ken Burns: a base zoom of 1.06 gives 6% of headroom to pan within, or we zoom from 1.0->1.05
// for 'in'/'out'. Movement stays subtle per the brief.
function kenBurns(p) {
  // p in [0,1]
  switch (PAN) {
    case 'in':  return { zoom: lerp(1.00, 1.05, p), fx: 0.5, fy: 0.5 };
    case 'out': return { zoom: lerp(1.05, 1.00, p), fx: 0.5, fy: 0.5 };
    case 'left':  return { zoom: 1.05, fx: lerp(0.56, 0.44, p), fy: 0.5 };
    case 'right': return { zoom: 1.05, fx: lerp(0.44, 0.56, p), fy: 0.5 };
    case 'up':    return { zoom: 1.05, fx: 0.5, fy: lerp(0.56, 0.44, p) };
    case 'down':  return { zoom: 1.05, fx: 0.5, fy: lerp(0.44, 0.56, p) };
    default: return { zoom: 1.05, fx: 0.5, fy: 0.5 };
  }
}

window.render = function render(t) {
  const p = easeInOut(clamp(t / Math.max(window.DUR, 1e-6), 0, 1));
  const { zoom, fx, fy } = kenBurns(p);
  ctx.fillStyle = COLORS.steelBlack;
  ctx.fillRect(0, 0, W, H);
  coverFit(ctx, img, img.naturalWidth, img.naturalHeight, 0, 0, W, H, fx, fy, zoom);
  drawVignette(ctx, 0.45);
  drawGrain(ctx, t, 0.04);
  drawLowerThirdCaption(ctx, CAPTION);
};

window.TEXTS = function TEXTS(t) {
  if (!CAPTION) return [];
  return [{ id: 'caption', text: CAPTION, x0: 0, y0: H - 90, x1: W, y1: H - 90 + 64 }];
};

window.READY = true;
`;

  return pageTemplate({ title: 'archival-photo', bodyScript });
}
