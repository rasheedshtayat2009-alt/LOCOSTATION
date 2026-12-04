#!/usr/bin/env node
// capture.mjs — render one scene page to a silent MP4.
//
// Usage:
//   node capture.mjs <htmlFile> <outMp4> [--fps 30] [--size 1920x1080] [--encoder libx264|h264_nvenc]
//
// Contract expected of <htmlFile>: once loaded, it sets `window.DUR` (seconds, a
// positive number) and `window.render(t)` — a pure function that draws the frame
// for time t (seconds) onto a canvas/page. We step t = i/fps for i = 0..DUR*fps-1,
// call window.render(t), screenshot the page, and pipe the JPEG sequence into ffmpeg.
//
// Checkpoint/resume: after a successful render we write `<outMp4>.done` containing a
// hash of the input HTML file's mtime+size. A second run with an unchanged input and
// an existing matching marker skips rendering entirely.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { spawn } from 'node:child_process';
import { chromium } from 'playwright-core';

const CHROMIUM_PATH = '/opt/pw-browsers/chromium';

function parseArgs(argv) {
  const args = argv.slice(2);
  const positional = [];
  const opts = { fps: 30, size: '1920x1080', encoder: 'libx264' };
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (a === '--fps') opts.fps = Number(args[++i]);
    else if (a === '--size') opts.size = args[++i];
    else if (a === '--encoder') opts.encoder = args[++i];
    else positional.push(a);
  }
  if (positional.length < 2) {
    console.error('usage: node capture.mjs <htmlFile> <outMp4> [--fps 30] [--size 1920x1080] [--encoder libx264|h264_nvenc]');
    process.exit(2);
  }
  const [htmlFile, outMp4] = positional;
  return { htmlFile, outMp4, ...opts };
}

function hashInput(htmlFile) {
  const st = fs.statSync(htmlFile);
  return crypto.createHash('sha1').update(`${st.mtimeMs}:${st.size}`).digest('hex');
}

function doneMarkerValid(outMp4, htmlFile) {
  const marker = `${outMp4}.done`;
  if (!fs.existsSync(marker) || !fs.existsSync(outMp4)) return false;
  try {
    const stored = fs.readFileSync(marker, 'utf8').trim();
    return stored === hashInput(htmlFile);
  } catch {
    return false;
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

async function main() {
  const { htmlFile, outMp4, fps, size, encoder } = parseArgs(process.argv);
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
  const width = Number(m[1]), height = Number(m[2]);

  fs.mkdirSync(path.dirname(path.resolve(outMp4)), { recursive: true });

  if (doneMarkerValid(outMp4, htmlFile)) {
    console.log(`[capture] skipping ${outMp4}: .done marker matches current input (checkpoint/resume)`);
    return;
  }

  let encoderToUse = encoder;
  if (encoder === 'h264_nvenc') {
    const ok = await nvencAvailable();
    if (!ok) {
      console.warn('[capture] warning: h264_nvenc requested but not usable in this environment (no GPU encoder); falling back to libx264');
      encoderToUse = 'libx264';
    }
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
  console.log(`[capture] DUR=${DUR}s fps=${fps} frames=${totalFrames} size=${width}x${height} encoder=${encoderToUse}`);

  const tmpOut = `${outMp4}.part.mp4`;
  const ffArgs = [
    '-y', '-loglevel', 'error',
    '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', encoderToUse,
  ];
  if (encoderToUse === 'libx264') {
    ffArgs.push('-preset', 'medium', '-crf', '14', '-pix_fmt', 'yuv420p');
  } else {
    // nvenc path (only reached on a host where the probe above succeeded)
    ffArgs.push('-preset', 'p5', '-cq', '14', '-pix_fmt', 'yuv420p');
  }
  ffArgs.push('-r', String(fps), tmpOut);

  const ff = spawn('ffmpeg', ffArgs, { stdio: ['pipe', 'inherit', 'inherit'] });
  let ffDead = null;
  const ffClosed = new Promise((resolve) => ff.on('close', resolve));
  ff.on('error', (e) => { ffDead = e.code === 'ENOENT' ? 'ffmpeg is not installed/on PATH' : e.message; });
  ff.stdin.on('error', () => { ffDead ??= 'ffmpeg closed stdin early'; });

  const t0 = Date.now();
  try {
    for (let i = 0; i < totalFrames && !ffDead; i++) {
      const t = i / fps;
      await page.evaluate((t) => window.render(t), t);
      const buf = await page.screenshot({ type: 'jpeg', quality: 95 });
      if (ffDead) break;
      if (!ff.stdin.write(buf)) {
        await Promise.race([new Promise((r) => ff.stdin.once('drain', r)), ffClosed]);
      }
      if (i % 60 === 0) {
        console.log(`[capture] frame ${i}/${totalFrames}  ${((Date.now() - t0) / 1000).toFixed(1)}s`);
      }
    }
  } catch (e) {
    ff.kill('SIGKILL');
    await browser.close();
    console.error(`render failed: ${e.message || e}`);
    try { fs.rmSync(tmpOut, { force: true }); } catch {}
    process.exit(1);
  }
  ff.stdin.end();
  const code = await ffClosed;
  await browser.close();

  if (consoleErrors.length) {
    console.warn(`[capture] note: page logged ${consoleErrors.length} console error(s), e.g.: ${consoleErrors[0]}`);
  }

  if (ffDead || code !== 0) {
    try { fs.rmSync(tmpOut, { force: true }); } catch {}
    console.error(`ffmpeg failed: ${ffDead || 'exit code ' + code}`);
    process.exit(1);
  }

  fs.renameSync(tmpOut, outMp4);
  fs.writeFileSync(`${outMp4}.done`, hashInput(htmlFile));
  console.log(`[capture] done: ${outMp4}  (${totalFrames} frames, ${((Date.now() - t0) / 1000).toFixed(1)}s)`);
}

main();
