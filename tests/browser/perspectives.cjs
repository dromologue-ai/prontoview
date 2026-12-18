// Every perspective drawn every way (change 058): the vocabulary, the hierarchy, the links and the rules, each as a VOWL
// diagram, a UML class diagram, a map and an outline, read once from the server and once from the same file opened as a
// draft, so the page is shown to draw both alike. Prints one JSON line; the Python test judges it.
const { chromium } = require('playwright');
(async () => {
  const [url, file, shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1100 } });
  const errors = [], seen = {};
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  const NAMES = { vocabulary: 'Vocabulary', hierarchy: 'Hierarchy', links: 'Links', rules: 'Rules' };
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
    for (const perspective of ['vocabulary', 'hierarchy', 'links', 'rules']) {
      await page.click(`[data-perspective="${perspective}"]`);
      for (const visual of ['picture', 'uml', 'map', 'outline']) {
        await page.click(`.view[data-view="${visual}"]`);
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
    await page.click('[data-perspective="hierarchy"]'); await page.click('.view[data-view="picture"]');
    await page.waitForFunction(() => document.querySelector('.diagram-note')?.textContent.startsWith('Hierarchy in VOWL'));
    await page.focus('#diagram .dg-node[data-id$="#Book"]');
    await page.keyboard.press('Enter');
    await page.waitForFunction(() => document.querySelector('.detail h2')?.textContent === 'Book');
    told.keyboard = await page.textContent('.detail h2');
    // Back to the start for the next reading.
    await page.click('[data-perspective="hierarchy"]');
    return told;
  };
  await page.goto(url);
  await page.waitForSelector('#diagram .dg-node');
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
