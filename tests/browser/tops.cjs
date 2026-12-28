// The tops of the hierarchy in a published view (#51): the map's whole source and the outline, read by the page's own
// reading code. Prints one JSON line; the Python test compares it with what the server's reading gives for the same file.
const { press } = require('./bar.cjs');
const { chromium } = require('playwright');
(async () => {
  const [url] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  const errors = [], seen = {};
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(`${url}#source=shop&layer=ontology&view=map`);
  await page.waitForSelector('#map[data-perspective="hierarchy"] .map-label');
  seen.map = await page.$$eval('.map-label', l => l.map(x => (x.getAttribute('title') || '').replace(/: [0-9,]+ terms?$/, '')).sort());
  await press(page, 'view', '.view[data-view="outline"]');
  await page.waitForSelector('#tree > li');
  seen.outline = await page.$$eval('#tree > li', l => l.map(x => x.querySelector('.tree-label')?.textContent || ''));
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
