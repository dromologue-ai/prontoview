// The VOWL diagram in a real browser (the radial picture before change 060): the starting view of a crowded source, then
// a term dragged and a term moved with Alt and an arrow key. Shapes and labels are measured for overlap after each step.
// Prints one JSON line; the Python test judges it.
const { press } = require('./bar.cjs');
const { chromium } = require('playwright');
const overlaps = page => page.$$eval('#diagram .dg-node .dg-shape, #diagram .dg-label .dg-label-box', nodes => {
  const boxes = nodes.map(n => [n.parentNode.dataset.id, n.getBoundingClientRect()]), found = [];
  for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
    const [a, p] = boxes[i], [b, q] = boxes[j];
    if (p.left < q.right - 1 && q.left < p.right - 1 && p.top < q.bottom - 1 && q.top < p.bottom - 1) found.push([a, b]);
  }
  return found;
});
const centre = (page, key) => page.$eval(`#diagram .dg-node[data-id="${key}"] .dg-shape`, n => { const r = n.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; });
const focusName = page => page.$eval('#diagram .dg-node.dg-focus', n => n.getAttribute('aria-label').split(',')[0]);
(async () => {
  const [url, shot, width = '1400', height = '900'] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: Number(width), height: Number(height) } });
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(url);
  await page.waitForSelector('#diagram .dg-node.dg-focus');
  await page.waitForTimeout(300);
  const seen = { focus: await focusName(page), labels: await page.locator('#diagram .dg-node, #diagram .dg-label').count() };
  seen.start = await overlaps(page);
  // The diagram in view, and the first child that is in view to drag.
  await page.$eval('#diagram', n => n.scrollIntoView({ block: 'end' }));
  const child = await page.$$eval('#diagram .dg-node:not(.dg-focus)', nodes => nodes.find(n => {
    const r = n.getBoundingClientRect(); return r.top > 0 && r.bottom < innerHeight && r.left > 0 && r.right < innerWidth;
  })?.dataset.id);
  // Drag the first child well away from where it was: it stays where it is dropped, the focus does not change, and nothing overlaps.
  const [x, y] = await centre(page, child);
  const box = await page.$eval('#diagram', n => { const r = n.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; });
  const target = [box[0] + box[2] * 0.15, Math.max(box[1], 0) + (Math.min(box[1] + box[3], 700) - Math.max(box[1], 0)) * 0.2];
  await page.mouse.move(x, y); await page.mouse.down();
  for (let i = 1; i <= 10; i++) await page.mouse.move(x + (target[0] - x) * i / 10, y + (target[1] - y) * i / 10);
  await page.mouse.up();
  const [dx, dy] = await centre(page, child);
  seen.dropped = Math.round(Math.hypot(dx - target[0], dy - target[1]));
  seen.focusAfterDrag = await focusName(page);
  seen.afterDrag = await overlaps(page);
  // Move it with the keyboard: Alt and the right arrow move it 16 pixels.
  await page.focus(`#diagram .dg-node[data-id="${child}"]`);
  await page.keyboard.press('Alt+ArrowRight');
  const [kx] = await centre(page, child);
  seen.keyMove = Math.round(kx - dx);
  seen.afterKey = await overlaps(page);
  if (shot) await page.screenshot({ path: shot });
  // Reset puts it back on the circle; a plain click still opens the term.
  await press(page, 'view', 'text=Reset layout');
  await page.waitForTimeout(300);
  await page.$eval('#diagram', n => n.scrollIntoView({ block: 'end' }));
  const [rx, ry] = await centre(page, child);
  seen.reset = Math.round(Math.hypot(rx - x, ry - y));
  const name = (await page.getAttribute(`#diagram .dg-node[data-id="${child}"]`, 'aria-label')).split(',')[0];
  await page.click(`#diagram .dg-node[data-id="${child}"] .dg-shape`);
  await page.waitForFunction(n => document.querySelector('#diagram .dg-node.dg-focus')?.getAttribute('aria-label').startsWith(n + ','), name);
  seen.clicked = await focusName(page);
  seen.clickedName = name;
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})();
