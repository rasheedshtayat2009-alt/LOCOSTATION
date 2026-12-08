#!/usr/bin/env node
// capture.mjs — render one scene page to a silent MP4.
//
// Usage:
//   node capture.mjs <htmlFile> <outMp4> [--fps 30] [--size 1920x1080] [--encoder libx264|h264_nvenc] [--chunk-seconds 10]
//
// Contract expected of <htmlFile>: once loaded, it sets `window.DUR` (seconds, a
// positive number) and `window.render(t)` — a pure function that draws the frame
// for time t (seconds) onto a canvas/page. We step t = i/fps for i = 0..DUR*fps-1,
// call window.render(t), screenshot the page, and pipe the JPEG sequence into ffmpeg.
//
// Checkpoint/resume (Task #35), two layers:
//  1. Whole-scene: after a successful render we write `<outMp4>.done` with a hash of the
//     input HTML's mtime+size PLUS fps/size/encoder (a prior version hashed only the HTML
//     file, so re-running the same unchanged scene with a different --fps/--size/--encoder
//     would have incorrectly reused a stale output; fixed here). A rerun with unchanged
//     input and settings, and an existing matching marker, skips rendering entirely.
//  2. Within one scene: frames are rendered and encoded in fixed-length chunks
//     (`--chunk-seconds`, default 10s). Each chunk is written to its own
//     `<outMp4>.chunk<i>of<n>.mp4` with its own `.done` marker. If the process is
//     interrupted partway through a long scene (crash, OOM, a timeout, a user Ctrl-C),
//     re-running skips every chunk whose marker already matches and only re-renders what's
//     left, instead of restarting the whole scene from frame 0. This matters because a
//     single scene's duration is not bounded to a few seconds (see the long-single-segment
//     testing in Task #22) — without this, interrupting one long scene near its end would
//     have thrown away the entire scene's render, not just the missing tail. Finished
//     chunks are losslessly concatenated into the final output (the same ffmpeg concat
//     demuxer + `-c copy` technique render/assemble.mjs already uses to join whole scenes)
//     and the chunk files are deleted once that concat succeeds. Chunking requires no
//     special handling across chunk boundaries because the render contract above already
//     guarantees window.render(t) is a pure function of t — each frame is independent, so
//     chunk N+1 can be rendered (now, or in an entirely later process) with no knowledge of
//     what chunk N drew.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { spawn } from 'node:child_process';
import { chromium } from 'playwright-core';

const CHROMIUM_PATH = '/opt/pw-browsers/chromium';

function parseArgs(argv) {
  const args = argv.slice(2);
  const positional = [];
  const opts = { fps: 30, size: '1920x1080', encoder: 'libx264', chunkSeconds: 10 };
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (a === '--fps') opts.fps = Number(args[++i]);
    else if (a === '--size') opts.size = args[++i];
    else if (a === '--encoder') opts.encoder = args[++i];
    else if (a === '--chunk-seconds') opts.chunkSeconds = Number(args[++i]);
    else positional.push(a);
  }
  if (positional.length < 2) {
    console.error('usage: node capture.mjs <htmlFile> <outMp4> [--fps 30] [--size 1920x1080] [--encoder libx264|h264_nvenc] [--chunk-seconds 10]');
    process.exit(2);
  }
  const [htmlFile, outMp4] = positional;
  return { htmlFile, outMp4, ...opts };
}

function hashInput(htmlFile, fps, width, height, encoder) {
  // Hash the HTML file's actual bytes, not its mtime+size: an orchestrator that
  // regenerates scene HTML on every resume attempt (e.g. via build_page.mjs, which
  // always writes a fresh mtime even for byte-identical content) must not force a
  // full re-render just because the file was rewritten with unchanged content --
  // only a real content change should invalidate the checkpoint.
  const content = fs.readFileSync(htmlFile);
  const hash = crypto.createHash('sha1').update(content);
  hash.update(`:${fps}:${width}x${height}:${encoder}`);
  return hash.digest('hex');
}

function hashChunk(baseHash, chunkSeconds, index, startFrame, endFrame) {
  return crypto.createHash('sha1')
    .update(`${baseHash}:${chunkSeconds}:${index}:${startFrame}:${endFrame}`)
    .digest('hex');
}

function readMarker(markerPath) {
  try {
    return fs.readFileSync(markerPath, 'utf8').trim();
  } catch {
    return null;
  }
}

// Probe whether h264_nvenc is actually usable in this ffmpeg build/host by trying a
// tiny real encode (listing encoders only tells us it was compiled in, not that a GPU
// is present and working).
function nvencAvailable() {
  return new Promise((resolve) => {
    const probe = spawn('ffmpeg', [
      '-loglevel', 'error', '-f', 'lavfi', '-i', 'color=c=black:s=64x64:d=0.1',
      '-c:v', 'h264_nvenc', '-f', 'null', '-',
    ]);
    let failed = false;
    probe.on('error', () => { failed = true; });
    probe.on('close', (code) => resolve(!failed && code === 0));
  });
}

