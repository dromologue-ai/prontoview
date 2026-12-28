// A graph and the ontology it names (spec 017 GF-09), on a page that only shows: the hosted graph has no form to change it;
// the same file opened in the browser before its ontology is read on its own, says which ontology it names, and once that
// is open is checked against it when asked. Prints one JSON line; the Python test judges it.
const { chromium } = require('playwright');
const { opened, closed, press, details } = require('./bar.cjs');
(async () => {
  const [url, graph, ontology, password] = process.argv.slice(2);
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1400, height: 1000 }, extraHTTPHeaders: { 'X-Pronto-Preview': password } });
  const page = await context.newPage();
  const seen = { errors: [], methods: [] };
  page.on('pageerror', e => seen.errors.push(String(e)));
  page.on('request', r => { if (r.url().startsWith('http') && r.method() !== 'GET') seen.methods.push(r.method()); });
  const still = () => page.waitForFunction(() => document.querySelector('.detail h2') && !document.querySelector('.detail[aria-busy], #diagram[aria-busy]'));
  const choose = async (file, title) => {
    await page.setInputFiles('input[aria-label="Choose a file to open"]', file);
    await page.waitForFunction(t => document.querySelector('.banner h1')?.textContent === t, title); await still();
  };
  const forms = () => page.$$eval('.detail .edit-forms, .detail .add-property, .detail .remove-thing, .detail button[aria-label^="Change "], .detail button.remove', n => n.length);
  const named = async () => { await opened(page, 'about'); const text = await page.$$eval('.masthead, .bar, .menu-panel, .banner', n => n.map(x => x.textContent).join(' ')); await closed(page, 'about'); return text; };
  await page.goto(url);
  await page.waitForSelector('.diagram-svg .dg-node'); await still();
  await details(page);
  seen.hosted = { view: await page.textContent('.view-toggle .button-now'), forms: await forms(), nodes: await page.$$eval('.diagram-svg .dg-node', n => n.length) };
  await choose(graph, 'harbour');
  await details(page);
  seen.alone = { forms: await forms(), said: await named(), offered: await page.$$('.use-ontology').then(n => n.length) };
  await choose(ontology, 'Harbour terms');
  await page.selectOption('#source', 'draft:harbour'); await page.waitForFunction(() => document.querySelector('.banner h1')?.textContent === 'harbour'); await still();
  const panel = await page.$eval('.use-ontology', n => n.closest('[data-panel]')?.dataset.panel || n.closest('[id]')?.id);
  seen.panel = panel;
  await opened(page, 'about');
  seen.button = await page.textContent('.use-ontology');
  await page.click('.use-ontology');
  await page.waitForFunction(() => !document.querySelector('.use-ontology')); await still();
  seen.after = await named();
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(error => { console.error(error); process.exit(1); });
