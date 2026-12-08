#!/usr/bin/env node
// build.mjs — orchestrates the LOCOSTATION demo: scene_plan.json -> per-scene HTML pages ->
// per-scene silent MP4 segments (engine/render/capture.mjs) -> one assembled silent cut
// (engine/render/assemble.mjs). Run from this project folder.
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';

const PROJECT = import.meta.dirname;
const ENGINE = path.resolve(PROJECT, '../../engine');
const plan = JSON.parse(fs.readFileSync(path.join(PROJECT, 'scene_plan.json'), 'utf8'));

const pagesDir = path.join(PROJECT, 'render', 'pages');
const segDir = path.join(PROJECT, 'render', 'segments');
fs.mkdirSync(pagesDir, { recursive: true });
fs.mkdirSync(segDir, { recursive: true });

function run(cmd, args) {
  console.log(`\n$ ${cmd} ${args.join(' ')}`);
  const r = spawnSync(cmd, args, { stdio: 'inherit' });
  if (r.status !== 0) {
    console.error(`FAILED: ${cmd} ${args.join(' ')}`);
    process.exit(r.status || 1);
  }
}

const segmentPaths = [];
for (const scene of plan.scenes) {
  const paramsFile = path.join(pagesDir, `${scene.id}.params.json`);
  const htmlFile = path.join(pagesDir, `${scene.id}.html`);
  const segFile = path.join(segDir, `${scene.id}.mp4`);
  fs.writeFileSync(paramsFile, JSON.stringify(scene.params, null, 2));
  run('node', [path.join(ENGINE, 'scenes', 'build_page.mjs'), scene.type, paramsFile, htmlFile]);
  run('node', [path.join(ENGINE, 'render', 'capture.mjs'), htmlFile, segFile, '--fps', String(plan.fps || 30), '--size', plan.size || '1920x1080']);
  segmentPaths.push(segFile);
}

const listFile = path.join(PROJECT, 'render', 'segments.txt');
fs.writeFileSync(listFile, segmentPaths.join('\n') + '\n');

const assembled = path.join(PROJECT, 'render', 'assembled_silent.mp4');
run('node', [path.join(ENGINE, 'render', 'assemble.mjs'), listFile, assembled]);

console.log(`\nAssembled silent cut: ${assembled}`);
