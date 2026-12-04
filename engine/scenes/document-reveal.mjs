// engine/scenes/document-reveal.mjs
// A scanned document/photo of a document: starts slightly zoomed out, a soft spotlight slowly
// tightens onto a specific region, suggesting "reading" without any OCR/text overlay.
//
// params:
//   imagePath     absolute local file path to the scan/photo (required)
//   duration      seconds (required)
//   caption       optional technical label string
//   focusRegion   { x, y, w, h } normalized 0-1 rect the spotlight tightens onto (required)
import { pathToFileURL } from 'url';
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const { imagePath, duration = 6, caption = '', focusRegion = { x: 0.3, y: 0.3, w: 0.4, h: 0.4 } } = params;
  if (!imagePath) throw new Error('document-reveal: params.imagePath is required');
  const imageUrl = pathToFileURL(imagePath).href;

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
const CAPTION = ${JSON.stringify(caption)};
const FOCUS = ${JSON.stringify(focusRegion)};
window.DUR = ${JSON.stringify(duration)};

const img = await loadImage(${JSON.stringify(imageUrl)});

window.render = function render(t) {
  const p = easeInOut(clamp(t / Math.max(window.DUR, 1e-6), 0, 1));
  ctx.fillStyle = COLORS.steelBlack;
  ctx.fillRect(0, 0, W, H);

  // slow zoom from the whole page toward the focus region's centre
  const zoom = lerp(1.0, 1.35, p);
  const fx = clamp(FOCUS.x + FOCUS.w / 2, 0, 1);
  const fy = clamp(FOCUS.y + FOCUS.h / 2, 0, 1);
  coverFit(ctx, img, img.naturalWidth, img.naturalHeight, 0, 0, W, H, fx, fy, zoom);

  // soft spotlight: a radial gradient that tightens from the whole frame down onto the focus
  // region as t advances. Drawn as a darkening mask outside a bright core, never any text/OCR.
  const cx0 = lerp(W / 2, W * fx, p);
  const cy0 = lerp(H / 2, H * fy, p);
  const rOuterStart = Math.hypot(W, H) * 0.6;
  const rOuterEnd = Math.max(W * FOCUS.w, H * FOCUS.h) * 0.9 + 140;
  const rInnerEnd = Math.max(W * FOCUS.w, H * FOCUS.h) * 0.55;
  const rOuter = lerp(rOuterStart, rOuterEnd, p);
  const rInner = lerp(rOuterStart * 0.55, rInnerEnd, p);
  const g = ctx.createRadialGradient(cx0, cy0, Math.max(0, rInner), cx0, cy0, Math.max(rInner + 1, rOuter));
  g.addColorStop(0, 'rgba(16,24,32,0)');
  g.addColorStop(1, 'rgba(16,24,32,' + lerp(0.35, 0.72, p) + ')');
  ctx.save(); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H); ctx.restore();

  drawVignette(ctx, 0.3);
  drawGrain(ctx, t, 0.04);
  drawLowerThirdCaption(ctx, CAPTION);
};

window.TEXTS = function TEXTS(t) {
  if (!CAPTION) return [];
  return [{ id: 'caption', text: CAPTION, x0: 0, y0: H - 90, x1: W, y1: H - 90 + 64 }];
};

window.READY = true;
`;

  return pageTemplate({ title: 'document-reveal', bodyScript });
}
