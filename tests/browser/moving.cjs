// The move to prontoview.ai (R-22, change 099), with the site's three addresses answered from the built folder, so nothing
// leaves the machine: the new one serves the site; the one before it serves its moving page in place of the editor and the
// examples, as when it forwards; and the first serves its handover page alone. What a person made at either old address is
// brought to the new one at the press of a button. Prints one JSON line.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.woff2': 'font/woff2', '.ttl': 'text/turtle' };
const NEW = 'https://prontoview.ai/', OLD = 'https://prontoview.dromologue.ai/', FIRST = 'https://dromologue.ai/prontoview/';
(async () => {
  const folder = process.argv[2];
  const browser = await chromium.launch();
  const seen = { errors: [], elsewhere: [] };
  let before = true; // whether the old addresses still serve the whole site, as each did before its move
  const file = url => {
    if (url.startsWith(NEW)) return url.slice(NEW.length);
    if (url.startsWith(OLD)) { const at = url.slice(OLD.length); return before || at.startsWith('moving/') ? at : ['editor/', 'viewer/'].includes(at) ? 'moving/' : null; }
    if (url.startsWith(FIRST)) { const at = url.slice(FIRST.length); return before || at.startsWith('handover/') ? at : null; }
    return null;
  };
  const visitor = async () => {
    const context = await browser.newContext();
    await context.route('**/*', route => {
      const url = route.request().url().split(/[?#]/)[0];
      if (url === 'https://stranger.example/') return route.fulfill({ contentType: 'text/html', body: '<!DOCTYPE html><title>Stranger</title><button>Open</button>' });
      if (url === 'https://www.googletagmanager.com/gtag/js') return route.abort(); // the visit counted, judged by analytics.cjs
      const at = file(url);
      if (at === null) { seen.elsewhere.push(url); return route.abort(); }
      const found = path.join(folder, decodeURIComponent(at), at === '' || at.endsWith('/') ? 'index.html' : '');
      if (!fs.existsSync(found)) return route.fulfill({ status: 404, body: '' });
      return route.fulfill({ contentType: TYPES[path.extname(found)] || 'application/octet-stream', body: fs.readFileSync(found) });
    });
    context.on('page', page => { page.setDefaultTimeout(15000); page.on('pageerror', e => seen.errors.push(String(e))); });
    return context.newPage();
  };
  const started = page => page.waitForSelector('.start-pane:not([hidden]) h1');
  const work = page => page.$$eval('.start-mine li strong', n => n.map(x => x.textContent).sort());
  const make = async (page, at, title) => {
    await page.goto(`${at}editor/#new`); await started(page);
    await page.click('.start-create [data-kind="ontology"]');
    await page.fill('.start-create [name="title"]', title); await page.click('.start-create button[type="submit"]');
    await page.waitForFunction(t => document.querySelector('.banner h1')?.textContent === t && document.querySelector('.detail:not([aria-busy]) h2'), title);
  };
  const press = async page => { const [tab] = await Promise.all([page.waitForEvent('popup'), page.click('button')]); return tab; };
  const at = (page, address) => page.waitForURL(url => String(url) === address);

  // One draft made at the first address, one at the second, with a setting, a key to an account, and a key of another's.
  before = true;
  const page = await visitor();
  await make(page, FIRST, 'Garden'); await make(page, OLD, 'Orchard');
  await page.evaluate(() => { localStorage.setItem('prontoview.theme.v1', 'dark'); localStorage.setItem('prontoview.account', '{"refresh":"a key"}'); localStorage.setItem('another', 'not ours'); });
  before = false;
  await page.goto(`${OLD}editor/?a=b#new`);
  await page.waitForSelector('button');
  seen.told = await page.$$eval('li', n => n.map(x => x.textContent).sort());
  const tab = await press(page);
  await at(tab, `${NEW}editor/?a=b#new`); await started(tab);
  await tab.waitForFunction(() => document.querySelectorAll('.start-mine li strong').length === 2);
  seen.brought = await work(tab);
  seen.kept = await tab.evaluate(() => ({ theme: localStorage.getItem('prontoview.theme.v1'), account: localStorage.getItem('prontoview.account'), another: localStorage.getItem('another') }));
  seen.note = await tab.$$eval('[data-came]', n => n.length);
  await page.waitForFunction(() => /^Done/.test(document.querySelector('[data-said]').textContent));
  await tab.click('.start-mine li a, .start-mine li button');
  await tab.waitForFunction(() => document.querySelector('.start-pane')?.hidden && document.querySelector('.detail:not([aria-busy]) h2'));
  seen.opened = await tab.textContent('.banner h1');
  // Once done, the old editor leads straight on, and what was left at the old address is as it was.
  await page.goto(`${OLD}editor/`); await at(page, `${NEW}editor/`);
  await page.goto(`${OLD}moving/`); await page.waitForSelector('button');
  seen.left = await page.$$eval('li', n => n.map(x => x.textContent).sort());

  // A visitor with nothing there goes straight to the same place; one coming back from signing in leaves that behind.
  const new_ = await visitor();
  await new_.goto(`${OLD}viewer/?a=b#practices`); await at(new_, `${NEW}viewer/?a=b#practices`);
  await new_.goto(`${OLD}editor/?state=x&code=y`); await at(new_, `${NEW}editor/`);
  // The start page of the editor leads to the old address, and says so when that holds nothing.
  await started(new_); await new_.click('[data-came] a'); await at(new_, `${OLD}moving/`);
  await new_.waitForFunction(() => /keeps no work/.test(document.querySelector('[data-said]').textContent));
  seen.nothing = await new_.$$eval('button', n => n.length);

  // Work made at the new address first is kept as it is, and marks on an example are work too.
  const put = (page, draft, theme) => page.evaluate(([draft, theme]) => new Promise(resolve => {
    localStorage.setItem('prontoview.theme.v1', theme); const r = indexedDB.open('prontoview', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('drafts', { keyPath: 'id' });
    r.onsuccess = () => { const t = r.result.transaction('drafts', 'readwrite'); if (draft) t.objectStore('drafts').put(draft); t.oncomplete = () => { r.result.close(); resolve(); }; }; }), [draft, theme]);
  const both = await visitor();
  await both.goto(`${NEW}guides/`); await put(both, { id: 'one', title: 'Here first' }, 'light');
  await both.goto(`${OLD}moving/moving.css`); await put(both, { id: 'one', title: '<b>There</b>' }, 'dark');
  await both.goto(`${OLD}moving/`); await both.waitForSelector('button');
  seen.markup = [await both.$$eval('li b', n => n.length), await both.textContent('li')];
  const other = await press(both); await at(other, `${NEW}editor/`);
  seen.first = await other.evaluate(() => new Promise(resolve => { const r = indexedDB.open('prontoview', 1);
    r.onsuccess = () => { r.result.transaction('drafts').objectStore('drafts').get('one').onsuccess = e => resolve([e.target.result.title, localStorage.getItem('prontoview.theme.v1')]); }; }));
  const marks = await visitor();
  await marks.goto(`${OLD}moving/moving.css`); await marks.evaluate(() => localStorage.setItem('prontoview.personal.v1:practices', '{"mine":1}'));
  await marks.goto(`${OLD}viewer/`); const marked = await press(marks); await at(marked, `${NEW}viewer/`);
  seen.marks = await marked.evaluate(() => localStorage.getItem('prontoview.personal.v1:practices'));

  // Planted: a stranger's page that opens or frames the page at the old address, or the one at the new, gets and gives nothing.
  const stranger = await visitor();
  await stranger.goto(`${OLD}moving/moving.css`); await put(stranger, { id: 'two', title: 'Private' }, 'dark');
  await stranger.goto('https://stranger.example/');
  await stranger.evaluate(() => { window.got = []; addEventListener('message', e => window.got.push(e.data));
    document.querySelector('button').onclick = () => { window.opened = window.open(window.next); }; });
  const open = async address => { await stranger.evaluate(a => { window.next = a; }, address); return press(stranger); };
  const theirs = await open(`${OLD}moving/`); await theirs.waitForSelector('button');
  await stranger.evaluate(() => window.opened.postMessage({ prontoview: 'ready' }, '*'));
  const taking = await open(`${NEW}moving/`); await taking.waitForFunction(() => /Bringing/.test(document.querySelector('[data-said]').textContent));
  await stranger.evaluate(() => window.opened.postMessage({ prontoview: 'moving', drafts: [{ id: 'bad', title: 'Bad' }], kept: { 'prontoview.bad': '1' }, to: '//stranger.example/' }, '*'));
  await stranger.evaluate(src => { const f = document.createElement('iframe'); f.src = src; document.body.append(f); }, `${OLD}moving/`);
  await stranger.waitForTimeout(700);
  seen.stranger = { got: await stranger.evaluate(() => window.got), given: await taking.evaluate(() => localStorage.getItem('prontoview.bad')),
    framed: await stranger.frames()[1].$$eval('button', n => n.length) };
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
