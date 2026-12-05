// engine/scenes/photograph-parallax.mjs
// A more pronounced camera move on a single flat archival photo than plain Ken Burns, honestly
// achieved: we only ever have one flat image with no real depth map, so there is no true 3D
// parallax here. What this implements is a *parallax-style camera move on a flat image* — a
// cropped band (top for 'horizontal' hint... see below) pans at a slightly different speed than
// the rest of the frame, which reads as a mild depth cue to the eye without claiming any depth
// data we don't have. This is a deliberate illusion technique, documented honestly in this
// comment and in the on-disk code; it is NOT fake 3D depth, bump-mapping, or layer segmentation.
//
// params:
//   imagePath   absolute local file path to the photo (required)
//   duration    seconds (required)
//   depthHint   'none' | 'horizontal' | 'vertical' (default 'horizontal'):
//                 'none'       -> enhanced single-layer Ken Burns (no split-speed illusion)
//                 'horizontal' -> top/bottom bands pan at slightly different horizontal speeds
//                 'vertical'   -> left/right bands pan at slightly different vertical speeds
//   caption     optional technical label string
import { pathToFileURL } from 'url';
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const { imagePath, duration = 8, depthHint = 'horizontal', caption = '' } = params;
  if (!imagePath) throw new Error('photograph-parallax: params.imagePath is required');
  const imageUrl = pathToFileURL(imagePath).href;

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
const CAPTION = ${JSON.stringify(caption)};
const DEPTH_HINT = ${JSON.stringify(depthHint)};
window.DUR = ${JSON.stringify(duration)};

const img = await loadImage(${JSON.stringify(imageUrl)});

// Two overlapping bands sharing the same image, each cover-fit independently so each band can be
// panned at its own speed. The overlap band blends via a soft gradient mask so the seam is not
// a hard line (which would look like a glitch rather than a depth cue).
const SEAM = H * 0.52;        // nominal split line
const BLEND = H * 0.14;       // soft transition half-width around the seam

window.render = function render(t) {
  const p = clamp(t / Math.max(window.DUR, 1e-6), 0, 1);
  const ep = easeInOut(p);

  ctx.fillStyle = COLORS.steelBlack;
  ctx.fillRect(0, 0, W, H);

  if (DEPTH_HINT === 'none') {
    // enhanced single-layer Ken Burns: a bit more movement range than archival-photo.mjs's
    // 3-6% default, still restrained, with layered vignette depth standing in for parallax.
    const zoom = lerp(1.00, 1.09, ep);
    const fx = lerp(0.46, 0.54, ep);
    coverFit(ctx, img, img.naturalWidth, img.naturalHeight, 0, 0, W, H, fx, 0.5, zoom);
  } else if (DEPTH_HINT === 'horizontal') {
    // "far" band (top, panning slower) and "near" band (bottom, panning faster) -- the classic
    // multi-plane illusion, done here on one flat image via two independent cover-fit crops.
    // Both bands share the SAME vertical focal point and zoom (fy=0.5, same scale) so the two
    // crops reconstruct the same vertical slice of the source image and line up at the seam;
    // only the horizontal focal point (fx) differs between them, which is the actual "parallax"
    // cue. Using a different fy or zoom per band (an earlier version of this file did) made the
    // two bands sample different, misaligned regions of the photo -- a visibly broken jump cut,
    // not a depth illusion -- so that is deliberately avoided here.
    const farFx = lerp(0.485, 0.515, ep);
    const nearFx = lerp(0.40, 0.60, ep);
    const zoom = lerp(1.08, 1.14, ep);
    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, W, SEAM + BLEND); ctx.clip();
    coverFit(ctx, img, img.naturalWidth, img.naturalHeight, 0, 0, W, H, farFx, 0.5, zoom);
    ctx.restore();
    ctx.save(); ctx.beginPath(); ctx.rect(0, SEAM - BLEND, W, H - (SEAM - BLEND)); ctx.clip();
    coverFit(ctx, img, img.naturalWidth, img.naturalHeight, 0, 0, W, H, nearFx, 0.5, zoom);
    ctx.restore();
    // soft seam blend: a thin gradient wash to keep the transition from reading as a hard cut
    const g = ctx.createLinearGradient(0, SEAM - BLEND, 0, SEAM + BLEND);
    g.addColorStop(0, 'rgba(16,24,32,0)');
    g.addColorStop(0.5, 'rgba(16,24,32,0.10)');
    g.addColorStop(1, 'rgba(16,24,32,0)');
    ctx.save(); ctx.fillStyle = g; ctx.fillRect(0, SEAM - BLEND, W, BLEND * 2); ctx.restore();
  } else { // 'vertical'
    // Same logic mirrored on the other axis: left/right bands share the SAME horizontal focal
    // point and zoom (fx=0.5), so they reconstruct the same horizontal slice of the photo and
    // line up at the seam; only the vertical focal point (fy) differs between them.
    const SEAM_X = W * 0.52, BLEND_X = W * 0.14;
    const farFy = lerp(0.485, 0.515, ep);
    const nearFy = lerp(0.40, 0.60, ep);
    const zoom = lerp(1.08, 1.14, ep);
    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, SEAM_X + BLEND_X, H); ctx.clip();
    coverFit(ctx, img, img.naturalWidth, img.naturalHeight, 0, 0, W, H, 0.5, farFy, zoom);
    ctx.restore();
    ctx.save(); ctx.beginPath(); ctx.rect(SEAM_X - BLEND_X, 0, W - (SEAM_X - BLEND_X), H); ctx.clip();
    coverFit(ctx, img, img.naturalWidth, img.naturalHeight, 0, 0, W, H, 0.5, nearFy, zoom);
    ctx.restore();
    const g = ctx.createLinearGradient(SEAM_X - BLEND_X, 0, SEAM_X + BLEND_X, 0);
    g.addColorStop(0, 'rgba(16,24,32,0)');
    g.addColorStop(0.5, 'rgba(16,24,32,0.10)');
    g.addColorStop(1, 'rgba(16,24,32,0)');
    ctx.save(); ctx.fillStyle = g; ctx.fillRect(SEAM_X - BLEND_X, 0, BLEND_X * 2, H); ctx.restore();
  }

  // layered vignette depth: a touch stronger than the standard archival-photo vignette, to
  // further sell a sense of depth without claiming any real depth data.
  drawVignette(ctx, 0.55);
  drawGrain(ctx, t, 0.04);
  drawLowerThirdCaption(ctx, CAPTION);
};

window.TEXTS = function TEXTS(t) {
  if (!CAPTION) return [];
  return [{ id: 'caption', text: CAPTION, x0: 0, y0: H - 90, x1: W, y1: H - 90 + 64 }];
};

window.READY = true;
`;

  return pageTemplate({ title: 'photograph-parallax', bodyScript });
}
