// Drives ProntoView's page in a real browser: search by keyboard, the picture and its text twin in step, the tree
// by keyboard, and source text shown as text. Prints one JSON line of what it saw; the Python test judges it.
const { press } = require('./bar.cjs');
const { chromium } = require('playwright');
(async () => {
  const [url, shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 860 } });
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(url);
  // A file of data opens on its graph (spec 017); the picture is a press away.
  await page.waitForSelector('.diagram-svg .dg-node');
  await press(page, 'view', '.view[data-view="picture"]');
  await page.waitForSelector('.ring-focus');
  const seen = { renderer: await page.getAttribute('#picture', 'data-renderer') };
  await page.focus('#search');
  await page.keyboard.type('orchard');
  await page.waitForSelector('#results li');
  seen.expanded = await page.getAttribute('#search', 'aria-expanded');
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => document.querySelector('.ring-focus')?.textContent.includes('Orchard'));
  seen.focus = await page.textContent('.ring-focus');
  seen.picture = await page.$$eval('.ring-node', nodes => nodes.map(n => n.dataset.key).sort());
  seen.twin = await page.$$eval('#twin button', nodes => nodes.map(n => n.dataset.key).sort());
  seen.injected = await page.evaluate(() => document.querySelectorAll('#app script, #app img, #app iframe').length);
  seen.shapes = await page.$$eval('.detail .shape', cards => cards.map(c => c.querySelector('h3').textContent));
  seen.rules = await page.$$eval('.detail .shape li', items => items.map(i => i.textContent));
  // The tree is the outline, a visualisation of its own since change 060.
  await press(page, 'view', '.view[data-view="outline"]');
  await page.click('[role="treeitem"]');
  await page.keyboard.press('ArrowDown');
  seen.treeFocus = await page.evaluate(() => document.activeElement?.getAttribute('role'));
  if (shot) await page.screenshot({ path: shot });
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})();
