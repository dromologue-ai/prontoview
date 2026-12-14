// A published site at the largest size `prontoview publish` allows (spec 011 V-17, change 045), opened in a real browser:
// how long the first view, a search, a new focus, the table and the check against the rules take. Prints one JSON line;
// the Python test holds each to its budget.
const { chromium } = require('playwright');
(async () => {
  const [url] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  const t0 = Date.now();
  await page.goto(url);
  await page.waitForFunction(() => document.querySelector('.ring-focus'), null, { timeout: 300000 });
  const first = Date.now() - t0;
  const t1 = Date.now();
  await page.fill('#search', 'Item 1234');


  await page.waitForFunction(() => document.querySelectorAll('#results li').length > 0, null, { timeout: 120000 });
  const search = Date.now() - t1;
  const t2 = Date.now();
  await page.click('#results li');
  await page.waitForFunction(() => document.querySelector('.ring-focus')?.textContent?.includes('1234'), null, { timeout: 120000 });
  const focus = Date.now() - t2;
  const t3 = Date.now();
  await page.getByRole('button', { name: 'Table', exact: true }).click();
  await page.waitForFunction(() => document.querySelectorAll('#table tbody tr').length > 10, null, { timeout: 120000 });
  const table = Date.now() - t3;
  const t4 = Date.now();
  await page.getByRole('button', { name: 'Check the data against the rules' }).click();
  await page.waitForFunction(() => /items checked/.test(document.body.innerText), null, { timeout: 120000 });
  const check = Date.now() - t4;
  const heap = await page.evaluate(() => (performance.memory || {}).usedJSHeapSize || 0);
  console.log(JSON.stringify({ first, search, focus, table, check, heap: Math.round(heap / 1e6), errors }));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
