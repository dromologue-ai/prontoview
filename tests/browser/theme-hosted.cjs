// The dark theme on a read-only host, as a visitor sees it (change 069, spec 005 P-10 and P-11): a data source mapped
// onto its ontology, whose picture is the radial one with its focus in green, scanned on every view with high contrast
// off and on; then Light chosen and kept in the visitor's browser alone. Prints one JSON line; the Python test judges it.
const { chromium } = require('playwright');
const { scan, everyView } = require('./contrast.cjs');
const { press } = require('./bar.cjs');

(async () => {
  const [url, password] = process.argv.slice(2);
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1400, height: 1000 }, colorScheme: 'dark',
                                            extraHTTPHeaders: password ? { 'X-Pronto-Preview': password } : {} });
  const page = await context.newPage();
  const errors = [], methods = new Set();
  page.on('pageerror', e => errors.push(String(e)));
  page.on('request', r => methods.add(r.method()));
  const out = {};
  await page.goto(url);
  await page.waitForSelector('#source option', { state: 'attached' });
  await page.selectOption('#source', 'shop-data');
  await page.waitForFunction(() => document.querySelector('.banner h1')?.textContent === 'Shop data');
  // Data opens on its graph (spec 017); the picture is a press away.
  await page.waitForSelector('.diagram-svg .dg-node');
  out.view = await page.textContent('.view-toggle .button-now');
  await press(page, 'view', '.view[data-view="picture"]');
  await page.waitForSelector('.ring-focus');
  out.layer = await page.$eval('.layer[aria-pressed="true"]', b => b.dataset.layer);
  out.focusShown = await page.isVisible('.ring-focus');
  out.views = await everyView(page);
  await page.click('.actions-toggle');
  await page.click('.actions-menu .toggle:not(.reset):not([data-theme])');
  await page.keyboard.press('Escape');
  out.highContrast = await everyView(page);
  await page.click('.actions-toggle');
  await page.click('.actions-menu [data-theme="light"]');
  await page.reload();
  await page.waitForSelector('#source option', { state: 'attached' });
  out.kept = await page.evaluate(() => [localStorage.getItem('prontoview.theme.v1'), document.documentElement.dataset.theme,
                                         getComputedStyle(document.body).backgroundColor]);
  out.methods = [...methods];
  out.errors = errors;
  console.log(JSON.stringify(out));
  await browser.close();
})();
