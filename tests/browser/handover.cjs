// Makes a graph, marks it, hands its changes over, and saves another to a database, as a person does (spec 017 GF-13 to
// GF-19). "make" works with a graph made on the page, kept in the browser or as a file; "database" with one opened from a
// database. Prints one JSON line of what it saw; the Python test judges it, the downloads and the database.
const { chromium } = require('playwright');
const { readFileSync } = require('fs');
const { opened, closed, press, details } = require('./bar.cjs');
(async () => {
  const [url, what, format, where, shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 }, acceptDownloads: true, deviceScaleFactor: 2 });
  const errors = [], seen = {}, asked = [];
  page.on('pageerror', e => errors.push(String(e)));
  // A change that is refused on purpose is answered with a 4xx, which the browser logs.
  page.on('console', m => { if (m.type() === 'error' && !/status of 4\d\d.*\/api\/(change|database\/save)/.test(m.text() + (m.location().url || ''))) errors.push(m.text() + ' ' + (m.location().url || '')); });
  page.on('request', r => { if (r.method() !== 'GET') asked.push(new URL(r.url()).pathname); });
  const quiet = () => page.waitForFunction(() => !document.querySelector('.detail[aria-busy], #diagram[aria-busy]'));
  const said = async words => {
    await page.waitForFunction(w => [...document.querySelectorAll('.detail .notice, .detail .warning[role="alert"]:not([hidden])')].some(n => n.textContent.includes(w)), words);
    await quiet();
    return page.$$eval('.detail .notice, .detail .warning[role="alert"]:not([hidden])', (nodes, w) => nodes.map(n => n.textContent).find(t => t.includes(w)), words);
  };
  const add = async (form, name, of, how) => {
    if (await page.$('.add-thing > summary')) await page.click('.add-thing > summary');
    const at = `form[aria-label="${form}"]`;
    await page.fill(`${at} [name="name"]`, name);
    if (of) await page.fill(`${at} [name="class"]`, of);
    if (how) await page.fill(`${at} [name="property"]`, how);
    await page.click(`${at} button[type="submit"]`);
    return said(`Saved: Add ${name}`);
  };
  const find = async name => {
    await page.fill('#search', name); await page.waitForSelector('#results [role="option"]');
    await page.click('#results [role="option"]');
    await page.waitForFunction(n => document.querySelector('.detail h2')?.textContent === n, name);
    await quiet(); await details(page);
  };
  const saved = async press => { const [got] = await Promise.all([page.waitForEvent('download'), press()]); return { name: got.suggestedFilename(), text: readFileSync(await got.path(), 'utf8') }; };
  const about = () => page.textContent('.about-toggle');
  await page.goto(url);
  await page.waitForSelector('.about-toggle');
  if (what === 'make') {
    await page.waitForSelector('[data-action="create"]', { state: 'attached' });
    await quiet();
    await press(page, 'actions', '[data-action="create"]');
    seen.hidden = await page.isHidden('.of-graph');
    await page.click('.card[data-kind="graph"]');
    await page.fill('form[aria-label="Create"] [name="title"]', 'The crew');
    await page.selectOption('form[aria-label="Create"] [name="format"]', format);
    await page.selectOption('form[aria-label="Create"] [name="ontology"]', { label: 'Harbour terms' });
    if (where) await page.check(`form[aria-label="Create"] [value="${where}"]`);
    if (shot) await page.screenshot({ path: shot + 'create.png' });
    await page.click('form[aria-label="Create"] button[type="submit"]');
    await page.waitForFunction(() => document.querySelector('.detail h2')?.textContent === 'The crew');
    await quiet();
    seen.view = await page.textContent('.view-toggle .button-now');
    seen.unsent = await page.isVisible('[data-handover="review"]');
    seen.added = await add('Add another thing', 'Cy', 'Person');
    seen.second = await add('Add another thing', 'Swan', 'Ship', 'sails');
    // Marked: first with no address, which is refused in the form; then by keyboard.
    await opened(page, 'about');
    await page.click('.mark-part > summary');
    await page.fill('.mark-part [name="whole"]', 'the fleet');
    await page.fill('.mark-part [name="reader"]', 'Bea, harbour pilot');
    await page.click('.mark-part button[type="submit"]');
    seen.refused = await page.textContent('.mark-part .warning');
    await page.fill('.mark-part [name="whole"]', 'https://example.org/graphs/fleet');
    await page.press('.mark-part [name="whole"]', 'Enter');
    await said('Saved: Mark it');
    seen.about = await about();
    await opened(page, 'about');
    seen.part = await page.textContent('.part-of');
    seen.again = await page.$('.mark-part');
    await page.click('[data-handover="review"]');
    await page.waitForSelector('.changed.added');
    seen.title = await page.evaluate(() => document.activeElement.textContent);
    seen.listed = await page.$$eval('.changed.added li', n => n.map(x => x.textContent));
    if (shot) await page.screenshot({ path: shot + 'changes.png' });
    seen.changes = await saved(() => page.click('[data-handover="download"]'));
    // Planted: the mark taken away, by removing the thing that carries it.
    await find('The crew');
    await page.click('.remove-thing > summary'); await page.click('.remove-thing button.remove');
    seen.kept = await said('Not saved');
    if (where !== 'file') seen.file = await saved(() => press(page, 'actions', '[data-action="download"]'));
  } else {
    await quiet();
    if (what === 'empty') {
      await details(page);
      seen.first = await add('Add the first thing', 'Cy');
    } else {
      await find('Bob');
      await page.click('button[aria-label="Change name: Bob"]');
      await page.fill('form[aria-label="Change name: Bob"] [name="value"]', 'Robert');
      await page.click('form[aria-label="Change name: Bob"] button[type="submit"]');
      await said('Saved: Change name');
    }
    seen.about = await about();
    await opened(page, 'about');
    seen.strip = await page.textContent('.handover');
    if (shot) await page.screenshot({ path: shot + 'database.png' });
    await page.click('[data-handover="review"]');
    await page.waitForSelector('[data-handover="save"]');
    seen.listed = await page.$$eval('.changed li', n => n.map(x => x.textContent));
    seen.before = asked.filter(p => p.includes('database'));
    await page.click('[data-handover="save"]');
    if (what === 'stale') {
      await page.waitForFunction(() => document.querySelector('.detail .message')?.textContent.startsWith('Not saved'));
      seen.stale = await page.textContent('.detail .message');
      await opened(page, 'about');
      await page.click('[data-handover="read"]');
      seen.armed = await page.textContent('[data-handover="read"]');
      await page.click('[data-handover="read"]');
    }
    await page.waitForFunction(() => [...document.querySelectorAll('.toast, [role="status"]')].some(n => /^(Saved to the database|The graph was read again)/.test(n.textContent.trim())));
    await quiet();
    seen.after = await about();
    await opened(page, 'about');
    seen.left = await page.isVisible('[data-handover="review"]');
  }
  await closed(page, 'about');
  seen.asked = asked;
  console.log(JSON.stringify({ ...seen, errors }));
  await browser.close();
})().catch(error => { console.error(error); process.exit(1); });
