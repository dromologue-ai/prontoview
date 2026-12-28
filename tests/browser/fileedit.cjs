// Edits a file of the person's own in the page: adds a label, adds a new subclass, removes the label, then undoes the
// removal. Prints one JSON line of what it saw; the Python test reads the file and judges.
const { chromium } = require('playwright');
(async () => {
  const [url, shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  const errors = [], seen = {};
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  // Waits for the panel to say what happened to this change, by its own words, then reports them.
  const notice = async words => {
    await page.waitForFunction(w => [...document.querySelectorAll('.notice, .warning[role="alert"]')].some(n => n.textContent.includes(w)), words);
    return page.$$eval('.notice, .warning[role="alert"]', (nodes, w) => nodes.map(n => n.textContent).find(t => t.includes(w)), words);
  };
  await page.goto(url);
  await page.waitForSelector('.detail h2', { state: 'attached' });
  await page.focus('#search');
  await page.keyboard.type('Vessel');
  await page.waitForSelector('#results li');
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('Enter');
  await page.waitForSelector('form[aria-label="Add a statement"]', { state: 'attached' });
  await page.click('summary:text("Add a statement")');
  await page.fill('form[aria-label="Add a statement"] input[name="value"]', 'Ship');
  await page.click('form[aria-label="Add a statement"] button[type="submit"]');
  seen.added = await notice('Add a statement');
  seen.labels = await page.$$eval('.detail td span', s => s.map(x => x.textContent));
  await page.click('summary:text("Add a new term")');
  await page.fill('form[aria-label="Add a new term"] input[name="iri"]', 'https://example.org/onto#Barge');
  await page.fill('form[aria-label="Add a new term"] input[name="label"]', 'Barge');
  await page.click('form[aria-label="Add a new term"] button[type="submit"]');
  seen.created = await notice('Barge');
  seen.focus = await page.textContent('.detail h2');
  if (shot) await page.screenshot({ path: shot });
  await page.focus('#search'); await page.fill('#search', ''); await page.keyboard.type('Vessel');
  await page.waitForSelector('#results li'); await page.keyboard.press('ArrowDown'); await page.keyboard.press('Enter');
  await page.waitForFunction(() => !document.querySelector('.detail[aria-busy]') && document.querySelector('.detail .iri')?.textContent === 'https://example.org/onto#Vessel');
  await page.click('button[aria-label="Remove label: Ship"]');
  seen.removed = await notice('Remove label');
  await page.click('button:text("Undo the last change")');
  seen.undone = await notice('Undo the last change');
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})();
