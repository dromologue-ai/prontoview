// Works a graph file as a person does (spec 017): opens it on its graph, follows a relationship, changes a property, adds
// one, adds a thing related to another, relates two things, removes a relationship to a thing with no name and removes a
// thing, then undoes that and removes it again. Prints one JSON line of what it saw; the Python test reads the file, or
// the download, and judges. With a file to open, the page makes a draft of it in the browser first.
const { chromium } = require('playwright');
const { opened, closed, press, details } = require('./bar.cjs');
(async () => {
  const [url, shot, file, ...downloads] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 }, acceptDownloads: true });
  const errors = [], seen = { downloads: {} };
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text() + ' ' + (m.location().url || '')); });
  const settled = name => page.waitForFunction(n => !document.querySelector('.detail[aria-busy], #diagram[aria-busy]')
    && document.querySelector('.detail h2')?.textContent === n, name);
  // What the page says of a change, by the change's own words; each is said once, so the wait is for a new one.
  const said = async words => {
    await page.waitForFunction(w => [...document.querySelectorAll('.detail .notice, .detail .warning[role="alert"]:not([hidden])')].some(n => n.textContent.includes(w)), words);
    await page.waitForFunction(() => !document.querySelector('.detail[aria-busy], #diagram[aria-busy]'));
    return page.$$eval('.detail .notice, .detail .warning[role="alert"]:not([hidden])', (nodes, w) => nodes.map(n => n.textContent).find(t => t.includes(w)), words);
  };
  const node = name => page.$$eval('.diagram-svg .dg-node', (nodes, n) => nodes.find(x => x.getAttribute('aria-label').startsWith(n + ','))?.getAttribute('data-id'), name);
  const follow = async name => {
    const id = await node(name);
    if (!id) throw new Error(`${name} is not in the graph: ${await page.$$eval('.dg-node', n => n.map(x => x.getAttribute('aria-label')).join(' | '))}`);
    await page.focus(`.diagram-svg [data-id="${id}"]`); await page.keyboard.press('Enter');
    await settled(name);
  };
  const form = async (section, name, fields) => {
    await page.click(`.${section} > summary`);
    for (const [field, value] of Object.entries(fields)) {
      const at = `form[aria-label="${name}"] [name="${field}"]`;
      if (field === 'kind' || field === 'graph') await page.selectOption(at, value); else { await page.fill(at, value); await page.dispatchEvent(at, 'change'); }
    }
    await page.click(`form[aria-label="${name}"] button[type="submit"]`);
  };
  await page.goto(url);
  if (file) {
    await page.waitForSelector('[data-action="open"]', { state: 'attached' });
    await page.setInputFiles('input[aria-label="Choose a file to open"]', file);
    await page.waitForFunction(() => document.querySelector('#source')?.value.startsWith('draft:'));
  }
  await page.waitForSelector('.diagram-svg .dg-node');
  await page.waitForFunction(() => !document.querySelector('.detail[aria-busy], #diagram[aria-busy]'));
  seen.view = await page.textContent('.view-toggle .button-now');
  if (await page.$eval('.diagram-unfold', b => b.getAttribute('aria-pressed')) !== 'true') await press(page, 'view', '.diagram-unfold');
  seen.nodes = await page.$$eval('.diagram-svg .dg-node', n => n.map(x => x.getAttribute('aria-label')));
  seen.lines = await page.$$eval('.diagram-svg .dg-label', n => n.map(x => x.getAttribute('aria-label')));
  seen.twin = await page.$$eval('#diagram-twin li', n => n.map(x => x.textContent));
  await follow('Bob');
  // Drawn again round Bob, the picture leaves the keyboard on Bob, and so do the words.
  const held = () => page.evaluate(() => document.activeElement.closest('[data-id]')?.dataset.id || document.activeElement.tagName);
  const bob = await node('Bob');
  seen.held = [await held() === bob];
  await page.$eval(`#diagram-twin [data-id="${bob}"] button`, b => b.focus());
  await page.$eval('[data-view="graph"]', b => b.click());
  await page.waitForFunction(() => !document.querySelector('#diagram[aria-busy]'));
  seen.held.push(await held() === bob);
  await details(page);
  // Followed along a relationship, from the details: Bob knows Ada.
  await page.click('.detail td .link:text-is("Ada")');
  await settled('Ada');
  seen.statements = await page.$$eval('.detail table tbody tr', rows => rows.map(r => `${r.children[0].textContent}: ${r.children[1].textContent}`));
  if (shot) await page.screenshot({ path: shot });
  // A change of one property's value, keeping its language.
  await page.click('button[aria-label="Change name: Ada"]');
  await page.fill('form[aria-label="Change name: Ada"] [name="value"]', 'Ada Lovelace');
  await page.click('form[aria-label="Change name: Ada"] button[type="submit"]');
  seen.changed = await said('Change name');
  await settled('Ada Lovelace');
  // A value that is not of its kind is refused in the form, and nothing is sent.
  await form('add-property', 'Add a property', { property: 'born on', kind: 'date', value: 'last Tuesday' });
  seen.refused = await said('This is not a date');
  await page.fill('form[aria-label="Add a property"] [name="value"]', '1815-12-10');
  await page.click('form[aria-label="Add a property"] button[type="submit"]');
  seen.added = await said('Add born on');
  await form('add-thing', 'Add another thing', { name: 'Grace', class: 'Person', property: 'knows' });
  seen.thing = await said('Add Grace');
  await settled('Grace');
  seen.unfolded = await node('Grace');
  await form('add-relationship', 'Relate it to another thing', { property: 'sails', thing: 'Swan' });
  seen.related = await said('Add sails to Swan');
  await page.click('.detail td .link:text-is("Swan")');
  await settled('Swan');
  // The thing with no name goes with the only relationship that leads to it.
  await press(page, 'view', '[data-view="graph"]');
  await follow('Ada Lovelace');
  await page.click('.detail button.remove[aria-label^="Remove address"]');
  seen.unnamed = await said('Remove address');
  await follow('Bob');
  await page.click('.remove-thing > summary');
  await page.waitForSelector('.remove-thing button.remove');
  seen.warning = await page.textContent('.remove-thing p');
  await page.click('.remove-thing button.remove');
  seen.removed = await said('Remove Bob');
  await page.click('.detail button:text-is("Undo the last change")');
  seen.undone = await said('Undo the last change');
  await page.waitForFunction(() => [...document.querySelectorAll('.diagram-svg .dg-node')].some(n => n.getAttribute('aria-label').startsWith('Bob,')));
  await follow('Bob');
  await page.click('.remove-thing > summary');
  await page.click('.remove-thing button.remove');
  await page.waitForFunction(() => ![...document.querySelectorAll('.diagram-svg .dg-node')].some(n => n.getAttribute('aria-label').startsWith('Bob,')));
  await said('Remove Bob');
  for (const format of downloads) {
    await opened(page, 'actions');
    await page.selectOption('.download-as', format);
    const [got] = await Promise.all([page.waitForEvent('download'), page.click('[data-action="download"]')]);
    const stream = await got.createReadStream(), parts = [];
    for await (const part of stream) parts.push(part);
    seen.downloads[got.suggestedFilename()] = Buffer.concat(parts).toString('utf8');
    await closed(page, 'actions');
  }
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(error => { console.error(error); process.exit(1); });
