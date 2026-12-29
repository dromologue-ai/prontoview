// Opens ProntoView's own site as a visitor would (change 066): the viewer opens the Dromologue ontology first (change 101), the list names each
// example once, and the example's Data switch opens its records (issue #52). The hierarchy map of the whole source shows
// its clusters, not one (issue #51). Prints one JSON line of what it saw, with the time each step took.
const { press } = require('./bar.cjs');
const { chromium } = require('playwright');
(async () => {
  const url = process.argv[2];
  const browser = await chromium.launch(); const page = await browser.newPage({ viewport: { width: 1400, height: 900 } });
  const errors = []; page.on('console', m => m.type() === 'error' && errors.push(m.text())); page.on('pageerror', e => errors.push(String(e)));
  const seen = {};
  let start = Date.now();
  await page.goto(url);
  await page.waitForSelector('.detail:not([aria-busy]) h2', { state: 'attached', timeout: 60000 });
  await page.waitForSelector('#diagram:not([aria-busy])', { timeout: 60000 });
  seen.first = Date.now() - start;
  seen.banner = await page.textContent('.banner h1');
  seen.options = await page.$$eval('#source option', o => o.map(x => x.textContent));
  seen.focus = await page.textContent('.detail h2');
  seen.groups = await page.$$eval('#source optgroup', g => g.map(x => x.label));
  seen.layers = await page.$$eval('.layer', b => b.map(x => x.textContent));
  // The whole source's hierarchy map: one tile for each cluster.
  await press(page, 'view', '[data-perspective="hierarchy"]');
  await press(page, 'view', '.view[data-view="map"]');
  await page.waitForSelector('#map[data-perspective="hierarchy"] .map-label', { timeout: 60000 });
  seen.clusters = await page.$$eval('.map-label', l => l.length);
  // The records: the example's own Data switch, not another source.
  start = Date.now();
  await press(page, 'view', '.layer[data-layer="data"]');
  await page.waitForFunction(() => document.querySelector('.layer[aria-pressed="true"]')?.dataset.layer === 'data', null, { timeout: 60000 });
  await page.waitForSelector('.data-panel:not([hidden])', { state: 'attached', timeout: 60000 });
  await page.waitForSelector('.detail:not([aria-busy])', { state: 'attached', timeout: 60000 });
  seen.records = Date.now() - start;
  seen.panel = (await page.textContent('.data-panel')).replace(/\s+/g, ' ').trim();
  // Change 067: the ProntoView title in the masthead is a link back to the site's front page.
  seen.brand = await page.$eval('.site-header .brand', b => ({ tag: b.tagName, href: b.getAttribute('href') }));
  await Promise.all([page.waitForURL(u => !u.pathname.includes('/viewer/')), page.click('.site-header .brand-word')]);
  seen.landed = { path: new URL(page.url()).pathname, heading: await page.textContent('h1') };
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})();
