// The taxonomy view (change 049). A source with no concepts shows the terms inferred from it; one is described and given
// two synonyms, which are written to the file. Then a file with concepts is opened as a draft, so the taxonomy is read in
// the browser, and its concepts, the classes in them and the classes in no concept are read off the page. Prints one
// JSON line; the Python test judges it.
const { chromium } = require('playwright');
(async () => {
  const [url, clinic, shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  const errors = [], seen = {};
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(url);
  await page.waitForSelector('.ring-focus');
  await page.click('.view[data-view="taxonomy"]');
  await page.waitForSelector('.taxonomy-terms tbody tr');
  seen.terms = await page.$$eval('.taxonomy-terms tbody tr:not(.describe-row) th', t => t.map(x => x.textContent));
  await page.click('button[aria-label="Describe BookingLine"]');
  const form = page.locator('form[aria-label="Describe BookingLine"]');
  await form.locator('textarea[name="definition"]').fill('One item of a booking.');
  await form.locator('textarea[name="synonyms"]').fill('Order line\nBooking item\n');
  await form.locator('button[type="submit"]').click();
  await page.waitForFunction(() => [...document.querySelectorAll('.notice')].some(n => n.textContent.includes('Describe BookingLine')));
  seen.saved = await page.$$eval('.notice', n => n.map(x => x.textContent).find(t => t.includes('Describe BookingLine')));
  await page.waitForFunction(() => [...document.querySelectorAll('.taxonomy-terms tbody tr')].some(r => r.textContent.includes('One item of a booking.')));
  seen.rowAfter = await page.$$eval('.taxonomy-terms tbody tr[data-key="booking line"] > *', c => c.slice(0, 5).map(x => x.textContent).filter((_, i) => i !== 2));
  // A file with concepts, opened as a draft: its taxonomy is worked out in the browser.
  await page.setInputFiles('.title-row input[type="file"]', clinic);
  await page.waitForFunction(() => document.querySelector('.banner h1')?.textContent === 'Example clinic');
  await page.click('.view[data-view="taxonomy"]');
  await page.waitForSelector('.taxonomy-concepts tbody tr');
  seen.draftConcepts = await page.$$eval('.taxonomy-concepts tbody tr', rows => rows.map(r => [...r.children].map(c => c.textContent)));
  seen.draftLone = await page.$$eval('.taxonomy-lone li', l => l.map(x => x.textContent));
  seen.roles = await page.$$eval('#tree > li .tree-role', r => r.map(x => x.textContent.trim()));
  await page.click('.taxonomy-lone button');
  await page.waitForFunction(() => document.querySelector('.detail h2')?.textContent === 'Appointment');
  await page.click('.taxonomy-concepts tbody tr:first-child td:last-child button');
  await page.waitForFunction(() => document.querySelector('.detail h2')?.textContent === 'Scanner');
  // The subclass says which concept it falls into, and through which class.
  await page.focus('#search');
  await page.keyboard.type('MRI');
  await page.waitForSelector('#results li');
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => document.querySelector('.detail h2')?.textContent === 'MRI scanner');
  seen.place = (await page.textContent('.detail .place')).replace(/\s+/g, ' ').replace('Falls into', 'Falls into ').replace(/\s+/g, ' ').trim();
  if (shot) await page.screenshot({ path: shot, fullPage: true });
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
