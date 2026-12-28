// The hierarchy with its links apart and the VOWL notation (changes 056 and 060), read once from the server and once
// from the same file opened as a draft, so the page is shown to draw both alike. Prints one JSON line; the Python test
// judges it.
const { press } = require('./bar.cjs');
const { chromium } = require('playwright');
(async () => {
  const [url, shop, shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  const errors = [], seen = {};
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  const overlaps = () => page.$$eval('#diagram .dg-node .dg-shape, #diagram .dg-label .dg-label-box', nodes => {
    const boxes = nodes.map(n => n.getBoundingClientRect());
    let found = 0;
    for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
      const a = boxes[i], b = boxes[j];
      if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) found++;
    }
    return found;
  });
  // The links of the diagram, by their first label line, with their VOWL element; and each shape's name and element.
  const vias = () => page.$$eval('#diagram .dg-label', v => v.map(x => [x.querySelector('text').textContent, [...x.classList].find(c => c.startsWith('vowl-')) || null]).sort());
  const elements = () => page.$$eval('#diagram .dg-node', n => Object.fromEntries(n.map(x => [x.querySelector('text:last-of-type').textContent, [...x.classList].find(c => c.startsWith('vowl-')) || null])));
  const drawn = want => page.waitForFunction(w => document.querySelector('#diagram .dg-focus')?.getAttribute('aria-label').startsWith(w + ','), want);
  const read = async () => {
    const told = {};
    // The outline of the hierarchy and of the links (change 056), each now its own perspective (change 060).
    await press(page, 'view', '[data-perspective="hierarchy"]'); await press(page, 'view', '.view[data-view="outline"]');
    await page.waitForSelector('#tree > li');
    told.hierarchy = await page.$$eval('#tree > li > .tree-label', l => l.map(x => x.textContent));
    await press(page, 'view', '[data-perspective="links"]');
    await page.waitForSelector('#links > li');
    told.links = await page.$$eval('#links > li > .tree-label', l => l.map(x => x.textContent));
    told.ends = await page.$$eval('#links > li > .tree-ends', l => l.map(x => x.textContent.trim()));
    // The class Order in the links' VOWL diagram: its links on the lines to the classes they lead to.
    await press(page, 'view', '[data-perspective="hierarchy"]');
    await page.click('#tree > li:has(> .tree-label:text-is("Order"))');
    await press(page, 'view', '[data-perspective="links"]'); await press(page, 'view', '.view[data-view="picture"]');
    await drawn('Order');
    await page.waitForTimeout(300);
    // The links unfold outward from the focus (change 062): Order's own links first, the rest behind the + of the classes
    // they lead to; Unfold all draws them all.
    if (await page.getAttribute('.diagram-unfold', 'aria-pressed') === 'true') { await press(page, 'view', '.diagram-unfold'); await page.waitForTimeout(200); }
    told.foldedVias = await vias();
    told.signs = await page.$$eval('#diagram .dg-fold', n => n.map(x => x.getAttribute('aria-expanded')));
    if (await page.getAttribute('.diagram-unfold', 'aria-pressed') !== 'true') await press(page, 'view', '.diagram-unfold');
    await page.waitForTimeout(200);
    told.vias = await vias();
    told.elements = await elements();
    told.overlaps = await overlaps();
    if (shot) await page.screenshot({ path: shot.replace('.png', `-${Object.keys(seen).length}.png`) });
    told.picture = await page.$$eval('#diagram .dg-node, #diagram .dg-edge', n => n.map(x => x.dataset.id || x.dataset.edge).sort());
    await press(page, 'view', '.diagram-as-text');
    told.twin = await page.$$eval('#diagram-twin li', n => n.map(x => x.dataset.id || x.dataset.edge).sort());
    told.twinText = await page.$$eval('#diagram-twin li', l => l.map(x => x.textContent));
    await press(page, 'view', '.diagram-as-text');
    // A data link: from its domain to a literal, as no range is named.
    await press(page, 'view', '[data-perspective="links"]'); await press(page, 'view', '.view[data-view="outline"]');
    await page.click('#links > li:has(> .tree-label:text-is("sku"))');
    await press(page, 'view', '.view[data-view="picture"]');
    await page.waitForFunction(() => document.querySelector('.detail h2')?.textContent === 'sku');
    await page.waitForFunction(() => [...document.querySelectorAll('#diagram .dg-label')].some(l => l.classList.contains('dg-focus')));
    told.sku = (await vias()).filter(([name]) => name === 'sku');
    told.skuEnds = await page.$$eval('#diagram .dg-edge', (edges) => edges.length);
    return told;
  };
  await page.goto(url);
  await page.waitForSelector('.detail h2', { state: 'attached' });
  seen.server = await read();
  await page.setInputFiles('.title-row input[type="file"]', shop);
  await page.waitForFunction(() => /draft/i.test(document.querySelector('#source')?.selectedOptions[0]?.textContent || '') || document.querySelectorAll('#source option').length > 1);
  await page.waitForSelector('.detail h2', { state: 'attached' });
  await page.waitForTimeout(500);
  seen.draft = await read();
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
