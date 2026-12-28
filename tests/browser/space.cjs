// The view has the window (spec 005 V-58 and V-59, change 093): how much of the window the drawing has, what the bar's panels do, and how a
// drawing larger than its pane is moved about: by a wheel, a touchpad, two fingers, the arrow keys and the scroll bars.
// Prints one JSON line of what it saw; the test judges it.
const { press, details } = require('./bar.cjs');
const { chromium } = require('playwright');
(async () => {
  const [url, shots] = process.argv.slice(2);
  const browser = await chromium.launch();
  const errors = [], seen = { sizes: {} };
  const drawn = async page => { await page.waitForSelector('#diagram:not([aria-busy]) .dg-node'); await page.waitForSelector('.detail:not([aria-busy]) h2', { state: 'attached' }); };
  const open = async options => {
    const page = await (await browser.newContext(options)).newPage();
    page.on('pageerror', e => errors.push(String(e)));
    await page.goto(url); await drawn(page);
    return page;
  };
  const space = page => page.evaluate(() => {
    const d = document.querySelector('#diagram').getBoundingClientRect(), root = document.documentElement;
    return { share: d.width * d.height / (innerWidth * innerHeight), scrolls: root.scrollHeight > innerHeight || root.scrollWidth > innerWidth,
             panels: [...document.querySelectorAll('.panel, .detail-pane')].filter(p => p.checkVisibility()).length };
  });
  for (const [name, width, height] of [['laptop', 1440, 800], ['small', 1024, 700], ['phone', 390, 844]]) {
    const page = await open({ viewport: { width, height } });
    const told = seen.sizes[name] = await space(page);
    if (shots) await page.screenshot({ path: `${shots}/${name}.png` });
    // Every button of the bar is whole and inside the window, and so is each panel it opens.
    told.outside = await page.evaluate(() => [...document.querySelectorAll('.title-row button, #source, #search')].filter(b => b.checkVisibility())
      .filter(b => { const r = b.getBoundingClientRect(); return r.left < 0 || r.right > innerWidth || r.top < 0; }).map(b => b.textContent));
    for (const menu of ['about', 'view', 'actions']) {
      await page.click(`[data-menu="${menu}"]`);
      if (await page.evaluate(() => [...document.querySelectorAll('.panel')].filter(p => p.checkVisibility())
        .some(p => { const r = p.getBoundingClientRect(); return r.left < 0 || r.right > innerWidth || r.bottom > innerHeight; }))) told.outside.push(menu);
    }
    await page.keyboard.press('Escape');
    // Planted: something as tall as the old heading, above the view again, is caught by the same measure.
    await page.$eval('.site-header', h => { h.style.paddingBottom = '300px'; });
    told.planted = (await space(page)).share;
    await page.context().close();
  }

  const page = await open({ viewport: { width: 1200, height: 700 } });
  const shown = () => page.evaluate(() => [...document.querySelectorAll('.panel')].filter(p => p.checkVisibility()).map(p => p.id));
  await page.click('.about-toggle'); const one = await shown();
  await page.click('.view-toggle'); const two = await shown();
  await page.click('.perspective[data-perspective="hierarchy"]'); const kept = await shown();
  await page.keyboard.press('Escape');
  const escaped = { panels: await shown(), focus: await page.evaluate(() => document.activeElement.className) };
  await page.click('.view-toggle'); await drawn(page); await page.mouse.click(30, 400);
  seen.panels = { one, two, kept, escaped, outside: await shown() };

  // The View button names what is in sight, also where an address chose it.
  const named = async hash => { await page.evaluate(h => { location.hash = h; }, hash); await page.waitForTimeout(300); await drawn(page); return page.textContent('.view-toggle .button-now'); };
  seen.named = [await named('perspective=links'), await named('perspective=links&view=uml'), await named('perspective=hierarchy')];

  // The whole tree, unfolded and enlarged, is larger than the pane.
  await press(page, 'view', '.diagram-unfold');
  for (let i = 0; i < 4; i++) await page.click('.diagram-zoom-in');
  const view = async () => (await page.getAttribute('.diagram-svg', 'viewBox')).split(' ').map(Number);
  const moved = async act => { const a = await view(); await act(); await page.waitForTimeout(60); const b = await view(); return { x: Math.round(b[0] - a[0]), y: Math.round(b[1] - a[1]), size: b[2] / a[2] }; };
  const centre = () => page.click('.diagram-fit').then(async () => { for (let i = 0; i < 4; i++) await page.click('.diagram-zoom-in'); await page.mouse.move(600, 350); });
  await centre();
  seen.bars = await page.$$eval('#diagram .scroll-bar', b => b.map(x => !x.hidden));
  seen.wheel = await moved(() => page.mouse.wheel(0, 60)); await centre();
  seen.across = await moved(() => page.mouse.wheel(60, 0)); await centre();
  seen.shift = await moved(async () => { await page.keyboard.down('Shift'); await page.mouse.wheel(0, 60); await page.keyboard.up('Shift'); }); await centre();
  // Zooming with Ctrl keeps what is under the pointer where it is.
  const under = async () => {
    const [x, y, w, h] = await view(), box = await page.$eval('.diagram-svg', s => { const r = s.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; });
    const scale = Math.max(w / box[2], h / box[3]);
    return [x + w / 2 + (400 - box[0] - box[2] / 2) * scale, y + h / 2 + (300 - box[1] - box[3] / 2) * scale];
  };
  await page.mouse.move(400, 300);
  const before = await under();
  seen.zoom = await moved(async () => { await page.keyboard.down('Control'); await page.mouse.wheel(0, -100); await page.keyboard.up('Control'); });
  const after = await under();
  seen.zoom.drift = Math.hypot(after[0] - before[0], after[1] - before[1]); await centre();
  await page.focus('#diagram');
  seen.keys = { down: await moved(() => page.keyboard.press('ArrowDown')), right: await moved(() => page.keyboard.press('ArrowRight')) }; await centre();
  // Dragging the thumb of a scroll bar, and pressing beside it.
  const thumb = await page.locator('#diagram .scroll-x .scroll-thumb').boundingBox();
  seen.thumb = await moved(async () => { await page.mouse.move(thumb.x + thumb.width / 2, thumb.y + 7); await page.mouse.down(); await page.mouse.move(thumb.x + thumb.width / 2 + 40, thumb.y + 7, { steps: 4 }); await page.mouse.up(); });
  await centre();
  seen.track = await moved(async () => { const b = await page.locator('#diagram .scroll-x').boundingBox(); await page.mouse.click(b.x + b.width - 4, b.y + 7); });
  // However far it is scrolled, some of the drawing stays in sight.
  await centre();
  for (let i = 0; i < 40; i++) await page.mouse.wheel(3000, 3000);
  seen.lost = await page.evaluate(() => { const d = document.querySelector('#diagram').getBoundingClientRect(); return ![...document.querySelectorAll('.dg-node .dg-shape')].some(n => { const r = n.getBoundingClientRect(); return r.right > d.left && r.left < d.right && r.bottom > d.top && r.top < d.bottom; }); });
  await page.click('.diagram-fit');
  seen.fitted = await page.$$eval('#diagram .scroll-bar', b => b.every(x => x.hidden));
  // The map moves the same way, and never past its own edge.
  await press(page, 'view', '.view[data-view="map"]'); await page.waitForSelector('.map-label');
  const map = () => page.evaluate(() => { const m = window.prontoviewMap; return [m.zoom, m.panX, m.panY]; });
  await page.mouse.move(600, 350);
  await page.mouse.wheel(0, 200); const still = await map();
  await page.click('.map-zoom-in'); const larger = await map();
  await page.mouse.move(600, 350); await page.mouse.wheel(0, 50); const down = await map();
  await page.click('.map-fit'); seen.map = { still, larger, down, fit: await map() };

  // The details open when a term is chosen; closed by the person, they stay closed until asked for.
  await press(page, 'view', '.view[data-view="picture"]'); await drawn(page);
  const other = () => page.locator('#diagram .dg-node:not(.dg-focus) .dg-shape').first();
  const isOpen = () => page.isVisible('#detail-pane');
  const start = await isOpen();
  await other().click(); await drawn(page); const chosen = await isOpen();
  await page.click('.details-close'); const back = await page.evaluate(() => document.activeElement.className);
  await other().click(); await drawn(page); const stays = await isOpen();
  await page.locator('#diagram .dg-focus .dg-shape').click(); const again = await isOpen();
  await details(page);
  seen.details = { start, chosen, back, stays, again, focus: await page.evaluate(() => document.activeElement.id) };

  // Two fingers on a touch screen pinch the drawing.
  const phone = await open({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
  const cdp = await phone.context().newCDPSession(phone);
  const fingers = (type, gap) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x: 195 - gap, y: 300, id: 1 }, { x: 195 + gap, y: 300, id: 2 }] });
  const width = async () => Number((await phone.getAttribute('.diagram-svg', 'viewBox')).split(' ')[2]);
  const was = await width();
  await fingers('touchStart', 40); for (const gap of [50, 60, 70, 80]) await fingers('touchMove', gap); await fingers('touchEnd');
  seen.pinch = await width() / was;
  await phone.click('#diagram .dg-node:not(.dg-focus) .dg-shape >> nth=0'); await phone.waitForSelector('#detail-pane:not([hidden])');
  seen.sheet = await phone.evaluate(() => { const d = document.querySelector('#diagram').getBoundingClientRect(), p = document.querySelector('#detail-pane').getBoundingClientRect(); return { drawing: d.height / innerHeight, details: p.height / innerHeight, below: p.top >= d.bottom - 1 }; });
  console.log(JSON.stringify({ ...seen, errors }));
  await browser.close();
})().catch(error => { console.error(error); process.exit(1); });
