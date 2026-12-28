// Take the README's pictures of the wizard's pantry rota (spec 012 R-17, change 072), in the theme given: the Links
// perspective on Shift, the rules said in plain words, and the sample records checked against the rules. Each picture is
// 1400 by 1260 CSS pixels at twice the density, the size of the window it is taken in (change 082), so a reader sees the bar, the view and,
// where the picture is about them, the details or the panel of the data (change 093). Run by tools/readme_pictures.py, which serves the rota; prints one JSON line naming what it wrote.
const { chromium } = require('playwright');
const { opened, details } = require('../tests/browser/bar.cjs');

const SHIFT = encodeURIComponent('https://example.org/pantry#Shift');

(async () => {
  const [url, scheme, folder] = process.argv.slice(2);
  const suffix = scheme === 'dark' ? '-dark' : '';
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1400, height: 1260 }, deviceScaleFactor: 2, colorScheme: scheme });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  await page.goto(url);
  await page.waitForFunction(() => document.querySelector('.banner h1')?.textContent);
  const go = async hash => {
    await page.evaluate(h => { location.hash = h; }, hash);
    await page.waitForTimeout(1500);
  };
  // Nothing hovered or focused, and the page at its top, so no picture shows a state the reader did not ask for.
  const settle = async () => {
    await page.mouse.move(2, 1258);
    await page.evaluate(() => { document.activeElement?.blur(); window.scrollTo(0, 0); });
    await page.waitForTimeout(400);
  };
  const written = [];
  const take = async name => {
    await settle();
    const path = `${folder}/pantry-${name}${suffix}.png`;
    await page.screenshot({ path, fullPage: true, clip: { x: 0, y: 0, width: 1400, height: 1260 } });
    written.push(path);
  };

  await go(`source=pantry-rota.ttl&perspective=links&focus=${SHIFT}`);
  await page.waitForSelector('#diagram .dg-node');
  await details(page);
  await page.click('.diagram-fit');
  await take('focus');

  await page.click('.details-toggle');
  await go(`source=pantry-rota.ttl&perspective=rules&view=outline&focus=${SHIFT}`);
  for (const shape of ['The rules of Shift', 'The rules of Volunteer']) await page.click(`summary:has-text("${shape}")`);
  await take('rules');

  await go('source=pantry-rota-records.ttl&layer=data&view=table');
  await opened(page, 'about');
  await page.click('button:has-text("Check the data against the rules")');
  await page.waitForSelector('text=Items that do not meet a rule');
  await take('data');

  await browser.close();
  console.log(JSON.stringify({ written, errors }));
  process.exit(errors.length ? 1 : 0);
})();
