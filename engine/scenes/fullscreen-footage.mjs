// engine/scenes/fullscreen-footage.mjs
// Full-bleed real video playback: slow push-in, subtle vignette + grain, optional lower-third caption.
//
// params:
//   videoPath   absolute local file path to the video (required)
//   duration    seconds to play (defaults to the video's own duration)
//   caption     optional technical label string (date/location), drawn as a lower-third
//   cameraMove  'static' | 'slowPushIn' (default 'slowPushIn'): scale 1.0 -> 1.04 over duration
import { pathToFileURL } from 'url';
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const { videoPath, duration = null, caption = '', cameraMove = 'slowPushIn' } = params;
  if (!videoPath) throw new Error('fullscreen-footage: params.videoPath is required');
  const videoUrl = pathToFileURL(videoPath).href;

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
const CAPTION = ${JSON.stringify(caption)};
const CAMERA_MOVE = ${JSON.stringify(cameraMove)};
const REQ_DUR = ${duration == null ? 'null' : JSON.stringify(duration)};

const video = document.createElement('video');
video.src = ${JSON.stringify(videoUrl)};
video.muted = true; video.playsInline = true; video.preload = 'auto';
document.body.appendChild(video);
await waitVideoReady(video);

window.DUR = REQ_DUR != null ? REQ_DUR : (video.duration || 1);

window.render = async function render(t) {
  const tt = clamp(t, 0, window.DUR - 1e-4);
  await seekVideo(video, tt);
  ctx.fillStyle = COLORS.steelBlack;
  ctx.fillRect(0, 0, W, H);
  const zoom = CAMERA_MOVE === 'slowPushIn' ? lerp(1.0, 1.04, clamp(tt / Math.max(window.DUR, 1e-6), 0, 1)) : 1.0;
  coverFit(ctx, video, video.videoWidth, video.videoHeight, 0, 0, W, H, 0.5, 0.5, zoom);
  drawVignette(ctx, 0.45);
  drawGrain(ctx, tt, 0.04);
  drawLowerThirdCaption(ctx, CAPTION);
};

window.TEXTS = function TEXTS(t) {
  if (!CAPTION) return [];
  return [{ id: 'caption', text: CAPTION, x0: 0, y0: H - 90, x1: W, y1: H - 90 + 64 }];
};

window.READY = true;
`;

  return pageTemplate({ title: 'fullscreen-footage', bodyScript });
}
