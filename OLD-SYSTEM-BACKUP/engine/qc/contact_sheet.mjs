#!/usr/bin/env node
// contact_sheet.mjs — extract evenly-spaced stills from a video and tile them into
// one labeled contact-sheet JPEG for quick visual review.
//
// Usage:
//   node contact_sheet.mjs <videoFile> <outJpg> [--cols 6] [--rows 6]
//
// Implementation: a single ffmpeg filter graph does everything (select N evenly
// spaced frames, burn the timestamp into each tile's corner, tile them into a grid)
// so there's no intermediate frame-file bookkeeping to go wrong.
import fs from 'node:fs';
import path from 'node:path';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';

const execFileP = promisify(execFile);

function usage() {
  console.error('usage: node contact_sheet.mjs <videoFile> <outJpg> [--cols 6] [--rows 6]');
  process.exit(2);
}

function parseArgs(argv) {
  const args = argv.slice(2);
  const positional = [];
  const opts = { cols: 6, rows: 6 };
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (a === '--cols') opts.cols = Number(args[++i]);
    else if (a === '--rows') opts.rows = Number(args[++i]);
    else positional.push(a);
  }
  if (positional.length < 2) usage();
  return { videoFile: positional[0], outJpg: positional[1], ...opts };
}

async function ffprobeDuration(file) {
  const { stdout } = await execFileP('ffprobe', [
    '-v', 'error', '-show_entries', 'format=duration',
    '-of', 'default=noprint_wrappers=1:nokey=1', file,
  ]);
  const dur = parseFloat(stdout.trim());
  if (!(dur > 0)) throw new Error(`could not read a positive duration from ${file} (got "${stdout.trim()}")`);
  return dur;
}

async function main() {
  const { videoFile, outJpg, cols, rows } = parseArgs(process.argv);
  if (!fs.existsSync(videoFile)) {
    console.error(`video not found: ${videoFile}`);
    process.exit(1);
  }
  if (!(cols > 0) || !Number.isInteger(cols) || !(rows > 0) || !Number.isInteger(rows)) {
    console.error(`bad --cols/--rows: must be positive integers (got cols=${cols}, rows=${rows})`);
    process.exit(2);
  }

  const n = cols * rows;
  let duration;
  try {
    duration = await ffprobeDuration(videoFile);
  } catch (e) {
    console.error(e.message);
    process.exit(1);
  }

  // Sample N frames evenly spaced across the clip, avoiding the very first/last
  // instant (often a black/transition frame) by insetting half a slot on each side.
  const slot = duration / n;
  const timestamps = Array.from({ length: n }, (_, i) => slot * (i + 0.5));

  // Build a select filter that picks frames nearest each timestamp via `select`
  // with explicit time windows is fragile across variable-frame-rate sources, so
  // instead we drive it with `fps` sampling isn't precise either. Most robust: issue
  // one fast-seek + single-frame extraction per timestamp directly with ffmpeg, then
  // tile with a second ffmpeg pass. This avoids relying on frame-accurate `select`
  // expressions against arbitrary input framerates.
  const tmpDir = fs.mkdtempSync(path.join(path.dirname(path.resolve(outJpg)), '.contact_sheet-'));
  try {
    const tiles = [];
    for (let i = 0; i < timestamps.length; i++) {
      const t = timestamps[i];
      const tileRaw = path.join(tmpDir, `raw_${String(i).padStart(3, '0')}.jpg`);
      await execFileP('ffmpeg', [
        '-y', '-loglevel', 'error',
        '-ss', t.toFixed(3), '-i', videoFile,
        '-frames:v', '1',
        '-vf', `drawtext=text='${formatTimestamp(t)}':x=8:y=h-28:fontsize=20:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=4`,
        tileRaw,
      ]);
      tiles.push(tileRaw);
    }

    // Tile them into a grid with ffmpeg's `tile` filter, reading all stills via a
    // concat-style multi-input + xstack/tile. `tile` filter takes a single stream
    // of frames, so feed them in as a numbered image sequence pattern.
    const pattern = path.join(tmpDir, 'raw_%03d.jpg');
    await execFileP('ffmpeg', [
      '-y', '-loglevel', 'error',
      '-start_number', '0', '-i', pattern,
      '-vf', `tile=${cols}x${rows}`,
      '-frames:v', '1',
      '-q:v', '3',
      path.resolve(outJpg),
    ]);
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }

  console.log(`[contact_sheet] done: ${outJpg} (${cols}x${rows} grid, ${n} frames over ${duration.toFixed(2)}s)`);
}

function formatTimestamp(t) {
  const h = Math.floor(t / 3600);
  const m = Math.floor((t % 3600) / 60);
  const s = (t % 60).toFixed(2);
  return `${String(h).padStart(2, '0')}\\:${String(m).padStart(2, '0')}\\:${s.padStart(5, '0')}`;
}

main().catch((e) => {
  console.error(`contact_sheet failed: ${e.stderr || e.message || e}`);
  process.exit(1);
});
