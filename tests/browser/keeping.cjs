// Keeping what a person makes in the browser (change 087): a large ontology opened and edited many times, every edit
// still there after a reload and each undone in turn; drafts of the store used before moved across; an edit in one tab
// seen in another; and, planted, a browser with no room or no store at all, which must say so. Prints one JSON line.
const { details } = require('./bar.cjs');
const { chromium } = require('playwright');
const STORE = 'prontoview.drafts.v1';
(async () => {
  const [url, large, huge] = process.argv.slice(2);
  const browser = await chromium.launch();
  const seen = {}, errors = [];
  const visit = async (context, before) => {
    const page = await context.newPage(); await context.setExtraHTTPHeaders({ 'X-Pronto-Preview': process.env.PREVIEW || '' });
    page.setDefaultTimeout(15000); page.on('pageerror', e => errors.push(String(e)));
    if (before) await page.addInitScript(before);
    await page.goto(url); await page.waitForSelector('.detail:not([aria-busy]) h2', { state: 'attached' });
    return page;
  };
  const words = page => page.$$eval('.statusline, .status, .notice, .warning[role="alert"]', n => n.map(x => x.textContent).join(' | '));
  const load = async (page, file) => { await page.setInputFiles('input[aria-label="Choose a file to open"]', file); };
  const named = (page, title) => page.waitForFunction(t => document.querySelector('.banner h1')?.textContent === t, title, { timeout: 20000 });
  const settled = page => page.waitForSelector('.detail:not([aria-busy]) h2', { state: 'attached' });
  const add = async (page, name) => {
    await settled(page); await details(page);
    await page.evaluate(() => { for (const d of document.querySelectorAll('.detail details')) d.open = true; });
    const form = page.locator('.detail details.add-term', { has: page.locator('summary:text-is("Add a subclass")') }).locator('form');
    await form.locator('input[name="label"]').fill(name);
    await form.locator('button[type="submit"]').click();
    await page.waitForFunction(n => [...document.querySelectorAll('.notice, .warning[role="alert"]')].some(x => x.textContent.includes(n) || /Not saved/.test(x.textContent)), name, { timeout: 12000 });
  };
  const count = async page => Number((await page.textContent('body')).match(/([\d,]+) statements/)[1].replace(/,/g, ''));

  const context = await browser.newContext({ viewport: { width: 1400, height: 1000 } });
  let page = await visit(context);
  await load(page, large); await named(page, 'Large'); await settled(page);
  seen.opened = await count(page);
  const top = page.url();
  for (let n = 1; n <= 12; n++) { await page.goto(top); await named(page, 'Large'); await add(page, `Extra ${n}`); }
  seen.edited = await count(page);
  await page.goto(top); await named(page, 'Large'); await settled(page);
  seen.reloaded = await count(page);
  // Another tab opened before an edit sees it, and its own next edit is built on it.
  const other = await visit(context); await other.goto(top); await named(other, 'Large');
  await page.goto(top); await named(page, 'Large'); await add(page, 'From one tab');
  await add(other, 'From the other');
  seen.tabs = await count(other);
  await page.reload(); await named(page, 'Large'); await settled(page);
  for (let n = 1; n <= 14; n++) {
    const now = await count(page);
    await details(page); await page.click('button:text("Undo the last change")');
    await page.waitForFunction(was => Number(document.body.textContent.match(/([\d,]+) statements/)[1].replace(/,/g, '')) < was, now, { timeout: 12000 });
    await settled(page);
  }
  seen.undone = await count(page);
  await load(page, huge); await named(page, 'Huge'); seen.huge = await count(page);
  await context.close();

  // Drafts kept by a release before this one, with their history, are moved and can still be undone.
  const old = await browser.newContext();
  const o = { iri: 'https://example.org/old' }, type = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#type', label = 'http://www.w3.org/2000/01/rdf-schema#label';
  const first = [{ s: o, p: type, o: { iri: 'http://www.w3.org/2002/07/owl#Ontology' } }, { s: o, p: 'http://purl.org/dc/terms/title', o: { value: 'Old draft', language: 'en' } },
    { s: { iri: 'https://example.org/old#A' }, p: type, o: { iri: 'http://www.w3.org/2002/07/owl#Class' } }, { s: { iri: 'https://example.org/old#A' }, p: label, o: { value: 'A', language: 'en' } }];
  const now = [first[0], first[1], first[2], { s: first[3].s, p: label, o: { value: 'Renamed', language: 'en' } }];
  const draft = [{ id: 'old-draft', title: 'Old draft', kind: 'ontology', namespace: 'https://example.org/old#', description: '', statements: now, revision: 2,
                   history: [{ number: 1, at: '2026-12-01T00:00:00.000Z', note: 'Rename A', before: first }] }];
  page = await visit(old, `if (!localStorage.getItem('planted')) { localStorage.setItem('planted', '1'); localStorage.setItem('${STORE}', ${JSON.stringify(JSON.stringify(draft))}); }`);
  await page.selectOption('#source', 'draft:old-draft'); await named(page, 'Old draft'); await settled(page);
  seen.moved = { text: await page.textContent('.detail'), old: await page.evaluate(k => localStorage.getItem(k), STORE) };
  await details(page); await page.click('button:text("Undo the last change")');
  await page.waitForFunction(() => /\bA\b/.test(document.querySelector('.detail')?.textContent || '') && !/Renamed/.test(document.querySelector('.detail').textContent));
  await page.reload(); await settled(page); await named(page, 'Old draft').catch(() => null);
  seen.movedOnce = await page.$$eval('#source option', l => l.filter(x => x.textContent.includes('Old draft')).length);
  await old.close();

  // Planted: no room. The file is not opened, or the edit not kept, and the page says so; nothing already kept is lost.
  const full = await browser.newContext();
  page = await visit(full, `(() => { const put = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (...a) {
    if (window.full) throw new DOMException('full', 'QuotaExceededError'); return put.apply(this, a); }; })()`);
  await page.evaluate(() => { window.full = true; });
  await load(page, large); await page.waitForFunction(() => document.body.textContent.includes('no room'));
  seen.fullOpen = await words(page);
  await page.evaluate(() => { window.full = false; });
  await load(page, large); await named(page, 'Large'); await settled(page);
  const held = await count(page);
  await page.evaluate(() => { window.full = true; });
  await add(page, 'Never kept'); seen.fullEdit = await words(page); seen.fullHeld = [held, await count(page)];
  await full.close();

  // Planted: a browser that offers no store. The draft works until the page closes, and the page says it is not kept.
  const none = await browser.newContext();
  page = await visit(none, `Object.defineProperty(window, 'indexedDB', { value: undefined });`);
  await load(page, large); await named(page, 'Large'); await add(page, 'For now');
  seen.none = { note: await page.textContent('.draft-note'), count: await count(page) };
  await none.close();
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
