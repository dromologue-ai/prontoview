// Opening RDF/XML and JSON-LD files in the browser (change 088): each file is opened, and what the page then downloads as
// Turtle, or the reason it gives for not opening it, is noted, with every script and address asked for. One JSON line.
const { chromium } = require('playwright');
const { basename } = require('path');
const { readFileSync } = require('fs');
(async () => {
  const [url, ...files] = process.argv.slice(2);
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1400, height: 1000 }, extraHTTPHeaders: { 'X-Pronto-Preview': process.env.PREVIEW || '' } });
  const page = await context.newPage();
  page.setDefaultTimeout(15000);
  const seen = { files: {}, before: [], asked: [], errors: [] };
  page.on('pageerror', e => seen.errors.push(String(e)));
  page.on('request', r => seen.asked.push(r.url()));
  await page.goto(url); await page.waitForSelector('.detail:not([aria-busy]) h2', { state: 'attached' });
  seen.before = seen.asked.filter(a => a.endsWith('formats.js'));
  const open = async file => {
    const picked = () => page.$eval('#source', n => n.value);
    const before = await picked();
    await page.evaluate(() => { for (const n of document.querySelectorAll('.status')) n.textContent = ''; });
    await page.setInputFiles('input[aria-label="Choose a file to open"]', file);
    const said = await page.waitForFunction(was => {
      const now = document.querySelector('#source').value;
      return [...document.querySelectorAll('.status')].map(n => n.textContent).find(t => t.startsWith('Not opened')) || (now !== was && now);
    }, before).then(h => h.jsonValue()).catch(e => { throw new Error(`${file}: ${e.message}`); });
    if (said.startsWith('Not opened')) return { refused: said };
    await page.waitForFunction(() => !document.querySelector('[data-action="download"]').hidden && document.querySelector('.detail:not([aria-busy]) h2'));
    const kept = page.waitForEvent('download');
    await page.click('.actions-toggle'); await page.selectOption('.download-as', 'Turtle'); await page.click('[data-action="download"]');
    const text = readFileSync(await (await kept).path(), 'utf8');
    return { text };
  };
  // Planted: the reader cannot be loaded, which the page must say, and a second try, once it can, must work.
  await page.route('**/formats.js*', r => r.abort());
  seen.unloaded = await open(files[0]);
  await page.unroute('**/formats.js*');
  for (const file of files) seen.files[basename(file)] = await open(file);
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(error => { console.error(error); process.exit(1); });
