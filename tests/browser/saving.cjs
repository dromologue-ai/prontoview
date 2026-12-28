// Signing in and saving in an account (spec 016), as a visitor does it, against tests/saving_stand_in.py. The test tells the
// stand-in what to do through lines on standard output that it answers on standard input. Prints one JSON line at the end.
const { press, details } = require('./bar.cjs');
const { chromium } = require('playwright');
const readline = require('readline');
const lines = readline.createInterface({ input: process.stdin })[Symbol.asyncIterator]();
const ask = async (what, more = {}) => { console.log(JSON.stringify({ ask: what, ...more })); return JSON.parse((await lines.next()).value); };
(async () => {
  const [url] = process.argv.slice(2);
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const seen = { errors: [], elsewhere: [] };
  const watch = page => {
    page.setDefaultTimeout(12000);
    page.on('pageerror', e => seen.errors.push(String(e)));
    page.on('console', m => { if (/Content Security Policy/.test(m.text()) && !m.text().includes('elsewhere.example')) seen.errors.push(m.text()); });
    return page;
  };
  const shot = async (page, name) => { if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/${name}.png`, fullPage: true }); };
  const titled = (page, title) => page.waitForFunction(t => document.querySelector('.start-pane')?.hidden && document.querySelector('.banner h1')?.textContent === t
    && document.querySelector('.detail:not([aria-busy]) h2'), title);
  const line = page => page.textContent('.draft-note p, p.draft-note');
  const says = (page, words) => page.waitForFunction(w => document.querySelector('.draft-note')?.textContent.includes(w), words);
  const account = page => page.waitForFunction(() => document.querySelector('.start-saved ul') && document.querySelector('.start-saved [role="status"]').textContent !== 'Reading your account');
  const saved = page => page.$$eval('.start-saved li strong', n => n.map(x => x.textContent));
  const work = page => page.$$eval('.start-mine li', n => n.filter(x => x.getClientRects().length).map(x => x.querySelector('strong').textContent));
  const addClass = async (page, name) => {
    await details(page);
    await page.evaluate(() => { for (const d of document.querySelectorAll('.detail details')) d.open = true; });
    await page.fill('[aria-label="Add a class to the ontology"] [name="label"]', name);
    await page.click('[aria-label="Add a class to the ontology"] button[type="submit"]');
    await page.waitForFunction(n => document.querySelector('.detail h2')?.textContent.includes(n), name);
  };
  const create = async (page, title) => {
    await page.goto(`${url}#new`); await page.reload();
    await page.click('.start-create [data-kind="ontology"]');
    await page.fill('.start-create [name="title"]', title); await page.click('.start-create button[type="submit"]');
    await titled(page, title);
  };

  const page = watch(await context.newPage());
  page.on('request', r => { if (!r.url().startsWith(url) && !/^(blob|data):/.test(r.url())) seen.elsewhere.push(r.url()); });
  await page.goto(url); await page.waitForSelector('.start-saved'); await shot(page, 'signed-out');
  // What the page says is stored, and where (A-07): the start page, and below, Build your own.
  seen.stored = [await page.textContent('p.note:has-text("What you make is kept")')];
  await create(page, 'Garden');
  seen.before = await line(page);
  await press(page, 'actions', '.build-own'); await page.waitForSelector('.guide-way');
  seen.stored.push(await page.textContent('.guide-way'));
  seen.quiet = seen.elsewhere.length;  // nothing was asked of the service, or anybody else, before signing in
  // Sign in from the draft: it is opened again and saved.
  await press(page, 'about', '.saving-line [data-saving="sign-in"]');
  await says(page, 'Saved in your'); await shot(page, 'saved');
  seen.address = page.url().includes('code=') || page.url().includes('state=');
  seen.first = await ask('saved');
  // A change is saved by itself.
  await addClass(page, 'Bed'); await says(page, 'Saved in your');
  await page.waitForFunction(() => /at \d\d:\d\d/.test(document.querySelector('.draft-note').textContent));
  for (let n = 0; n < 40 && (seen.second = await ask('saved'))[0].revision < 2; n++) await page.waitForTimeout(100);

  // Another computer: sign in from the start page, and open what was saved.
  const other = watch(await (await browser.newContext()).newPage());
  await other.goto(`${url}#account`); await other.click('.start-saved [data-saving="sign-in"]');
  await account(other); seen.there = await saved(other); await shot(other, 'account');
  await other.click('[aria-label="Open: Garden"]'); await titled(other, 'Garden');
  seen.opened = await other.evaluate(() => document.body.textContent.includes('Bed'));
  await addClass(other, 'Path');
  for (let n = 0; n < 40 && (await ask('saved'))[0].revision < 3; n++) await other.waitForTimeout(100);

  // The first page still holds the older one: its next change is refused, nothing is lost, and both can be kept.
  await addClass(page, 'Shed'); await says(page, 'changed somewhere else'); await shot(page, 'conflict');
  seen.conflict = await line(page);
  seen.held = await ask('saved');
  await press(page, 'about', '.saving-line [data-saving="keep-both"]'); await says(page, 'Saved in your');
  seen.both = await ask('saved');
  // Opened again with nothing changed here, a draft takes in what was saved since from elsewhere.
  await addClass(other, 'Gate');
  for (let n = 0; n < 40 && !(await ask('saved')).some(o => o.revision === 4); n++) await other.waitForTimeout(100);

  // The start page lists each once, and a draft that is only here apart.
  await create(page, 'Only here');
  await page.goto(url); await page.reload(); await account(page);
  seen.lists = { saved: (await saved(page)).sort(), work: await work(page) };
  // The address of the account opens it from a page already open on something else.
  await page.click('[aria-label="Carry on: Only here"]'); await titled(page, 'Only here');
  await page.goto(`${url}#account`); await account(page); seen.address2 = await page.evaluate(() => document.activeElement.id);
  // The service is down: said, kept here, and saved when tried again.
  await page.click('[aria-label="Carry on: Only here"]'); await titled(page, 'Only here');
  await ask('down', { on: true });
  await press(page, 'about', '.saving-line [data-saving="save"]'); await says(page, 'Not saved'); seen.down = await line(page);
  await ask('down', { on: false });
  await press(page, 'about', '.saving-line [data-saving="save"]'); await says(page, 'Saved in your');
  // The key ended on the service's own page: the draft says so, and signing in goes on where it was.
  await ask('end');
  await addClass(page, 'Hut'); await says(page, 'until you signed out'); seen.ended = await line(page);
  await press(page, 'about', '.saving-line [data-saving="sign-in"]'); await titled(page, 'Only here'); await says(page, 'Saved in your');
  for (let n = 0; n < 40 && !(await ask('saved')).some(o => o.text.includes('Hut')); n++) await page.waitForTimeout(100);
  seen.resumed = (await ask('saved')).some(o => o.text.includes('Hut'));

  // Deleting from the account asks twice and leaves the copy here; signing out ends the key and leaves the drafts.
  await page.goto(url); await page.reload(); await account(page);
  await page.click('[aria-label="Delete: Only here"]'); seen.once = (await ask('saved')).length;
  await page.click('[aria-label="Delete: Only here"]');
  await page.waitForFunction(() => document.querySelector('.start-said').textContent.startsWith('Deleted'));
  seen.deleted = { said: await page.textContent('.start-said'), left: (await ask('saved')).length, work: await work(page) };
  await page.click('[data-saving="sign-out"]'); await page.waitForSelector('.start-saved [data-saving="sign-in"]');
  seen.out = { work: (await work(page)).sort(), key: await page.evaluate(() => localStorage.getItem('prontoview.account')), ended: await ask('keys') };
  // Refused, or answered by somebody else: said, and nobody is signed in.
  await ask('decline', { on: true });
  await page.click('.start-saved [data-saving="sign-in"]'); await page.waitForFunction(() => document.querySelector('.start-said')?.textContent.startsWith('Not signed in'));
  seen.declined = await page.textContent('.start-said');
  await ask('decline', { on: false }); await ask('issuer', { on: 'https://elsewhere.example' });
  await page.evaluate(() => { document.querySelector('.start-said').textContent = ''; });  // so the words waited for are the next answer's
  await page.click('.start-saved [data-saving="sign-in"]'); await page.waitForFunction(() => document.querySelector('.start-said')?.textContent.startsWith('Not signed in'));
  seen.mixed = [await page.textContent('.start-said'), await page.evaluate(() => localStorage.getItem('prontoview.account'))];
  await page.goto(`${url}?code=planted&state=planted`); await page.waitForFunction(() => document.querySelector('.start-said')?.textContent.startsWith('Not signed in'));
  seen.planted = [await page.textContent('.start-said'), page.url().includes('planted')];
  // The page speaks to its host and the service, and a script on it could speak to nobody else.
  seen.sealed = await page.evaluate(() => fetch('https://elsewhere.example/').then(() => false, () => true));
  seen.elsewhere = [...new Set(seen.elsewhere.map(u => new URL(u).origin))];
  await page.setViewportSize({ width: 360, height: 740 }); await page.goto(url); await page.waitForSelector('.start-saved');
  seen.phone = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  console.log(JSON.stringify(seen));
  await browser.close(); process.exit(0);
})().catch(error => { console.error(error); process.exit(1); });
