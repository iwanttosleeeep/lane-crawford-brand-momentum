/** Render the existing local dashboard card and HTML deck; never run analysis.
 * Requires playwright and a Chromium browser. Optional PRESENTATION_CHROME_PATH
 * selects an installed browser; NODE_PATH can locate an existing dependency bundle.
 */
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const executablePath = process.env.PRESENTATION_CHROME_PATH;
const browser = await chromium.launch({ headless: true, ...(executablePath ? { executablePath } : {}) });
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1100 }, deviceScaleFactor: 2, colorScheme: 'light', reducedMotion: 'reduce' });
  const failures = [];
  page.on('pageerror', error => failures.push(error.message));
  await page.goto(pathToFileURL(path.join(root, 'docs/dashboard/index.html')).href);
  await page.locator('#matrix svg').waitFor();
  await page.evaluate(() => document.fonts.ready);
  // Capture the actual authored card, including its current caution legend.
  await page.locator('#matrix').screenshot({ path: path.join(root, 'presentation/dashboard_scatter.png') });
  const groups = await page.locator('.bm-quad h3 b').allTextContents();
  if (JSON.stringify(groups) !== JSON.stringify(['4','11','8','7'])) throw Error('Watchlist counts drifted: '+groups);
  await page.selectOption('#brand-select', 'aesop');
  if (!(await page.locator('.bm-warn').innerText()).includes('Treat its group as unknown')) throw Error('Missing topic warning');
  await page.selectOption('#brand-select', 'fortnum-mason');
  if (!(await page.locator('[data-draw="brand-facts"]').innerText()).includes('not calibrated Ridge uncertainty')) throw Error('Missing interval qualification');
  await page.locator('summary').click();
  if (!(await page.locator('details').innerText()).includes('one plus the window mean')) throw Error('Missing target interpretation');
  console.log('Dashboard: groups, selection, source warning, uncertainty and expanded definitions passed.');
  await page.goto(pathToFileURL(path.join(root, 'presentation/index.html')).href);
  await page.evaluate(() => document.fonts.ready);
  const count = await page.locator('.stage > section').count();
  if (count !== 14) throw Error('Expected 14 slides');
  // Font loading is part of preserving the original design.
  const fonts = await page.evaluate(() => ({
    title: document.fonts.check('600 88px "Cormorant Garamond"'),
    body: document.fonts.check('400 29px "DM Sans"'),
    loadedFaces: [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family)
  }));
  console.log('Fonts:', JSON.stringify(fonts));
  if (!fonts.title || !fonts.body || !['Cormorant Garamond', 'DM Sans'].every(f => fonts.loadedFaces.includes(f))) {
    throw Error('Presentation fonts did not load; do not export a fallback-font deck.');
  }
  const output = path.join(root, 'presentation/Brand_Momentum_Presentation.pdf');
  await page.pdf({ path: output, printBackground: true, preferCSSPageSize: true });
  if (failures.length) throw Error('Page errors: '+failures.join('; '));
  console.log('Rendered 14-slide PDF and current dashboard screenshot.');
} finally { await browser.close(); }
