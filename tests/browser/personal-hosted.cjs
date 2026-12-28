// On a read-only host (spec 005 V-38, change 053) a visitor's marks are kept in their browser, outlive a reload, and
// download as the same file the local server keeps; the host receives nothing but GET requests. Prints one JSON line.
const fs = require('fs');
const { details } = require('./bar.cjs');
const { chromium } = require('playwright');
(async () => {
  const [url, password] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ acceptDownloads: true, extraHTTPHeaders: { 'X-Pronto-Preview': password } });
  const errors = [], writes = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('request', r => { if (r.method() !== 'GET') writes.push(r.method()); });
  const seen = {};
  await page.goto(url);
  await page.waitForFunction(() => document.querySelector('.detail h2') && document.querySelector('.detail h2'));
  const term = await page.textContent('.detail h2');
  await details(page);
  await page.click('.detail .personalise summary');
  seen.where = await page.textContent('.personal-form [role="status"]');
  await page.fill('.personal-form input[name="tags"]', 'mine');
  await page.fill('.personal-form textarea[name="note"]', 'Seen on the hosted view.');
  await page.click('.personal-form button[type="submit"]');
  await page.waitForSelector('.detail .marks');
  await page.reload();
  await page.waitForFunction(t => document.querySelector('.detail h2')?.textContent === t, term);
  await details(page);
  await page.waitForSelector('.detail .marks');
  seen.kept = await page.textContent('.detail .marks');
  await page.click('.actions-toggle');
  // Every word the page shows about these, menu included, says annotations and never marks (change 063); "mark" as a verb, as the key's
  // "∪, ∩ and ¬ mark union", is left alone.
  seen.menuItem = (await page.textContent('[data-action="marks"]')).trim();
  seen.saidMarks = await page.evaluate(() => {
    for (const d of document.querySelectorAll('details')) d.open = true;  // folded words count too
    const said = [document.body.innerText];
    for (const n of document.querySelectorAll('[aria-label], [title]')) said.push(n.getAttribute('aria-label') || '', n.getAttribute('title') || '');
    return said.join('\n').split('\n').filter(line => /\b(my|your|the|of|no|carries)\s+marks?\b|^\s*marks?\b/i.test(line));
  });
  const [download] = await Promise.all([page.waitForEvent('download'), page.click('[data-action="marks"]')]);
  seen.download = { name: download.suggestedFilename(), file: JSON.parse(fs.readFileSync(await download.path(), 'utf8')) };
  seen.writes = writes; seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
