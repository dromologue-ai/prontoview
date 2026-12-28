// The data reading in a real browser (change 082), at the two sizes it is held to: a source opened as data names every
// facet on its first screen; a table has columns that sort and filter; an item's page gathers what is linked to it; an
// answer takes the place of the list and holds the focus. Then the same source with no option set, and the two layout
// defects. Given an address to compare with, the same pages are read from a published site. Prints one JSON line; the
// Python test judges it.
const bar = require('./bar.cjs');
const { chromium } = require('playwright');
const G = 'https://example.org/garden#', D = 'https://example.org/plants/';
(async () => {
  const [opened, plain, site, shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const errors = [], seen = {};
  const hash = params => '#' + new URLSearchParams(params).toString();
  const at = (url, params) => url + hash(params);
  async function walk(width, height) {
    const told = {}, context = await browser.newContext({ viewport: { width, height } });
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on('pageerror', e => errors.push(String(e)));
    page.on('console', m => { if (m.type() === 'error') errors.push(`${m.text()} ${m.location().url || ''}`); });
    const ready = heading => page.waitForFunction(h => { const pane = document.querySelector('#data-pane');
      return pane && !pane.hidden && !pane.hasAttribute('aria-busy') && [...pane.querySelectorAll('h2')].some(x => x.textContent === h); }, heading);
    const settled = () => page.waitForFunction(() => document.querySelector('.data-table') && !document.querySelector('.data-table[aria-busy]'));
    const picture = async name => { if (shot) await page.screenshot({ path: `${shot}-${width}-${name}.png` }); };
    const wide = () => page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    const focused = () => page.evaluate(() => { const f = document.activeElement, b = f.getBoundingClientRect();
      return { text: f.textContent, tag: f.tagName, inside: b.top >= 0 && b.bottom <= innerHeight && b.height > 0 }; });

    // The first screen: every facet's name inside the window, and nothing that makes or maps an ontology.
    await page.goto(opened);
    await ready('Collection');
    told.first = await page.evaluate(() => {
      const inside = e => { const b = e.getBoundingClientRect(); return b.width > 0 && b.top >= 0 && b.bottom <= innerHeight; };
      return { named: [...document.querySelectorAll('.part-index button')].filter(inside).map(b => b.textContent),
        parts: [...document.querySelectorAll('.part')].map(p => ({ name: p.querySelector('h2').textContent, note: p.querySelector('.note')?.textContent,
          classes: [...p.querySelectorAll('.part-classes li')].map(l => l.textContent), questions: p.querySelectorAll('.part-questions li').length })),
        options: [...document.querySelectorAll('#source option')].map(o => o.value) };
    });
    await page.click('.actions-toggle');
    told.first.offered = await page.evaluate(() => [...document.querySelectorAll('button, a, select, summary, label')]
      .filter(e => e.checkVisibility()).map(e => e.textContent.trim()).filter(Boolean));
    await page.keyboard.press('Escape');
    if (await page.locator('.actions-menu').isVisible()) await page.click('.actions-toggle');
    told.wide = [await wide()];
    await picture('first');

    // A table with the columns its shapes order; sorted by one, filtered by a thing linked to, and back again.
    await page.click('.part-classes button:text-is("Plant")');
    await ready('Plant'); await settled();
    const table = () => page.evaluate(() => ({ columns: [...document.querySelectorAll('.data-table thead th')].map(h => h.textContent.replace(/[ \u25B4\u25BE]+$/, '')),
      sorted: [...document.querySelectorAll('.data-table [aria-sort]')].map(h => `${h.textContent.trim()} ${h.getAttribute('aria-sort')}`),
      rows: [...document.querySelectorAll('.data-table tbody tr')].map(r => [...r.children].map(c => c.textContent)),
      status: document.querySelector('#data-pane [role="status"]').textContent, markup: document.querySelectorAll('.data-table b').length }));
    told.table = await table(); told.tableFocus = await focused(); told.wide.push(await wide());
    await picture('table');
    await page.click('.sort:has-text("Height in cm")');
    await page.waitForFunction(() => document.querySelector('[aria-sort="ascending"]')?.textContent.startsWith('Height')); await settled();
    told.up = (await table()).rows.map(r => r[3]); told.sortFocus = await focused();
    await page.click('.sort:has-text("Height in cm")');
    await page.waitForFunction(() => document.querySelector('[aria-sort="descending"]')); await settled();
    told.down = (await table()).rows.map(r => r[3]);
    await page.selectOption('.data-choices select >> nth=0', { value: D + 'pond' });
    await page.waitForFunction(() => document.querySelectorAll('.data-table tbody tr').length === 2);
    told.filtered = await table(); told.address = decodeURIComponent(await page.evaluate(() => location.hash));
    await page.reload(); await ready('Plant'); await settled();
    told.reloaded = await table();

    // A class with no order: the columns most of its items have that tell them apart.
    await page.goto(at(opened, { source: 'plants', view: 'table', class: G + 'Bed' }));
    await ready('Bed'); await settled();
    told.beds = await table();

    // An item linked to more than forty others.
    await page.click('.data-table tbody th button:text-is("North border")');
    await ready('North border');
    told.item = await page.evaluate(() => ({ facts: [...document.querySelectorAll('.facts dt')].map(t => [t.textContent, t.nextElementSibling.textContent]),
      groups: [...document.querySelectorAll('.linked-group > h3')].map(h => h.textContent),
      gatherings: [...document.querySelectorAll('.gathering')].map(g => ({ name: g.querySelector('h3, h4').firstChild.textContent,
        tally: g.querySelector('.tally').textContent.trim(), items: g.querySelectorAll('li button').length })),
      raw: document.querySelector('.raw').open, seenAddress: document.querySelector('#data-pane').innerText.includes('https://'),
      last: document.querySelector('#data-pane').lastElementChild.className }));
    told.itemFocus = await focused(); told.wide.push(await wide());
    await picture('item');
    await page.click('.gathering li button >> nth=40');
    await page.waitForFunction(() => document.querySelector('#data-pane h2')?.textContent.startsWith('Plant ') && !document.querySelector('#data-pane[aria-busy]'));
    told.opened = await page.evaluate(() => ({ heading: document.querySelector('#data-pane h2').textContent, address: decodeURIComponent(location.hash),
      gatherings: [...document.querySelectorAll('.gathering h3')].map(h => h.firstChild.textContent) }));
    await page.goBack(); await ready('North border');
    await page.goto(at(opened, { source: 'plants', view: 'item', focus: D + 'ada' })); await ready('Ada');
    told.unlabelled = await page.evaluate(() => [...document.querySelectorAll('.gathering h3')].map(h => h.firstChild.textContent));

    // A question chosen low on the first page: its answer has its heading in the window, holding the focus.
    await page.click('.crumb:text-is("Overview")'); await ready('Care');
    await page.click('.facet-part:has(h2:text-is("Care")) details summary');
    await page.click('.part-questions button:text-is("Question 9: who waters what?")');
    await ready('Question 9: who waters what?');
    told.answer = { focus: await focused(), lists: await page.locator('.question-list').count() };
    await picture('answer');
    await page.click('.answer-back'); await ready('Questions');
    told.questions = await page.locator('#data-pane .question-list button').count();

    // The ontology is one link away, and so is the way back.
    await page.click('.reading-switch');
    await page.waitForFunction(() => document.querySelector('.detail h2') && !document.querySelector('.detail[aria-busy]'));
    told.ontology = await page.evaluate(() => ({ data: document.body.classList.contains('data-reading'), pane: document.querySelector('#data-pane').hidden,
      perspectives: document.querySelectorAll('.perspective').length, build: !document.querySelector('.build-own').hidden }));
    await page.click('.reading-switch'); await ready('Collection');

    // With no option set the same source opens as it always has: the ontology and data views, and no trace of this one.
    await page.goto(plain);
    await page.waitForFunction(() => document.querySelector('.detail h2') && !document.querySelector('.detail[aria-busy]') && !document.querySelector('#diagram[aria-busy]'));
    const where = () => page.evaluate(() => { const box = s => { const b = document.querySelector(s).getBoundingClientRect(); return { top: Math.round(b.top + scrollY), bottom: Math.round(b.bottom + scrollY) }; };
      const f = document.querySelector('.dg-focus, .ring-focus').getBoundingClientRect();
      return { layout: box('.layout'), buttons: box('.perspectives:not([hidden]), .views'), focus: { top: Math.round(f.top + scrollY), bottom: Math.round(f.bottom + scrollY) }, window: innerHeight }; });
    told.plain = await page.evaluate(() => ({ data: document.body.classList.contains('data-reading'), pane: document.querySelector('#data-pane')?.hidden ?? true,
      switch: document.querySelector('.reading-switch')?.checkVisibility() ?? false, build: !document.querySelector('.build-own').hidden, hash: decodeURIComponent(location.hash) }));
    // The layout defects: opening the start points moves nothing, and the first drawing's focus is in the window.
    told.layout = {};
    await page.goto('about:blank');
    await page.goto(at(plain, { source: 'plants', layer: 'ontology' }));
    await page.waitForFunction(() => document.querySelector('.dg-focus') && !document.querySelector('.detail[aria-busy]') && !document.querySelector('#diagram[aria-busy]'));
    for (const layer of ['ontology', 'data']) {
      if (layer === 'data') { await bar.press(page, 'view', '.layer >> nth=1'); await page.waitForFunction(() => document.querySelector('.ring-focus') && !document.querySelector('.detail[aria-busy]')); }
      await page.waitForTimeout(300);
      await bar.opened(page, 'view');
      const before = await where();
      await page.click('.side-extras > summary');
      const after = await where(), panel = await page.locator('.facets-pane').isVisible();
      told.layout[layer] = { before, after, panel };
      await picture(`plain-${layer}`);
      await page.click('.side-extras > summary');
      await bar.closed(page, 'view');
    }
    // In the ordinary Questions view too, the answer takes the list's place, and going back returns to it.
    await page.goto(at(plain, { source: 'plants', view: 'questions' }));
    await page.click('.question-list button:text-is("Question 9: who waters what?")');
    await page.waitForFunction(() => document.querySelector('.answer h3'));
    await page.waitForFunction(() => document.activeElement.tagName === 'H3', null, { timeout: 3000 }).catch(() => {});
    told.plainAnswer = { focus: await focused(), lists: await page.locator('.question-list').count() };
    if (await page.locator('.answer-back').count()) {
      await page.click('.answer-back'); await page.waitForFunction(() => document.querySelector('.question-list'));
      await page.waitForFunction(() => document.activeElement.dataset.question).catch(() => {});
      told.plainAnswer.back = (await focused()).text;
    }
    await context.close();
    return told;
  }
  // The same pages from the server and from a published site, their folded parts aside.
  async function read(url) {
    const page = await browser.newPage(); page.on('pageerror', e => errors.push(String(e)));
    const texts = {};
    const PLACES = { first: {}, plants: { view: 'table', class: G + 'Plant' }, tallest: { view: 'table', class: G + 'Plant', sort: `-${G}height` },
      byBed: { view: 'table', class: G + 'Plant', sort: G + 'inBed', where: `${G}ofSpecies ${D}fern` }, words: { view: 'table', class: G + 'Plant', q: 'plant 4' },
      beds: { view: 'table', class: G + 'Bed' }, north: { view: 'item', focus: D + 'north' }, south: { view: 'item', focus: D + 'south' }, late: { view: 'item', focus: D + 'late' }, ada: { view: 'item', focus: D + 'ada' },
      fern: { view: 'item', focus: D + 'fern' }, plant: { view: 'item', focus: D + 'p23' }, question: { view: 'questions', question: G + 'Q1' } };
    for (const [name, place] of Object.entries(PLACES)) {
      await page.goto('about:blank');
      await page.goto(at(url, { source: 'plants', ...place }));
      await page.waitForFunction(() => document.querySelector('#data-pane h2') && !document.querySelector('#data-pane[aria-busy]'));
      texts[name] = await page.evaluate(() => { const pane = document.querySelector('#data-pane').cloneNode(true); for (const e of pane.querySelectorAll('.raw, .item-edit')) e.remove();
        return [...pane.querySelectorAll('h2, h3, h4, li, dt, dd, tr, option, [role="status"], .note, .definition, .warning')].map(e => `${e.tagName} ${e.textContent}`); });
    }
    await page.close();
    return texts;
  }
  const [wide, narrow, served, published] = await Promise.all([walk(1400, 900), walk(390, 844), site ? read(opened) : null, site ? read(site) : null]);
  Object.assign(seen, { wide, narrow, served, published, errors });
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
