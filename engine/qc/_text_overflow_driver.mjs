#!/usr/bin/env node
// engine/qc/_text_overflow_driver.mjs
// Internal helper for scene_plan_checks.py. Loads a built scene page in headless
// Chromium, samples window.TEXTS(t) at a few times across window.DUR (if the scene
// defines TEXTS at all), and reports any text bounding box that falls outside the
// 1920x1080 safe frame (with a margin). Prints one JSON line to stdout:
//   {"hasTexts": bool, "overflow": [{"t": number, "box": {...}}, ...]}
// Exits non-zero only on a hard internal error (missing module, page crash), not
// on finding overflow boxes -- that's reported in the JSON for the caller to judge.
import { chromium } from 'playwright-core';
import path from 'path';
import { fileURLToPath } from 'url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const CHROMIUM_PATH = '/opt/pw-browsers/chromium';
const CANVAS_W = 1920, CANVAS_H = 1080, MARGIN = 24;
const SAMPLE_COUNT = 5;

const [sceneFile, paramsJson] = process.argv.slice(2);
if (!sceneFile || !paramsJson) {
  console.error('usage: node _text_overflow_driver.mjs <sceneModulePath.mjs> <paramsJsonString>');
  process.exit(2);
}

let params;
try {
  params = JSON.parse(paramsJson);
} catch (e) {
  console.error(`bad params JSON: ${e.message}`);
  process.exit(2);
}

const mod = await import(sceneFile);
if (typeof mod.buildPage !== 'function') {
  console.error(`${sceneFile} does not export buildPage(params)`);
  process.exit(2);
}

let html;
try {
  html = mod.buildPage(params);
} catch (e) {
  console.error(`buildPage() threw: ${e.message}`);
  process.exit(2);
}

const browser = await chromium.launch({ executablePath: CHROMIUM_PATH, headless: true });
try {
  const page = await browser.newPage({ viewport: { width: CANVAS_W, height: CANVAS_H } });
  await page.setContent(html, { waitUntil: 'load', baseURL: 'file://' + path.dirname(sceneFile) + '/' });

  const hasTexts = await page.evaluate(() => typeof window.TEXTS === 'function');
  if (!hasTexts) {
    console.log(JSON.stringify({ hasTexts: false, overflow: [] }));
    await browser.close();
    process.exit(0);
  }

  const dur = await page.evaluate(() => window.DUR || 0);
  const overflow = [];
  for (let i = 0; i < SAMPLE_COUNT; i++) {
    const t = dur > 0 ? (dur * i) / (SAMPLE_COUNT - 1) : 0;
    const boxes = await page.evaluate(async (tt) => {
      const r = window.TEXTS(tt);
      return (r && typeof r.then === 'function') ? await r : r;
    }, t);
    for (const box of boxes || []) {
      // Every real engine/scenes/*.mjs module's window.TEXTS() emits {x0, y0, x1, y1} (a box's two
      // corners), e.g. archival-photo.mjs's caption box: { x0: 0, y0: H - 90, x1: W, y1: H - 90 + 64 }.
      // This driver used to read box.x/box.y/box.w/box.h instead -- fields NO real scene module has
      // ever actually emitted -- so every one of those lookups silently fell through to `?? 0`, the
      // overflow condition below was always comparing 0s, and this check had been an unconditional
      // PASS for every scene, in every project, since it was written. Found via a real end-to-end
      // test built for Task #33 (engine/qc/auto_correct.py's text-overflow correction): a
      // deliberately overflowing test scene was fed through this exact driver and reported ZERO
      // overflow, which is what exposed the field-name mismatch. Fixed by reading the fields the
      // real contract actually uses.
      const x0 = box.x0 ?? 0, y0 = box.y0 ?? 0, x1 = box.x1 ?? x0, y1 = box.y1 ?? y0;
      if (x0 < -MARGIN || y0 < -MARGIN || x1 > CANVAS_W + MARGIN || y1 > CANVAS_H + MARGIN) {
        overflow.push({ t, box });
      }
    }
  }
  console.log(JSON.stringify({ hasTexts: true, overflow }));
  await browser.close();
  process.exit(0);
} catch (e) {
  console.error(`driver error: ${e.message}`);
  await browser.close();
  process.exit(1);
}
