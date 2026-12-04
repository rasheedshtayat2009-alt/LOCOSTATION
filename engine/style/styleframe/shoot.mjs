// Shoots the LOCOSTATION style frame: opens styleframe/index.html in headless
// Chromium (via playwright-core) at 1920x1080 and screenshots it to
// styles-draft/locostation-railway/styleframe.jpg.
//
// This is a small, purpose-built script — not a copy of
// vendor/lemo-opuscar/core/render/video.mjs's render(t)-per-frame pipeline,
// which this single-still task doesn't need. Only the general idea (headless
// Chrome screenshots a page) is shared with that reference.
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { chromium } from 'playwright-core';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const htmlPath = path.join(__dirname, 'index.html');
const outPath = path.resolve(__dirname, '../../../styles-draft/locostation-railway/styleframe.jpg');

const CHROME_CANDIDATES = [
  process.env.PLAYWRIGHT_CHROME,
  '/opt/pw-browsers/chromium-1243/chrome-linux64/chrome',
].filter(Boolean);

const executablePath = CHROME_CANDIDATES.find(p => fs.existsSync(p));
if (!executablePath) {
  console.error('No Chromium executable found. Checked:', CHROME_CANDIDATES);
  process.exit(1);
}

fs.mkdirSync(path.dirname(outPath), { recursive: true });

const browser = await chromium.launch({
  executablePath,
  args: ['--no-sandbox', '--font-render-hinting=none', '--force-color-profile=srgb'],
});

try {
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  await page.goto('file://' + htmlPath, { waitUntil: 'load' });
  // give web fonts a moment to finish rasterizing (document.fonts.ready) before the shot
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(150);
  await page.screenshot({ path: outPath, type: 'jpeg', quality: 92 });
  console.log('Wrote', outPath);
} finally {
  await browser.close();
}
