// An item edited from its page in the data reading (change 082): the form saves to the person's own file, and the page
// of the same item is shown again with the new value and the notice, still in the data reading. Prints one JSON line.
const { chromium } = require('playwright');
(async () => {
  const [url, iri] = process.argv.slice(2);
  const browser = await chromium.launch(), page = await browser.newPage(), errors = [], seen = {};
  page.setDefaultTimeout(30000);
  page.on('pageerror', e => errors.push(String(e)));
  await page.goto(`${url}#${new URLSearchParams({ source: 'people', view: 'item', focus: iri })}`);
  await page.waitForSelector('#data-pane summary:text("Edit this item")');
  const read = () => page.evaluate(() => ({ heading: document.querySelector('#data-pane h2').textContent, reading: document.body.classList.contains('data-reading'),
    facts: [...document.querySelectorAll('.facts dt')].map(t => [t.textContent, t.nextElementSibling.textContent]), notice: document.querySelector('#data-pane .notice')?.textContent || '' }));
  seen.before = await read();
  await page.click('#data-pane summary:text("Edit this item")');
  await page.selectOption('form[aria-label="Edit this item"] select[name$="#role"]', 'member');
  await page.click('form[aria-label="Edit this item"] button[type="submit"]');
  await page.waitForFunction(() => document.querySelector('#data-pane .notice') && !document.querySelector('#data-pane[aria-busy]'));
  seen.after = await read();
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
