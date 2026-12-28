// The map in a real browser: open it, open a cluster, then draw 50,000 tiles and pan for 120 frames, reporting the
// frame rate. Prints one JSON line; the Python test judges it.
const { press } = require('./bar.cjs');
const { chromium } = require('playwright');
(async () => {
  const [url, shot] = process.argv.slice(2);
  const browser = await chromium.launch({ args: ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 1400, height: 860 } });
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  await page.goto(url);
  await page.waitForSelector('.detail h2', { state: 'attached' });
  await press(page, 'view', '.view[data-view="map"]');
  await page.waitForSelector('.map-label');
  const seen = { renderer: await page.getAttribute('#map', 'data-renderer'), labels: await page.locator('.map-label').count(),
                 twin: await page.locator('#map-twin button').count() };
  await page.locator('.map-label').first().click();
  await page.waitForFunction(() => document.querySelectorAll('.map-crumbs .crumb').length >= 2);
  seen.opened = await page.locator('.map-crumbs .crumb').nth(1).textContent();
  if (shot) await page.screenshot({ path: shot });
  seen.fps = await page.evaluate(async () => {
    const map = window.prontoviewMap;
    const tiles = Array.from({ length: 50000 }, (_, i) => ({ iri: 'x:' + i, label: 'Tile ' + i, size: 1 + (i % 97), children: 0 }));
    map.show(tiles);
    const frames = 120;
    const started = performance.now();
    await new Promise(done => {
      let n = 0;
      const step = () => { map.pan(2, 1); if (++n < frames) requestAnimationFrame(step); else done(); };
      requestAnimationFrame(step);
    });
    return Math.round(frames / ((performance.now() - started) / 1000));
  });
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})();
