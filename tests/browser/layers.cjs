// The ontology and its data, apart, on a read-only host as a visitor to the hosted site sees them. First a data source
// the host has mapped onto its ontology: the layer switch, the items by class, and the check against the rules. Then
// the visitor maps the same data file onto the host's ontology in the browser, and again onto a draft of that ontology
// opened from the computer: the three checks must read the same. Every write stays in the browser: the host must see
// only GET requests. Prints one JSON line; the Python test judges it.
const { press } = require('./bar.cjs');
const { chromium } = require('playwright');
(async () => {
  const [url, password, ontologyFile, dataFile, shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1400, height: 1000 },
                                            extraHTTPHeaders: password ? { 'X-Pronto-Preview': password } : {} });
  const page = await context.newPage();
  const errors = [], writes = [], seen = {};
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('request', r => { if (r.method() !== 'GET') writes.push(`${r.method()} ${r.url()}`); });
  const text = sel => page.$eval(sel, n => n.textContent.trim());
  const texts = sel => page.$$eval(sel, ns => ns.map(n => n.textContent.trim()));
  const rows = async () => {
    await page.waitForTimeout(200);
    await page.waitForFunction(() => /shown|No |no data/.test(document.querySelector('#table .note[role="status"]')?.textContent || ''));
    return page.$$eval('.terms tbody tr', trs => trs.map(tr => [...tr.children].map(c => c.textContent.trim()).slice(0, 2)));
  };
  const check = async () => {
    await press(page, 'about', '.data-panel button:text("Check the data against the rules")');
    await page.waitForFunction(() => /meet every rule/.test(document.querySelector('.check-result')?.textContent || ''));
    return { said: await text('.check-result > p'), failing: await texts('.check-result .failing li'),
             commonest: await texts('.check-result h3 + ul:not(.failing) li') };
  };
  const look = async () => ({
    eyebrow: await text('.banner .eyebrow'), layers: await texts('.layers .layer'),
    pressed: await page.getAttribute('.layer[aria-pressed="true"]', 'data-layer'),
    panel: await text('.data-panel h2'), classes: await texts('.class-counts li'),
    warnings: await texts('.data-panel > .warning'), view: await page.getAttribute('.view[aria-pressed="true"]', 'data-view'),
    focus: await page.textContent('.ring-focus'),
    rows: await (async () => { await press(page, 'view', '.view[data-view="table"]'); return rows(); })(), check: await check() });
  const item = async label => {
    if (!(await page.isVisible(`.terms tbody th button:text("${label}")`))) { await press(page, 'view', '.view[data-view="table"]'); await rows(); }
    await page.click(`.terms tbody th button:text("${label}")`);
    await page.waitForFunction(l => document.querySelector('.detail h2')?.textContent === l, label);
    return { line: await text('.detail .layer-line'), conformance: await texts('.detail .conformance p, .detail .conformance li') };
  };

  await page.goto(url);
  await page.waitForSelector('#source option', { state: 'attached' });
  // The ontology alone: no layer switch, and a way to map data onto it.
  await page.selectOption('#source', 'shop');
  await page.waitForFunction(() => document.querySelector('.banner h1')?.textContent === 'Shop');
  seen.ontologyAlone = { switchShown: await page.$eval('.layers', l => !l.hidden), map: await page.$eval('[data-action="map"]', b => !b.hidden),
                         picker: await texts('#source optgroup') };
  seen.groups = await page.$$eval('#source optgroup', gs => gs.map(g => g.label));
  seen.listed = await page.$$eval('#source option', o => o.map(x => x.textContent));

  // The host's own mapping.
  await page.selectOption('#source', 'shop-data');
  await page.waitForFunction(() => document.querySelector('.banner h1')?.textContent === 'Shop data');
  seen.hosted = await look();
  seen.hostedItem = await item('Odd book');
  seen.hostedGood = await item('Good book');
  // The ontology layer of the same source lists the classes, properties and shapes, and none of the items.
  await press(page, 'view', '.layer[data-layer="ontology"]');
  await page.waitForFunction(() => document.querySelector('.data-panel').hidden);
  await press(page, 'view', '.view[data-view="table"]');
  seen.hostedOntology = (await rows()).map(r => r[0]);
  if (shot) await page.screenshot({ path: shot.replace(/\.png$/, '-hosted.png'), fullPage: true });

  // The visitor maps the data file onto the host's ontology, in the browser.
  await page.selectOption('#source', 'shop');
  await page.waitForFunction(() => document.querySelector('.banner h1')?.textContent === 'Shop');
  await page.setInputFiles('input[aria-label^="Choose a data file"]', dataFile);
  await page.waitForFunction(() => document.querySelector('.banner h1')?.textContent === 'shop-data');
  seen.mapped = await look();
  seen.mappedItem = await item('Odd book');
  if (shot) await page.screenshot({ path: shot, fullPage: true });

  // And onto a draft of the ontology opened from the computer.
  await page.setInputFiles('input[aria-label="Choose a file to open"]', ontologyFile);
  await page.waitForFunction(() => /draft in this browser/.test(document.querySelector('.banner .eyebrow')?.textContent || '')
                                   && document.querySelector('.banner h1')?.textContent === 'Shop');
  await page.setInputFiles('input[aria-label^="Choose a data file"]', dataFile);
  await page.waitForFunction(() => document.querySelector('.banner h1')?.textContent === 'shop-data'
                                   && /mapped onto Shop · draft/.test(document.querySelector('.banner .eyebrow')?.textContent || '')
                                   && [...document.querySelectorAll('#source option')].filter(o => o.textContent.startsWith('shop-data')).length === 2);
  seen.onDraft = await look();
  seen.onDraftItem = await item('Odd book');

  seen.writes = writes;
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(error => { console.error(error); process.exit(1); });
