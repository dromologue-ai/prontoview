// The taxonomy view (change 049). A source with no concepts shows the terms inferred from it; one is described and given
// two synonyms, which are written to the file. Then a file with concepts is opened as a draft, so the taxonomy is read in
// the browser, and its concepts, the classes in them and the classes in no concept are read off the page. Prints one
// JSON line; the Python test judges it.
const { press } = require('./bar.cjs');
const { chromium } = require('playwright');
(async () => {
  const [url, clinic, shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  const errors = [], seen = {};
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(url);
  await page.waitForSelector('.detail h2', { state: 'attached' });
  await press(page, 'view', '[data-perspective="vocabulary"]'); await press(page, 'view', '.view[data-view="outline"]');
  await page.waitForSelector('.taxonomy-terms tbody tr');
  seen.terms = await page.$$eval('.taxonomy-terms tbody tr[data-key] th', t => t.map(x => x.textContent));
  seen.serverLinks = await page.$$eval('.taxonomy-terms tr[data-key="booking"] .term-links li', l => l.map(x => { const c = x.cloneNode(true); c.querySelector('.name-link')?.remove(); return c.textContent; }));
  await page.click('button[aria-label="Describe BookingLine"]');
  const form = page.locator('form[aria-label="Describe BookingLine"]');
  await form.locator('textarea[name="definition"]').fill('One item of a booking.');
  await form.locator('textarea[name="synonyms"]').fill('Order line\nBooking item\n');
  await form.locator('button[type="submit"]').click();
  await page.waitForFunction(() => [...document.querySelectorAll('.notice')].some(n => n.textContent.includes('Describe BookingLine')));
  seen.saved = await page.$$eval('.notice', n => n.map(x => x.textContent).find(t => t.includes('Describe BookingLine')));
  await page.waitForFunction(() => [...document.querySelectorAll('.taxonomy-terms tbody tr')].some(r => r.textContent.includes('One item of a booking.')));
  seen.rowAfter = await page.$$eval('.taxonomy-terms tbody tr[data-key="booking line"] > *', c => [0, 1, 4, 5].map(i => c[i].textContent));
  // A link is named where it is shown, beside the class it starts from (change 052).
  await page.click('tr[data-key="booking"] button[aria-label="Name the link booking line"]');
  await page.fill('tr[data-key="booking"] form[aria-label="Name the link booking line"] input', 'has line');
  await page.click('tr[data-key="booking"] form[aria-label="Name the link booking line"] button[type="submit"]');
  await page.waitForFunction(() => [...document.querySelectorAll('.taxonomy-terms tr[data-key="booking"] .term-links li')].some(l => l.textContent.startsWith('has line to')));
  seen.named = await page.$$eval('.taxonomy-terms tr[data-key="booking"] .term-links li > button:first-child', b => b.map(x => x.textContent));
  // A file with concepts, opened as a draft: its taxonomy is worked out in the browser.
  await page.setInputFiles('.title-row input[type="file"]', clinic);
  await page.waitForFunction(() => document.querySelector('.banner h1')?.textContent === 'Example clinic');
  await press(page, 'view', '[data-perspective="vocabulary"]'); await press(page, 'view', '.view[data-view="outline"]');
  await page.waitForSelector('.taxonomy-concepts tbody tr');
  seen.draftConcepts = await page.$$eval('.taxonomy-concepts tbody tr:not(.letter-row)', rows => rows.map(r => [...r.children].map((c, i) => i < 3 ? c.textContent
    : [...c.querySelectorAll('.taxonomy-classes > li > button')].map(b => b.textContent).join(', ') + (c.lastChild?.nodeType === 3 ? c.lastChild.textContent : ''))));
  seen.draftLone = await page.$$eval('.taxonomy-lone > li > button:first-child', l => l.map(x => x.textContent));
  seen.draftLinks = await page.$$eval('.term-links li', l => l.map(x => { const c = x.cloneNode(true); c.querySelector('.name-link')?.remove(); return c.textContent; }));
  seen.loose = await page.$$eval('.taxonomy-loose li', l => l.map(x => x.textContent));
  seen.letters = await page.$$eval('.letter-index .letter', b => b.map(x => x.textContent));
  await page.click('.letter-index .letter[aria-label^="R:"]');
  await page.waitForFunction(() => document.querySelectorAll('.taxonomy-concepts tbody tr').length === 1);
  seen.lettered = await page.$$eval('.taxonomy-concepts tbody tr th', t => t.map(x => x.textContent));
  // The source list names the draft once, with none of its parts (change 066); the table's filter shows only its
  // concepts or only its classes, and the Vocabulary perspective's outline its taxonomy.
  const value = await page.$eval('#source', s => s.value);
  seen.parts = await page.$$eval('#source option', (o, v) => o.filter(x => x.value === v || x.textContent.startsWith('Example clinic')).map(x => x.textContent), value);
  await press(page, 'view', '.view[data-view="table"]');
  await page.waitForSelector('#class-filter:not([hidden])');
  seen.filter = await page.$$eval('#class-filter option', o => o.map(x => x.textContent));
  await page.selectOption('#class-filter', 'http://www.w3.org/2004/02/skos/core#Concept');
  await page.waitForFunction(() => document.body.classList.contains('table-view') && /concept/.test(document.querySelector('.table-count')?.textContent || ''));
  seen.concepts = await page.$$eval('#table tbody tr th', t => t.map(x => x.textContent));
  seen.conceptCount = await page.textContent('.table-count');
  await page.selectOption('#class-filter', 'http://www.w3.org/2002/07/owl#Class');
  await page.waitForFunction(() => /class/.test(document.querySelector('.table-count')?.textContent || ''));
  seen.classes = (await page.$$('#table tbody tr')).length;
  seen.classCount = await page.textContent('.table-count');
  await press(page, 'view', '[data-perspective="vocabulary"]'); await press(page, 'view', '.view[data-view="outline"]');
  await page.waitForFunction(() => document.body.classList.contains('taxonomy-view'));
  seen.backToTaxonomy = await page.$eval('#source', (s, v) => s.value === v, value);
  await page.click('.letter-index .letter:text-is("All")');
  await page.waitForSelector('.taxonomy-lone button');
  seen.roles = await page.$$eval('#tree > li .tree-role', r => r.map(x => x.textContent.trim()));
  await page.click('.taxonomy-lone button');
  await page.waitForFunction(() => document.querySelector('.detail h2')?.textContent === 'Appointment');
  await page.click('.taxonomy-concepts tbody tr:not(.letter-row) td:last-child button');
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
