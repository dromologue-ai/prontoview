// A term the person opens while a source is still opening keeps the focus (spec 005 V-18). Prints one JSON line.
const { chromium } = require('playwright');
(async () => {
  const [base, token, iri] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  await page.goto(`${base}/?token=${token}`);
  await page.waitForFunction(() => document.querySelector('.detail h2'));
  await page.waitForSelector('#source option[value="records"]', { state: 'attached' });
  await page.selectOption('#source', 'records');
  await page.waitForSelector('.layer-line', { state: 'attached' });
  await page.focus('#search'); await page.keyboard.type('Bea');
  await page.waitForSelector('#results li'); await page.keyboard.press('ArrowDown'); await page.keyboard.press('Enter');
  await page.waitForFunction(i => document.querySelector('.detail .iri')?.textContent === i, iri);
  await page.waitForTimeout(3000);  // longer than the planted slow opening
  const shown = await page.textContent('.detail .iri');
  console.log(JSON.stringify({ shown, errors }));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
