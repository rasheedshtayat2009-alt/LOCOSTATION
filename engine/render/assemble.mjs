#!/usr/bin/env node
// assemble.mjs — losslessly join rendered scene segments into one silent cut.
//
// Usage:
//   node assemble.mjs <segmentsListFile> <outMp4>
//
// segmentsListFile: a plain text file, one segment .mp4 path per line (blank lines
// and lines starting with # are ignored), in the order they should appear in the
// final cut. All segments must share resolution/fps/video codec, or we refuse to
// produce a (silently corrupt or jumpy) concat and instead print exactly which
// segments disagree.
import fs from 'node:fs';
import path from 'node:path';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';

const execFileP = promisify(execFile);

function usage() {
  console.error('usage: node assemble.mjs <segmentsListFile> <outMp4>');
  process.exit(2);
}

async function ffprobeVideo(file) {
  const { stdout } = await execFileP('ffprobe', [
    '-v', 'error', '-select_streams', 'v:0',
    '-show_entries', 'stream=codec_name,width,height,r_frame_rate,pix_fmt',
    '-of', 'json', file,
  ]);
  const data = JSON.parse(stdout);
  const s = data.streams && data.streams[0];
  if (!s) throw new Error(`no video stream found in ${file}`);
  return {
    codec: s.codec_name,
    width: s.width,
    height: s.height,
    fps: s.r_frame_rate,
    pix_fmt: s.pix_fmt,
  };
}

function sameProfile(a, b) {
  return a.codec === b.codec && a.width === b.width && a.height === b.height &&
    a.fps === b.fps && a.pix_fmt === b.pix_fmt;
}

async function main() {
  const [listFile, outMp4] = process.argv.slice(2);
  if (!listFile || !outMp4) usage();
  if (!fs.existsSync(listFile)) {
    console.error(`segments list not found: ${listFile}`);
    process.exit(1);
  }

  const segments = fs.readFileSync(listFile, 'utf8')
    .split('\n')
    .map((l) => l.trim())
    .filter((l) => l && !l.startsWith('#'));

  if (segments.length === 0) {
    console.error(`segments list is empty: ${listFile}`);
    process.exit(1);
  }

  for (const seg of segments) {
    if (!fs.existsSync(seg)) {
      console.error(`segment not found: ${seg}`);
      process.exit(1);
    }
  }

  console.log(`[assemble] probing ${segments.length} segment(s)...`);
  const profiles = [];
  for (const seg of segments) {
    try {
      profiles.push({ seg, profile: await ffprobeVideo(seg) });
    } catch (e) {
      console.error(`ffprobe failed on ${seg}: ${e.message}`);
      process.exit(1);
    }
  }

  const reference = profiles[0].profile;
  const mismatches = profiles.filter((p) => !sameProfile(p.profile, reference));
  if (mismatches.length > 0) {
    console.error('refusing to assemble: segments do not share the same resolution/fps/codec/pixel-format.');
    console.error(`  reference (${profiles[0].seg}): ${JSON.stringify(reference)}`);
    for (const m of mismatches) {
      console.error(`  mismatch  (${m.seg}): ${JSON.stringify(m.profile)}`);
    }
    process.exit(1);
  }
  console.log(`[assemble] all segments match: ${JSON.stringify(reference)}`);

  fs.mkdirSync(path.dirname(path.resolve(outMp4)), { recursive: true });

  // Write a concat-demuxer list with absolute paths (safe=0 needed since paths may
  // be absolute / contain characters ffmpeg's concat parser is picky about).
  const concatListPath = `${outMp4}.concat_list.txt`;
  const concatBody = segments
    .map((s) => `file '${path.resolve(s).replace(/'/g, "'\\''")}'`)
    .join('\n');
  fs.writeFileSync(concatListPath, concatBody);

  const tmpOut = `${outMp4}.part.mp4`;
  try {
    await execFileP('ffmpeg', [
      '-y', '-loglevel', 'error',
      '-f', 'concat', '-safe', '0', '-i', concatListPath,
      '-c', 'copy', tmpOut,
    ]);
  } catch (e) {
    try { fs.rmSync(tmpOut, { force: true }); } catch {}
    try { fs.rmSync(concatListPath, { force: true }); } catch {}
    console.error(`ffmpeg concat failed: ${e.stderr || e.message}`);
    process.exit(1);
  }

  if (!fs.existsSync(tmpOut) || fs.statSync(tmpOut).size === 0) {
    console.error('ffmpeg produced no output (or a zero-byte file); refusing to use it');
    try { fs.rmSync(tmpOut, { force: true }); } catch {}
    try { fs.rmSync(concatListPath, { force: true }); } catch {}
    process.exit(1);
  }

  fs.renameSync(tmpOut, outMp4);
  fs.rmSync(concatListPath, { force: true });
  console.log(`[assemble] done: ${outMp4}`);
}

main();
