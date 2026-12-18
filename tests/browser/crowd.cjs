// Focuses a term with many children and many parents and measures whether any two shapes or labels in the VOWL diagram
// overlap (the ring before change 058).
// Prints one JSON line of what it saw; the Python test judges it.
const { chromium } = require('playwright');
(async () => {
  const [url, word, shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 900 } });
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(url);
  await page.waitForSelector('#diagram .dg-node');
  await page.focus('#search');
  await page.keyboard.type(word);
  await page.waitForSelector('#results li');
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('Enter');
  await page.waitForFunction(w => document.querySelector('#diagram .dg-focus')?.getAttribute('aria-label')?.includes(w), word);
  const seen = { focus: await page.getAttribute('#diagram .dg-node.dg-focus', 'aria-label') };
  seen.labels = await page.$$eval('#diagram .dg-node, #diagram .dg-label', nodes => nodes.length);
  seen.overlaps = await page.$$eval('#diagram .dg-node .dg-shape, #diagram .dg-label .dg-label-box', nodes => {
    const boxes = nodes.map(n => [n.parentNode.getAttribute('aria-label') || n.parentNode.dataset.id, n.getBoundingClientRect()]);
    const found = [];
    for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
      const [a, p] = boxes[i], [b, q] = boxes[j];
      if (p.left < q.right - 1 && q.left < p.right - 1 && p.top < q.bottom - 1 && q.top < p.bottom - 1) found.push([a, b]);
    }
    return found;
  });
  if (shot) await page.screenshot({ path: shot });
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})();
