// The radial picture in a real browser: the starting view of a crowded source, then a term dragged and a term moved
// with Alt and an arrow key. Labels are measured for overlap after each step. Prints one JSON line; the Python test judges it.
const { chromium } = require('playwright');
const overlaps = page => page.$$eval('.ring-node', nodes => {
  const boxes = nodes.map(n => [n.textContent, n.getBoundingClientRect()]), found = [];
  for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
    const [a, p] = boxes[i], [b, q] = boxes[j];
    if (p.left < q.right - 1 && q.left < p.right - 1 && p.top < q.bottom - 1 && q.top < p.bottom - 1) found.push([a, b]);
  }
  return found;
});
const centre = (page, key) => page.$eval(`.ring-node[data-key="${key}"]`, n => { const r = n.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; });
(async () => {
  const [url, shot, width = '1400', height = '900'] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: Number(width), height: Number(height) } });
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(url);
  await page.waitForSelector('.ring-focus');
  await page.waitForTimeout(300);
  const seen = { focus: await page.textContent('.ring-focus'), labels: await page.locator('.ring-node').count() };
  seen.start = await overlaps(page);
  // Drag the first child well away from where it was: it stays where it is dropped, the focus does not change, and nothing overlaps.
  const [x, y] = await centre(page, 'down0');
  const box = await page.$eval('.picture', n => { const r = n.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; });
  const target = [box[0] + box[2] * 0.15, box[1] + box[3] * 0.2];
  await page.mouse.move(x, y); await page.mouse.down();
  for (let i = 1; i <= 10; i++) await page.mouse.move(x + (target[0] - x) * i / 10, y + (target[1] - y) * i / 10);
  await page.mouse.up();
  const [dx, dy] = await centre(page, 'down0');
  seen.dropped = Math.round(Math.hypot(dx - target[0], dy - target[1]));
  seen.focusAfterDrag = await page.textContent('.ring-focus');
  seen.afterDrag = await overlaps(page);
  // Move it with the keyboard: Alt and the right arrow move it 16 pixels.
  await page.focus('.ring-node[data-key="down0"]');
  await page.keyboard.press('Alt+ArrowRight');
  const [kx] = await centre(page, 'down0');
  seen.keyMove = Math.round(kx - dx);
  seen.afterKey = await overlaps(page);
  if (shot) await page.screenshot({ path: shot });
  // Reset puts it back on the circle; a plain click still opens the term.
  await page.click('text=Reset layout');
  const [rx, ry] = await centre(page, 'down0');
  seen.reset = Math.round(Math.hypot(rx - x, ry - y));
  const name = await page.textContent('.ring-node[data-key="down0"]');
  await page.click('.ring-node[data-key="down0"]');
  await page.waitForFunction(n => document.querySelector('.ring-focus')?.textContent === n, name);
  seen.clicked = await page.textContent('.ring-focus');
  seen.clickedName = name;
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})();
