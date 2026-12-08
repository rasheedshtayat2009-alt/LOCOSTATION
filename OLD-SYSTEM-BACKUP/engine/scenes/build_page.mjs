#!/usr/bin/env node
// engine/scenes/build_page.mjs
// CLI: node build_page.mjs <sceneType> <paramsJsonFile> <outHtmlPath>
// Dynamically imports ./<sceneType>.mjs, reads params from the given JSON file, calls its
// buildPage(params), and writes the resulting HTML document to outHtmlPath.
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const HERE = path.dirname(fileURLToPath(import.meta.url));

function usageExit(msg) {
  if (msg) console.error(msg);
  console.error('usage: node build_page.mjs <sceneType> <paramsJsonFile> <outHtmlPath>');
  console.error('  sceneType: one of the .mjs files in engine/scenes/ (without extension), e.g. fullscreen-footage');
  process.exit(2);
}

const [sceneType, paramsPath, outPath] = process.argv.slice(2);
if (!sceneType || !paramsPath || !outPath) usageExit();

const modulePath = path.join(HERE, `${sceneType}.mjs`);
if (!fs.existsSync(modulePath)) {
  usageExit(`no such scene type: "${sceneType}" (looked for ${modulePath})`);
}
if (!fs.existsSync(paramsPath)) {
  usageExit(`params JSON file not found: ${paramsPath}`);
}

let params;
try {
  params = JSON.parse(fs.readFileSync(paramsPath, 'utf8'));
} catch (e) {
  usageExit(`could not parse ${paramsPath} as JSON: ${e.message}`);
}

const mod = await import(`./${sceneType}.mjs`);
if (typeof mod.buildPage !== 'function') {
  usageExit(`${modulePath} does not export a buildPage(params) function`);
}

let html;
try {
  html = mod.buildPage(params);
} catch (e) {
  console.error(`buildPage() threw for scene type "${sceneType}": ${e.message}`);
  process.exit(1);
}

fs.mkdirSync(path.dirname(path.resolve(outPath)), { recursive: true });
fs.writeFileSync(outPath, html, 'utf8');
console.log(`wrote ${path.resolve(outPath)} (${html.length} bytes)`);
