// The hierarchy with its links apart and the picture in the VOWL notation (change 056), read once from the server and once
// from the same file opened as a draft, so the page is shown to draw both alike. Prints one JSON line; the Python test
// judges it.
const { chromium } = require('playwright');
(async () => {
  const [url, shop, shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  const errors = [], seen = {};
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  const overlaps = () => page.$$eval('.ring-node', nodes => {
    const boxes = nodes.map(n => n.getBoundingClientRect());
    let found = 0;
    for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
      const a = boxes[i], b = boxes[j];
      if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) found++;
    }
    return found;
  });
  const read = async () => {
    const told = {};
    await page.waitForSelector('#links > li');
    told.hierarchy = await page.$$eval('#tree > li > .tree-label', l => l.map(x => x.textContent));
    told.links = await page.$$eval('#links > li > .tree-label', l => l.map(x => x.textContent));
    told.ends = await page.$$eval('#links > li > .tree-ends', l => l.map(x => x.textContent.trim()));
    await page.click('#tree > li:has(> .tree-label:text-is("Order"))');
    await page.waitForFunction(() => document.querySelector('.ring-focus')?.textContent.startsWith('Order'));
    await page.waitForTimeout(300);
    told.vias = await page.$$eval('.ring-via', v => v.map(x => [x.firstChild.textContent, [...x.classList].find(c => c.startsWith('vowl-'))]).sort());
    told.elements = Object.fromEntries(await page.$$eval('.ring-node', n => n.map(x => [x.firstChild.textContent, [...x.classList].find(c => c.startsWith('vowl-')) || null])));
    told.overlaps = await overlaps();
    if (shot) await page.screenshot({ path: shot.replace('.png', `-${Object.keys(seen).length}.png`) });
    told.picture = await page.$$eval('.ring-node', n => n.map(x => x.dataset.key).sort());
    await page.click('.view[data-view="text"]');
    told.twin = await page.$$eval('#twin button', n => n.map(x => x.dataset.key).sort());
    told.twinText = await page.$$eval('#twin li', l => l.map(x => x.textContent));
    await page.click('.view[data-view="picture"]');
    // A data link: its domain on the left and, with no range named, a literal on the right.
    await page.click('#links > li:has(> .tree-label:text-is("sku"))');
    await page.waitForFunction(() => document.querySelector('.ring-focus')?.textContent.startsWith('sku'));
    told.sku = Object.fromEntries(await page.$$eval('.ring-node', n => n.map(x => [x.firstChild.textContent, [...x.classList].find(c => c.startsWith('vowl-')) || null])));
    return told;
  };
  await page.goto(url);
  await page.waitForSelector('.ring-focus');
  seen.server = await read();
  await page.setInputFiles('.title-row input[type="file"]', shop);
  await page.waitForFunction(() => /draft/i.test(document.querySelector('#source')?.selectedOptions[0]?.textContent || '') || document.querySelectorAll('#source option').length > 1);
  await page.waitForSelector('.ring-focus');
  await page.waitForTimeout(500);
  seen.draft = await read();
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
