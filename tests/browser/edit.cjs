// Opens an implementer's book in the page, reads the edit form its inputs filled, saves it unchanged and reports
// what it saw. Prints one JSON line; the Python test judges it.
const { chromium } = require('playwright');
(async () => {
  const [url, shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(url);
  await page.waitForSelector('.detail h2', { state: 'attached' });
  await page.focus('#search');
  await page.keyboard.type('retention');
  await page.waitForSelector('#results li');
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('Enter');
  await page.waitForSelector('form[data-operation="save-book"]');
  const seen = await page.$eval('form[data-operation="save-book"]', form => {
    const values = {};
    for (const input of form.querySelectorAll('input, textarea')) values[input.name] = input.value;
    return { values, notes: [...form.querySelectorAll('.note')].map(n => n.textContent) };
  });
  seen.forms = await page.$$eval('form.operation', forms => forms.map(f => f.dataset.operation));
  if (shot) await page.screenshot({ path: shot, fullPage: true });
  await page.click('form[data-operation="save-book"] button[type="submit"]');
  await page.waitForFunction(() => /^(Accepted|Refused)/.test(document.querySelector('form[data-operation="save-book"] .message')?.textContent || '')
                                   || /^(Accepted|Refused)/.test(document.querySelector('.notice')?.textContent || ''));
  seen.message = await page.evaluate(() => document.querySelector('.notice')?.textContent || document.querySelector('form[data-operation="save-book"] .message')?.textContent);
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})();