function x264Args(encoderToUse) {
  if (encoderToUse === 'libx264') {
    return ['-preset', 'medium', '-crf', '14', '-pix_fmt', 'yuv420p'];
  }
  // nvenc path (only reached on a host where the probe above succeeded)
  return ['-preset', 'p5', '-cq', '14', '-pix_fmt', 'yuv420p'];
}

// Render frames [startFrame, endFrame) of `page` into a single chunk mp4 at chunkPath,
// writing chunkPath + a matching ".done" marker only once ffmpeg has exited cleanly.
async function renderChunk({ page, chunkPath, chunkHash, fps, encoderToUse, startFrame, endFrame, chunkLabel, totalFrames, t0 }) {
  const tmpChunk = `${chunkPath}.part.mp4`;
  const ffArgs = [
    '-y', '-loglevel', 'error',
    '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', encoderToUse,
    ...x264Args(encoderToUse),
    '-r', String(fps), tmpChunk,
  ];
  const ff = spawn('ffmpeg', ffArgs, { stdio: ['pipe', 'inherit', 'inherit'] });
  let ffDead = null;
  const ffClosed = new Promise((resolve) => ff.on('close', resolve));
  ff.on('error', (e) => { ffDead = e.code === 'ENOENT' ? 'ffmpeg is not installed/on PATH' : e.message; });
  ff.stdin.on('error', () => { ffDead ??= 'ffmpeg closed stdin early'; });

  try {
    for (let i = startFrame; i < endFrame && !ffDead; i++) {
      const t = i / fps;
      await page.evaluate((t) => window.render(t), t);
      const buf = await page.screenshot({ type: 'jpeg', quality: 95 });
      if (ffDead) break;
      if (!ff.stdin.write(buf)) {
        await Promise.race([new Promise((r) => ff.stdin.once('drain', r)), ffClosed]);
      }
      if (i % 60 === 0) {
        console.log(`[capture] ${chunkLabel} frame ${i}/${totalFrames}  ${((Date.now() - t0) / 1000).toFixed(1)}s`);
      }
    }
  } catch (e) {
    ff.kill('SIGKILL');
    try { fs.rmSync(tmpChunk, { force: true }); } catch {}
    throw new Error(`render failed: ${e.message || e}`);
  }
  ff.stdin.end();
  const code = await ffClosed;

  if (ffDead || code !== 0) {
    try { fs.rmSync(tmpChunk, { force: true }); } catch {}
    throw new Error(`ffmpeg failed: ${ffDead || 'exit code ' + code}`);
  }

  fs.renameSync(tmpChunk, chunkPath);
  fs.writeFileSync(`${chunkPath}.done`, chunkHash);
}

// Losslessly join already-rendered chunk files into outMp4 (ffmpeg concat demuxer,
// "-c copy" — no re-encode, no quality loss, same technique render/assemble.mjs uses).
async function concatChunks(chunkPaths, outMp4) {
  if (chunkPaths.length === 1) {
    // Common case (most scenes fit in one chunk): skip the extra ffmpeg process entirely.
    fs.copyFileSync(chunkPaths[0], outMp4);
    return;
  }
  const concatListPath = `${outMp4}.concat_list.txt`;
  const concatBody = chunkPaths
    .map((p) => `file '${path.resolve(p).replace(/'/g, "'\\''")}'`)
    .join('\n');
  fs.writeFileSync(concatListPath, concatBody);

  const tmpOut = `${outMp4}.part.mp4`;
  const ff = spawn('ffmpeg', [
    '-y', '-loglevel', 'error',
    '-f', 'concat', '-safe', '0', '-i', concatListPath,
    '-c', 'copy', tmpOut,
  ], { stdio: ['ignore', 'inherit', 'inherit'] });
  const code = await new Promise((resolve) => ff.on('close', resolve));
  fs.rmSync(concatListPath, { force: true });
  if (code !== 0) {
    try { fs.rmSync(tmpOut, { force: true }); } catch {}
    throw new Error(`ffmpeg concat of ${chunkPaths.length} chunks failed with exit code ${code}`);
  }
  fs.renameSync(tmpOut, outMp4);
}

