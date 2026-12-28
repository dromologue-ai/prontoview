// The move to the site's own address (R-20, change 092), with both addresses answered from the built folder, so nothing
// leaves the machine: the editor serves the new address, and the old one answers its handover page alone, as when it
// forwards. A person's drafts and settings kept at the old address are found at the new one. Prints one JSON line.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.woff2': 'font/woff2', '.ttl': 'text/turtle' };
const NEW = 'https://prontoview.dromologue.ai/', OLD = 'https://dromologue.ai/prontoview/';
(async () => {
  const folder = process.argv[2];
  const browser = await chromium.launch();
  const seen = { errors: [], elsewhere: [] };
  let before = true; // whether the old address still serves the whole site, as it did before the move
  const visitor = async () => {
    const context = await browser.newContext();
    await context.route('**/*', route => {
      const url = route.request().url().split(/[?#]/)[0];
      if (url === 'https://stranger.example/') return route.fulfill({ contentType: 'text/html', body: '<!DOCTYPE html><title>Stranger</title>' });
      if (url === 'https://www.googletagmanager.com/gtag/js') return route.abort(); // the visit counted, judged by analytics.cjs
      const at = url.startsWith(NEW) ? url.slice(NEW.length) : url.startsWith(OLD) && (before || url.startsWith(`${OLD}handover/`)) ? url.slice(OLD.length) : null;
      if (at === null) { seen.elsewhere.push(url); return route.abort(); }
      const file = path.join(folder, decodeURIComponent(at), at === '' || at.endsWith('/') ? 'index.html' : '');
      if (!fs.existsSync(file)) return route.fulfill({ status: 404, body: '' });
      return route.fulfill({ contentType: TYPES[path.extname(file)] || 'application/octet-stream', body: fs.readFileSync(file) });
    });
    await context.addInitScript(() => { try { window.begunAfterTheMove = localStorage.getItem('prontoview.moved') === 'yes'; } catch { /* a page with no store */ } });
    const page = await context.newPage();
    page.setDefaultTimeout(15000); page.on('pageerror', e => seen.errors.push(String(e)));
    return page;
  };
  const started = page => page.waitForSelector('.start-pane:not([hidden]) h1');
  const work = page => page.$$eval('.start-mine li strong', n => n.map(x => x.textContent));
  const make = async (page, at, title) => {
    await page.goto(`${at}editor/#new`); await started(page);
    await page.click('.start-create [data-kind="ontology"]');
    await page.fill('.start-create [name="title"]', title); await page.click('.start-create button[type="submit"]');
    await page.waitForFunction(t => document.querySelector('.banner h1')?.textContent === t && document.querySelector('.detail:not([aria-busy]) h2'), title);
  };
  // What is brought is shown by loading the page again, so the page is ready once a load has begun with the move done.
  const done = page => page.waitForFunction(() => window.begunAfterTheMove && document.readyState === 'complete');

  const page = await visitor();
  await make(page, OLD, 'Garden'); await make(page, OLD, 'Orchard');
  await page.evaluate(() => { localStorage.setItem('prontoview.theme.v1', 'dark'); localStorage.setItem('prontoview.account', '{"refresh":"a key"}'); localStorage.setItem('another', 'not ours'); });
  before = false;
  // Coming back from signing in: nothing is moved until that is finished.
  await page.goto(`${NEW}editor/?state=x`); await page.waitForTimeout(500);
  seen.signing = await page.evaluate(() => localStorage.getItem('prontoview.moved'));
  // The first visit brings both drafts and the setting, and no key to an account.
  await page.goto(`${NEW}editor/`); await done(page);
  await page.waitForFunction(() => document.querySelectorAll('.start-mine li strong').length === 2);
  seen.brought = (await work(page)).sort();
  seen.kept = await page.evaluate(() => ({ theme: localStorage.getItem('prontoview.theme.v1'), account: localStorage.getItem('prontoview.account'), another: localStorage.getItem('another') }));
  // One is opened and is whole.
  await page.click('.start-mine li a, .start-mine li button');
  await page.waitForFunction(() => document.querySelector('.start-pane')?.hidden && document.querySelector('.detail:not([aria-busy]) h2'));
  seen.opened = await page.textContent('.banner h1');
  // It is done once: a draft deleted here does not come back.
  await page.goto(`${NEW}`);
  await page.evaluate(() => new Promise(resolve => { const r = indexedDB.open('prontoview', 1);
    r.onsuccess = () => { const t = r.result.transaction('drafts', 'readwrite'); t.objectStore('drafts').clear(); t.oncomplete = () => { r.result.close(); resolve(); }; }; }));
  await page.goto(`${NEW}editor/`); await started(page); await page.waitForTimeout(500);
  seen.once = await work(page);
  // Planted: a page of any other site that opens the handover page is given nothing, and the new address is.
  const ask = (page, from) => page.goto(from).then(() => page.evaluate(src => new Promise(resolve => {
    addEventListener('message', e => resolve(e.data.drafts.length)); setTimeout(() => resolve('nothing'), 2000);
    const f = document.createElement('iframe'); f.src = src; document.body.append(f);
  }), `${OLD}handover/`));
  seen.stranger = await ask(page, 'https://stranger.example/');
  seen.ours = await ask(page, NEW);

  // Work made at the new address first is kept as it is, beside what is brought.
  before = true;
  const both = await visitor();
  await make(both, OLD, 'Garden');
  const id = await both.evaluate(() => new Promise(resolve => { const r = indexedDB.open('prontoview', 1); r.onsuccess = () => { r.result.transaction('drafts').objectStore('drafts').getAllKeys().onsuccess = e => resolve(e.target.result[0]); }; }));
  await both.evaluate(() => localStorage.setItem('prontoview.another', 'brought'));
  before = false;
  await both.goto(NEW);
  await both.evaluate(id => new Promise(resolve => { localStorage.setItem('prontoview.theme.v1', 'light'); const r = indexedDB.open('prontoview', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('drafts', { keyPath: 'id' });
    r.onsuccess = () => { const t = r.result.transaction('drafts', 'readwrite'); t.objectStore('drafts').put({ id, mine: 'here first' }); t.oncomplete = () => { r.result.close(); resolve(); }; }; }), id);
  await both.goto(NEW);
  await both.addScriptTag({ url: `${NEW}moved.js` }).catch(() => {}); await done(both);
  seen.first = await both.evaluate(id => new Promise(resolve => { const r = indexedDB.open('prontoview', 1);
    r.onsuccess = () => { r.result.transaction('drafts').objectStore('drafts').get(id).onsuccess = e => resolve([e.target.result.mine, localStorage.getItem('prontoview.theme.v1')]); }; }), id);
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
