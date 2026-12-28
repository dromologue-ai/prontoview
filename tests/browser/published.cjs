// A static site written by `prontoview publish` (change 027), served by a plain file server: the page opens the published
// sources, reads the data against its ontology, finds the two planted faults, refuses to change a published source, and
// asks the host for nothing but the files. Prints one JSON line; the Python test judges it.
const { opened } = require('./bar.cjs');
const { chromium } = require('playwright');
(async () => {
  const [url, shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  const errors = [], asked = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('request', r => asked.push(`${r.method()} ${new URL(r.url()).pathname}`));
  await page.goto(url);
  await page.waitForFunction(() => document.querySelector('.banner h1')?.textContent);
  const seen = { first: await page.textContent('.banner h1') };
  // Change 067: a site that names no home of its own gets a brand that is not a link.
  seen.brand = await page.$eval('.site-header .brand', b => ({ tag: b.tagName, href: b.getAttribute('href') }));
  seen.sources = await page.$$eval('select#source option', o => o.filter(x => !x.value.includes('\u001f')).map(x => x.textContent));
  await page.selectOption('select', { label: 'First draft' });
  await page.waitForFunction(() => document.querySelector('.banner h1')?.textContent === 'First draft');
  seen.eyebrow = (await page.textContent('.banner .eyebrow') || '').trim();
  await opened(page, 'about');
  await page.getByRole('button', { name: 'Check the data against the rules' }).click();
  await page.waitForFunction(() => document.body.innerText.includes('do not.'));
  const text = await page.evaluate(() => document.body.innerText);
  seen.summary = (text.match(/\d+ of \d+ items checked[^\n]*/) || [''])[0];
  seen.problems = ['An action has at most one owner.', 'An action is open, done or dropped.'].filter(m => text.includes(m));
  seen.downloadHidden = await page.$eval('body', () => [...document.querySelectorAll('button')].filter(b => !b.hidden && /Delete this draft/.test(b.textContent)).length === 0);
  // Nothing of a published source is kept: neither in the database of drafts (change 087) nor in the store before it.
  seen.stored = await page.evaluate(() => localStorage.getItem('prontoview.drafts.v1') || new Promise((resolve, reject) => {
    const r = indexedDB.open('prontoview'); r.onerror = () => reject(r.error);
    r.onsuccess = () => { const all = r.result.transaction('drafts').objectStore('drafts').getAll(); all.onsuccess = () => resolve(all.result.length ? all.result : null); };
  }));
  if (shot) await page.screenshot({ path: shot });
  seen.errors = errors;
  seen.asked = asked.filter(a => !a.includes('/static/'));
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