async function main() {
  const { htmlFile, outMp4, fps, size, encoder, chunkSeconds } = parseArgs(process.argv);
  if (!fs.existsSync(htmlFile)) {
    console.error(`input HTML not found: ${htmlFile}`);
    process.exit(1);
  }
  if (!(fps > 0)) {
    console.error(`bad --fps: ${fps}`);
    process.exit(2);
  }
  const m = /^(\d+)x(\d+)$/.exec(size);
  if (!m) {
    console.error(`bad --size "${size}", expected WxH`);
    process.exit(2);
  }
  if (!(chunkSeconds > 0)) {
    console.error(`bad --chunk-seconds: ${chunkSeconds}`);
    process.exit(2);
  }
  const width = Number(m[1]), height = Number(m[2]);

  fs.mkdirSync(path.dirname(path.resolve(outMp4)), { recursive: true });

  let encoderToUse = encoder;
  if (encoder === 'h264_nvenc') {
    const ok = await nvencAvailable();
    if (!ok) {
      console.warn('[capture] warning: h264_nvenc requested but not usable in this environment (no GPU encoder); falling back to libx264');
      encoderToUse = 'libx264';
    }
  }

  const baseHash = hashInput(htmlFile, fps, width, height, encoderToUse);
  const doneMarker = `${outMp4}.done`;
  if (fs.existsSync(outMp4) && readMarker(doneMarker) === baseHash) {
    console.log(`[capture] skipping ${outMp4}: whole-scene .done marker matches current input/settings (checkpoint/resume)`);
    return;
  }

  const absHtml = path.resolve(htmlFile);
  const url = `file://${absHtml}`;

  console.log(`[capture] launching headless chromium (${CHROMIUM_PATH})`);
  const browser = await chromium.launch({ executablePath: CHROMIUM_PATH, headless: true });
  const page = await browser.newPage({ viewport: { width, height } });

  const consoleErrors = [];
  page.on('console', (msg) => { if (msg.type() === 'error') consoleErrors.push(msg.text()); });
  page.on('pageerror', (err) => { consoleErrors.push(String(err)); });

  await page.goto(url, { waitUntil: 'load' });

  const DUR = await page.evaluate(() => window.DUR);
  if (!(typeof DUR === 'number' && DUR > 0)) {
    await browser.close();
    console.error(`page did not set a valid window.DUR (positive number of seconds); got: ${DUR}`);
    process.exit(1);
  }
  const hasRender = await page.evaluate(() => typeof window.render === 'function');
  if (!hasRender) {
    await browser.close();
    console.error('page did not define window.render(t)');
    process.exit(1);
  }

  const totalFrames = Math.round(DUR * fps);
  const chunkFrames = Math.max(1, Math.round(chunkSeconds * fps));
  const numChunks = Math.max(1, Math.ceil(totalFrames / chunkFrames));
  console.log(`[capture] DUR=${DUR}s fps=${fps} frames=${totalFrames} size=${width}x${height} encoder=${encoderToUse} chunks=${numChunks} (${chunkSeconds}s/chunk)`);

  const t0 = Date.now();
  const chunkPaths = [];
  try {
    for (let c = 0; c < numChunks; c++) {
      const startFrame = c * chunkFrames;
      const endFrame = Math.min(totalFrames, startFrame + chunkFrames);
      const chunkPath = `${outMp4}.chunk${c}of${numChunks}.mp4`;
      chunkPaths.push(chunkPath);
      const chunkHash = hashChunk(baseHash, chunkSeconds, c, startFrame, endFrame);
      const chunkLabel = `chunk ${c + 1}/${numChunks}`;

      if (fs.existsSync(chunkPath) && readMarker(`${chunkPath}.done`) === chunkHash) {
        console.log(`[capture] ${chunkLabel} already rendered (resumed, skipping frames ${startFrame}-${endFrame - 1})`);
        continue;
      }

      console.log(`[capture] rendering ${chunkLabel}: frames ${startFrame}-${endFrame - 1}`);
      await renderChunk({ page, chunkPath, chunkHash, fps, encoderToUse, startFrame, endFrame, chunkLabel, totalFrames, t0 });
    }
  } catch (e) {
    await browser.close();
    console.error(e.message || String(e));
    process.exit(1);
  }
  await browser.close();

  if (consoleErrors.length) {
    console.warn(`[capture] note: page logged ${consoleErrors.length} console error(s), e.g.: ${consoleErrors[0]}`);
  }

  try {
    await concatChunks(chunkPaths, outMp4);
  } catch (e) {
    console.error(e.message || String(e));
    process.exit(1);
  }

  fs.writeFileSync(doneMarker, baseHash);
  for (const chunkPath of chunkPaths) {
    try { fs.rmSync(chunkPath, { force: true }); } catch {}
    try { fs.rmSync(`${chunkPath}.done`, { force: true }); } catch {}
  }

  console.log(`[capture] done: ${outMp4}  (${totalFrames} frames, ${((Date.now() - t0) / 1000).toFixed(1)}s)`);
}

main();
