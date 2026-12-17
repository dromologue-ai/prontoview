// A focus answered after a later one was asked is dropped, so the term the person opened, and anything they began in
// its panel, stays as they left it (spec 005 V-18, change 048); so does the Create panel (change 054). Given `create`
// instead of a term, it opens the Create panel. Prints one JSON line.
const { chromium } = require('playwright');
(async () => {
  const [base, token, iri] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  await page.goto(`${base}/?token=${token}`);
  await page.waitForFunction(() => document.querySelector('.ring-focus'));
  await page.waitForSelector('#source option[value="records"]', { state: 'attached' });
  // The source's start point is asked for, and answered slowly, before the person opens a term of their own.
  const asked = page.waitForRequest(r => /\/api\/focus\?source=records&/.test(r.url()));
  await page.selectOption('#source', 'records');
  await asked;
  if (iri === 'create') {
    // The person asks to create a source of their own instead: the Create panel stays (change 054).
    await page.click('.actions-toggle'); await page.click('.title-row .action');
    await page.waitForSelector('.card[data-kind="vocabulary"]');
    await page.waitForTimeout(3000);  // longer than the planted slow answer
    const shown = await page.$$eval('.detail h2', h => h.map(x => x.textContent));
    console.log(JSON.stringify({ shown, busy: !!(await page.$('.detail[aria-busy]')), errors }));
    await browser.close();
    return;
  }
  await page.focus('#search'); await page.keyboard.type('Bea');
  await page.waitForSelector('#results li'); await page.keyboard.press('ArrowDown'); await page.keyboard.press('Enter');
  await page.waitForFunction(i => !document.querySelector('.detail[aria-busy]') && document.querySelector('.detail .iri')?.textContent === i, iri);
  await page.$eval('.detail .iri', n => n.setAttribute('data-begun', ''));
  await page.waitForTimeout(3000);  // longer than the planted slow answer
  const shown = await page.textContent('.detail .iri');
  const kept = await page.$$eval('.detail .iri[data-begun]', n => n.length === 1);
  console.log(JSON.stringify({ shown, kept, errors }));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
