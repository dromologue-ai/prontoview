// Every perspective drawn every way (changes 060 and 094): the concepts, the vocabulary, the hierarchy, the links and the rules, each as a VOWL
// diagram, a UML class diagram, a map and an outline, read once from the server and once from the same file opened as a
// draft, so the page is shown to draw both alike. Prints one JSON line; the Python test judges it.
const { press } = require('./bar.cjs');
const { chromium } = require('playwright');
(async () => {
  const [url, file, shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1100 } });
  const errors = [], seen = {};
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  const NAMES = { concepts: 'Concepts', vocabulary: 'Vocabulary', hierarchy: 'Hierarchy', links: 'Links', rules: 'Rules' };
  const drawnNow = () => page.evaluate(() => {
    const visible = e => !!e && e.getBoundingClientRect().width > 0;
    const boxes = [...document.querySelectorAll('#diagram .dg-node .dg-shape, #diagram .dg-label .dg-label-box')].map(n => n.getBoundingClientRect());
    let overlaps = 0;
    for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
      const a = boxes[i], b = boxes[j];
      if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) overlaps++;
    }
    const markers = new Set();
    for (const p of document.querySelectorAll('#diagram .dg-path')) for (const a of ['marker-end', 'marker-start']) if (p.getAttribute(a)) markers.add(p.getAttribute(a));
    return {
      shown: visible(document.querySelector('#diagram svg')),
      nodes: document.querySelectorAll('#diagram .dg-node').length, edges: document.querySelectorAll('#diagram .dg-edge').length,
      twin: document.querySelectorAll('#diagram-twin li').length, attributes: document.querySelectorAll('#diagram .dg-attribute').length, overlaps, double: document.querySelectorAll('#diagram .dg-inner').length,
      elements: [...document.querySelectorAll('#diagram .dg-node')].map(n => [...n.classList].find(c => c.startsWith('vowl-')) || 'uml').sort(),
      markers: [...markers].sort(),
      labels: [...document.querySelectorAll('#diagram .dg-label text')].map(t => t.textContent).sort(),
      texts: [...document.querySelectorAll('#diagram .dg-node text')].map(t => t.textContent).sort(),
    };
  });
  const read = async () => {
    const told = { drawn: {}, outline: {} };
    for (const perspective of ['concepts', 'vocabulary', 'hierarchy', 'links', 'rules']) {
      await press(page, 'view', `[data-perspective="${perspective}"]`);
      for (const visual of ['picture', 'uml', 'map', 'outline']) {
        await press(page, 'view', `.view[data-view="${visual}"]`);
        const key = `${perspective} ${visual}`;
        if (visual === 'picture' || visual === 'uml') {
          const want = `${NAMES[perspective]} in ${visual === 'uml' ? 'UML' : 'VOWL'}`;
          await page.waitForFunction(w => document.querySelector('.diagram-note')?.textContent.startsWith(w), want);
          await page.waitForTimeout(200);
          told.drawn[key] = await drawnNow();
          if (shot) await page.screenshot({ path: shot.replace('.png', `-${Object.keys(seen).length}-${perspective}-${visual}.png`) });
        } else if (visual === 'map') {
          await page.waitForSelector(`#map[data-perspective="${perspective}"] .map-label`);
          told.drawn[key] = { shown: true, labels: await page.$$eval('.map-label', l => l.map(x => x.getAttribute('title')).sort()) };
        } else {
          if (perspective === 'concepts') { await page.waitForSelector('#concepts tbody tr'); told.outline.concepts = await page.innerText('#concepts'); }
          if (perspective === 'hierarchy') { await page.waitForSelector('#tree > li'); told.outline.hierarchy = await page.textContent('#tree > li .tree-label'); }
          if (perspective === 'links') { await page.waitForSelector('#links > li'); told.outline.links = await page.textContent('#links > li .tree-label'); }
          if (perspective === 'vocabulary') { await page.waitForSelector('#taxonomy li'); told.outline.vocabulary = await page.isVisible('#taxonomy'); }
          if (perspective === 'rules') { await page.waitForSelector('#rules .rules-list > *'); told.outline.rules = await page.isVisible('#rules'); }
          told.drawn[key] = { shown: true };
        }
      }
    }
    told.address = await page.evaluate(() => location.hash);
    // The keyboard reaches every term of the diagram, and Enter opens it.
    await press(page, 'view', '[data-perspective="hierarchy"]'); await press(page, 'view', '.view[data-view="picture"]');
    await page.waitForFunction(() => document.querySelector('.diagram-note')?.textContent.startsWith('Hierarchy in VOWL'));
    await page.focus('#diagram .dg-node[data-id$="#Book"]');
    await page.keyboard.press('Enter');
    await page.waitForFunction(() => document.querySelector('.detail h2')?.textContent === 'Book');
    told.keyboard = await page.textContent('.detail h2');
    // Back to the start for the next reading.
    await press(page, 'view', '[data-perspective="hierarchy"]');
    return told;
  };
  await page.goto(url);
  await page.waitForSelector('#diagram .dg-node');
  // Folding and zoom (change 062): a parent's + or − shows or folds away its children, in the picture and the text twin
  // alike, and zoom steps by half again about the term last chosen.
  await press(page, 'view', '[data-perspective="hierarchy"]'); await press(page, 'view', '.view[data-view="picture"]');
  await page.waitForFunction(() => document.querySelector('.diagram-note')?.textContent.startsWith('Hierarchy in VOWL'));
  // The first focus may still be arriving: act only once the detail and the diagram are both drawn (change 061's signal),
  // or a late redraw round a new focus starts the folds afresh under the test (change 064).
  await page.waitForSelector('.detail:not([aria-busy]) h2', { state: 'attached' });
  await page.waitForSelector('#diagram:not([aria-busy]) .dg-node');
  const count = () => page.evaluate(() => ({ nodes: document.querySelectorAll('#diagram .dg-node').length,
    twin: document.querySelectorAll('#diagram-twin .dg-terms > li').length,
    folds: [...document.querySelectorAll('#diagram .dg-fold')].map(f => [f.dataset.fold, f.getAttribute('aria-expanded')]),
    twinFolds: document.querySelectorAll('#diagram-twin .dg-twin-fold').length,
    folded: document.querySelector('#diagram-twin .dg-folded')?.textContent || '' }));
  const fold = { start: await count() };
  // The fixture's one parent is on the way to the focus, so it starts open: its −, by the keyboard, folds its children
  // away, and the twin's button shows them again.
  const parent = fold.start.folds[0];
  fold.parent = parent;
  if (parent) {
    const state = v => page.waitForFunction(([id, v]) => document.querySelector(`#diagram .dg-fold[data-fold="${CSS.escape(id)}"]`)?.getAttribute('aria-expanded') === v, [parent[0], v]);
    await page.focus(`#diagram .dg-fold[data-fold="${parent[0]}"]`);
    await page.keyboard.press('Enter');
    await state('false');
    fold.closed = await count();
    await page.$eval(`#diagram-twin .dg-twin-fold[data-fold="${parent[0]}"]`, b => b.click());
    await state('true');
    fold.opened = await count();
  }
  await press(page, 'view', '.diagram-unfold');
  await page.waitForFunction(() => document.querySelector('.diagram-unfold')?.getAttribute('aria-pressed') === 'true');
  fold.all = await count();
  // Zoom: choose a term by the keyboard, then + twice and − once; the view narrows by 1.5 each time about that term.
  const box = () => page.$eval('#diagram svg', s => s.getAttribute('viewBox').split(' ').map(Number));
  const chosen = await page.$eval('#diagram .dg-node:not(.dg-focus)', n => n.dataset.id);
  await page.focus(`#diagram .dg-node[data-id="${chosen}"]`);
  const before = await box();
  await page.click('.diagram-zoom-in'); await page.click('.diagram-zoom-in');
  const inside = await box();
  await page.click('.diagram-zoom-out');
  const back = await box();
  const at = await page.$eval(`#diagram .dg-node[data-id="${chosen}"]`, n => n.getAttribute('transform').replace(/[^0-9.\- ]/g, '').trim().split(/ +/).map(Number));
  fold.zoom = { ratio: before[2] / inside[2], out: back[2] / inside[2], centre: [inside[0] + inside[2] / 2, inside[1] + inside[3] / 2], at };
  seen.fold = fold;
  seen.server = await read();
  await page.setInputFiles('.title-row input[type="file"]', file);
  await page.waitForFunction(() => /draft/i.test(document.querySelector('#source')?.selectedOptions[0]?.textContent || '') || document.querySelectorAll('#source option').length > 1);
  await page.waitForSelector('#diagram .dg-node');
  await page.waitForTimeout(500);
  seen.draft = await read();
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
