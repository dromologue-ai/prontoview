// The Concepts perspective (change 094): the page opened on a source whose things are placed in concepts, then the same file
// opened as a draft. The drawing, its text twin, the map and the outline are read each time. Prints one JSON line.
const { press } = require('./bar.cjs');
const { chromium } = require('playwright');
(async () => {
  const [url, file] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  const errors = [], seen = {}, asked = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('request', r => asked.push(r.url()));
  const settled = async () => {
    await page.waitForSelector('.detail:not([aria-busy]) h2', { state: 'attached' });
    await page.waitForSelector('#diagram:not([aria-busy]) .dg-node');
  };
  const read = async () => {
    const told = {};
    await page.waitForFunction(() => document.querySelector('.diagram-note')?.textContent.startsWith('Concepts in VOWL'));
    told.note = await page.textContent('.diagram-note');
    told.twin = await page.$$eval('#diagram-twin .dg-terms > li', l => l.map(x => x.querySelector('button')?.textContent || x.textContent).sort());
    told.lines = await page.$$eval('#diagram-twin li[data-edge]', l => l.map(x => x.textContent).sort());
    told.focus = await page.$eval('#diagram .dg-focus', n => n.getAttribute('aria-label').split(',')[0]);
    told.unfold = await page.$eval('.diagram-unfold', b => [b.textContent, b.getAttribute('aria-pressed')]);
    await press(page, 'view', '.view[data-view="map"]');
    await page.waitForSelector('#map[data-perspective="concepts"] .map-label');
    told.map = await page.$$eval('.map-label', l => l.map(x => x.getAttribute('title')).sort());
    await press(page, 'view', '.view[data-view="outline"]');
    await page.waitForSelector('#concepts tbody tr');
    told.outline = await page.$$eval('#concepts .concept-group', groups => groups.map(g => [g.getAttribute('aria-label'),
      ...[...g.querySelectorAll('tbody tr')].map(r => [Number(r.dataset.depth), ...[...r.children].map(c => c.textContent)])]));
    told.headings = await page.$$eval('#concepts h3', h => h.map(x => x.textContent));
    told.taken = await page.$$eval('#concepts .concept-taken', p => p.map(x => x.textContent));
    told.unplaced = await page.$$eval('#concepts .concept-unplaced button', b => b.map(x => x.textContent));
    told.contexts = await page.$$eval('#concepts .concept-contexts tbody tr', r => r.map(x => [...x.children].map(c => c.textContent)));
    await page.fill('.concepts-find', 'cultiv');
    await page.waitForFunction(() => document.querySelectorAll('#concepts .concept-table tbody tr').length === 1);
    told.found = await page.$$eval('#concepts tbody th', t => t.map(x => x.textContent));
    await page.fill('.concepts-find', '');
    await page.waitForFunction(() => document.querySelectorAll('#concepts .concept-table tbody tr').length > 1);
    return told;
  };
  await page.goto(url);
  await settled();
  // With no choice made before, the source opens on its concepts, and the menu says what each perspective is for.
  seen.first = { button: await page.textContent('.view-toggle'), address: await page.evaluate(() => decodeURIComponent(location.hash)) };
  await page.click('.view-toggle');
  seen.order = await page.$$eval('.perspective', b => b.map(x => x.textContent));
  seen.says = [];
  for (const name of ['concepts', 'vocabulary', 'hierarchy', 'links', 'rules']) {
    if (await page.$eval('#view-panel', p => p.hidden)) await page.click('.view-toggle');
    await page.click(`[data-perspective="${name}"]`);
    seen.says.push(await page.textContent('.perspective-says'));
  }
  await press(page, 'view', '[data-perspective="concepts"]');
  seen.server = await read();
  // An address that names a view or a focus and no perspective is of the hierarchy, as before.
  await page.evaluate(() => { location.hash = `#source=garden.ttl&focus=${encodeURIComponent('https://example.org/garden#Plot')}`; });
  await page.waitForFunction(() => document.querySelector('.diagram-note')?.textContent.startsWith('Hierarchy in VOWL'));
  seen.old = await page.textContent('.view-toggle');
  seen.archetype = await page.textContent('.detail .archetype').catch(() => '');
  await press(page, 'view', '[data-perspective="vocabulary"]'); await press(page, 'view', '.view[data-view="outline"]');
  await page.waitForSelector('.taxonomy-concepts tbody tr');
  seen.meanings = await page.$$eval('.taxonomy-concepts tbody tr:not(.letter-row)', r => r.map(x => [...x.children].slice(0, 3).map(c => c.textContent)));
  await press(page, 'view', '[data-perspective="concepts"]'); await press(page, 'view', '.view[data-view="picture"]');
  await page.setInputFiles('.title-row input[type="file"]', file);
  await page.waitForFunction(() => /draft/i.test(document.querySelector('.about-toggle')?.textContent || ''));
  await settled();
  asked.length = 0;
  seen.draft = await read();
  seen.askedOfDraft = asked.filter(u => /\/api\/(diagram|map|taxonomy)/.test(u));
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
