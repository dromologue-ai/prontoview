// Folding (change 062): a three-level tree opens with the children of the focus in sight and every lower parent folded
// under its +, in VOWL and in UML; + shows a parent's children, drawn below it. Prints one
// JSON line; the Python test judges it.
const { press } = require('./bar.cjs');
const { chromium } = require('playwright');
(async () => {
  const [url] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  const errors = [], seen = {};
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  const names = () => page.$$eval('#diagram .dg-node', n => n.map(x => x.getAttribute('aria-label').split(',')[0]).sort());
  const signs = () => page.$$eval('#diagram .dg-fold', n => Object.fromEntries(n.map(x => [x.getAttribute('aria-label'), x.textContent.trim().slice(0, 1)])));
  await page.goto(url);
  await page.waitForSelector('[data-perspective]', { state: 'attached' });
  for (const view of ['picture', 'uml']) {
    await press(page, 'view', '[data-perspective="hierarchy"]');
    await press(page, 'view', `.view[data-view="${view}"]`);
    await page.waitForFunction(v => document.querySelector('.diagram-note')?.textContent.includes(v), view === 'uml' ? 'UML' : 'VOWL');
    await page.waitForSelector('.detail:not([aria-busy]) h2', { state: 'attached' });
    await page.waitForSelector('#diagram:not([aria-busy]) .dg-fold');
    // What was opened in one notation stays open in the other; Unfold all and Fold all start again from the focus.
    if (view === 'uml') {
      await press(page, 'view', '.diagram-unfold'); await press(page, 'view', '.diagram-unfold');
      await page.waitForFunction(() => document.querySelectorAll('#diagram .dg-node').length === 4);
    }
    // The zoom buttons sit on the picture's corner, in sight (change 064).
    const zoom = await page.evaluate(() => {
      const z = document.querySelector('#diagram .diagram-zoom')?.getBoundingClientRect(), d = document.querySelector('#diagram').getBoundingClientRect();
      return !!z && z.width > 0 && z.left >= d.left && z.right <= d.right && z.top >= d.top && z.bottom <= d.bottom;
    });
    const told = { zoom, focus: await page.$eval('#diagram .dg-node.dg-focus', n => n.getAttribute('aria-label').split(',')[0]),
                   start: await names(), signs: await signs(),
                   folded: await page.$eval('#diagram-twin .dg-folded', n => n.textContent).catch(() => '') };
    const tree = await page.$eval('#diagram .dg-node[aria-label^="Tree,"]', n => n.dataset.id);
    await page.click(`#diagram .dg-fold[data-fold="${tree}"]`);
    await page.waitForFunction(id => document.querySelector(`#diagram .dg-fold[data-fold="${CSS.escape(id)}"]`)?.getAttribute('aria-expanded') === 'true', tree);
    told.tree = await names();
    const flower = await page.$eval('#diagram .dg-node[aria-label^="Flower,"]', n => n.dataset.id);
    await page.click(`#diagram .dg-fold[data-fold="${flower}"]`);
    await page.waitForFunction(id => document.querySelector(`#diagram .dg-fold[data-fold="${CSS.escape(id)}"]`)?.getAttribute('aria-expanded') === 'true', flower);
    told.both = await names();
    // A child sits below its parent in a tree.
    told.below = await page.evaluate(() => {
      const y = name => document.querySelector(`#diagram .dg-node[aria-label^="${name},"]`).getBoundingClientRect().top;
      return y('Oak') > y('Tree') && y('Tree') > y('Plant') && y('Rose') > y('Flower');
    });
    seen[view] = told;
  }
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
