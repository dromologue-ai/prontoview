// Opens ProntoView's own site as a visitor would (change 066): the viewer opens Calderbank first, the list names each
// family once, and its records open. Prints one JSON line of what it saw, with the time each step took.
const { chromium } = require('playwright');
(async () => {
  const url = process.argv[2];
  const browser = await chromium.launch(); const page = await browser.newPage({ viewport: { width: 1400, height: 900 } });
  const errors = []; page.on('console', m => m.type() === 'error' && errors.push(m.text())); page.on('pageerror', e => errors.push(String(e)));
  const seen = {};
  let start = Date.now();
  await page.goto(url);
  await page.waitForSelector('.detail:not([aria-busy]) h2', { timeout: 60000 });
  await page.waitForSelector('#diagram:not([aria-busy])', { timeout: 60000 });
  seen.first = Date.now() - start;
  seen.banner = await page.textContent('.banner h1');
  seen.options = await page.$$eval('#source option', o => o.map(x => x.textContent));
  seen.groups = await page.$$eval('#source optgroup', g => g.map(x => x.label));
  const records = await page.$eval('#source', s => [...s.options].find(o => /^Calderbank records/.test(o.textContent)).value);
  start = Date.now();
  await page.selectOption('#source', records);
  await page.waitForFunction(() => /^Calderbank records/.test(document.querySelector('.banner h1')?.textContent || ''), null, { timeout: 60000 });
  await page.waitForSelector('.detail:not([aria-busy])', { timeout: 60000 });
  seen.records = Date.now() - start;
  seen.eyebrow = await page.textContent('.banner .eyebrow');
  // Change 067: the ProntoView title in the masthead is a link back to the site's front page.
  seen.brand = await page.$eval('.site-header .brand', b => ({ tag: b.tagName, href: b.getAttribute('href') }));
  await Promise.all([page.waitForURL(u => !u.pathname.includes('/viewer/')), page.click('.site-header .brand-word')]);
  seen.landed = { path: new URL(page.url()).pathname, heading: await page.textContent('h1') };
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})();
