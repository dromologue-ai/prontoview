// A page in its host's colours (change 103, spec 011 V-69 to V-71), in a real browser: on a host that runs the reading code,
// which is asked with the web build's own page, and on a published site, whose page holds the look. Every visible text on
// every view is measured, every surface is searched for ProntoView's own orange and plum, and what carries meaning is
// compared with a page that has no look. Prints one JSON line; the Python test judges it.
const { opened, closed, press } = require('./bar.cjs');
const { scan, everyView } = require('./contrast.cjs');
const { chromium } = require('playwright');

(async () => {
  const [hosts, still, shots] = process.argv.slice(2);
  const browser = await chromium.launch();
  const out = {}, errors = [];
  const open = async (url, scheme) => {
    const context = await browser.newContext({ viewport: { width: 1400, height: 900 }, colorScheme: scheme });
    const page = await context.newPage();
    page.on('pageerror', e => errors.push(String(e)));
    await page.goto(url);
    await ready(page);
    return page;
  };
  const ready = page => page.waitForSelector('#diagram:not([aria-busy]) .dg-node');
  const surfaces = async page => {
    await opened(page, 'view');
    const told = await page.evaluate(() => {
      const of = (s, what = 'backgroundColor') => getComputedStyle(document.querySelector(s))[what];
      return { ground: of('body'), text: of('body', 'color'), bar: of('.site-header'), panel: of('#view-panel'),
               pressed: of('.perspective[aria-pressed="true"]'), scheme: getComputedStyle(document.documentElement).colorScheme };
    });
    await closed(page, 'view');
    return told;
  };
  // The fill of each kind of shape in the drawing, its sheet, and the two status marks.
  const meaning = async page => {
    const told = {};
    for (const of of ['hierarchy', 'links']) {
      await press(page, 'view', `.perspective[data-perspective="${of}"]`);
      await ready(page);
      const here = await drawnNow(page);
      Object.assign(told, here, { fills: { ...told.fills, ...here.fills } });
    }
    return told;
  };
  const drawnNow = page => page.evaluate(() => {
    const fills = {};
    for (const shape of document.querySelectorAll('#diagram .dg-shape, #diagram .dg-label-box')) {
      const kind = [...shape.parentElement.classList].find(c => c.startsWith('vowl-'));
      if (kind) fills[kind] = getComputedStyle(shape).fill;
    }
    const hex = name => {
      const probe = document.body.appendChild(document.createElement('i'));
      probe.style.color = `var(--${name})`;
      const [r, g, b] = getComputedStyle(probe).color.match(/\d+/g).map(Number);
      probe.remove();
      return '#' + [r, g, b].map(v => v.toString(16).padStart(2, '0')).join('');
    };
    return { fills, sheet: getComputedStyle(document.querySelector('.perspective-diagram')).backgroundColor, status: [hex('green'), hex('red')] };
  });
  // Every visible surface, text and edge drawn in one of ProntoView's own oranges or plums, out of the drawings.
  const left = page => page.evaluate(() => {
    const own = ['c2410c', 'b23c0b', 'ff9a5c', 'fdf1ea', '3b2216', '4a2660', 'd3b5ea', 'efe7f3', '2e2238', '3a1d4d', '9a3412', 'e6dcec', '3a2f44', 'cdbad8',
                 '6a5a78', '17151a', '1c1a20', '25222a', '2c2830', 'c2bbc9', 'a8a0b0', '5a5461', '38343d']
      .map(h => `rgb(${[0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)).join(', ')})`);
    const found = new Set();
    for (const e of document.querySelectorAll('body, body *')) {
      if (e.closest('svg') || !e.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
      const s = getComputedStyle(e);
      for (const what of ['color', 'backgroundColor', ...['Top', 'Right', 'Bottom', 'Left'].filter(x => s[`border${x}Width`] !== '0px').map(x => `border${x}Color`)]) {
        if (own.includes(s[what])) found.add(`${e.tagName.toLowerCase()}.${[...e.classList].join('.')} ${what} ${s[what]}`);
      }
    }
    return [...found];
  });
  const everyLeft = async page => {
    const found = new Set(await left(page));
    for (const panel of ['view', 'about', 'actions']) { await opened(page, panel); (await left(page)).forEach(f => found.add(f)); await closed(page, panel); }
    return [...found].sort();
  };
  const toData = async page => {
    await page.selectOption('#source', 'records');
    await page.waitForFunction(() => document.querySelector('.banner h1')?.textContent.toLowerCase() === 'records');
    await ready(page);
    await press(page, 'view', '.view[data-view="picture"]');
    await page.waitForSelector('.ring-focus');
  };
  // The ground of each kind of drawing, and one pixel of a tile of the map as it is on the screen.
  const sheets = async (page, told) => {
    told.sheets = {};
    const ground = s => page.$eval(s, e => getComputedStyle(e).backgroundColor);
    told.sheets.diagram = await ground('#diagram');
    await press(page, 'view', '.view[data-view="map"]');
    await page.waitForSelector('#map .map-label');
    await page.waitForTimeout(400);
    told.sheets.map = await ground('#map');
    const box = await page.locator('#map').boundingBox();
    const shot = (await page.screenshot({ clip: { x: box.x + box.width / 3, y: box.y + box.height / 3 * 2, width: 1, height: 1 } })).toString('base64');
    told.tile = await page.evaluate(async data => {
      const image = new Image(); image.src = `data:image/png;base64,${data}`; await image.decode();
      const g = new OffscreenCanvas(1, 1).getContext('2d'); g.drawImage(image, 0, 0);
      return [...g.getImageData(0, 0, 1, 1).data].slice(0, 3);
    }, shot);
    await toData(page);
    told.sheets.picture = await ground('#picture');
  };
  const shoot = async (page, name) => { if (shots) await page.screenshot({ path: `${shots}/${name}.png` }); };
  const names = page => page.$$eval('.themes button', b => b.map(x => x.textContent));

  // Each device asks for the scheme the host does not name.
  for (const [name, url, scheme] of [['gold', `${hosts}gold/`, 'light'], ['paper', `${hosts}paper/`, 'dark'], ['published', still, 'light'], ['plain', `${hosts}plain/`, 'light']]) {
    const page = await open(url, scheme);
    const told = out[name] = { surfaces: await surfaces(page), meaning: await meaning(page), left: await everyLeft(page), names: await names(page) };
    await shoot(page, `${name}-diagram`);
    if (name === 'plain') {
      told.style = await page.evaluate(() => document.documentElement.getAttribute('style') || '');
      told.barLine = await page.$eval('.site-header', h => getComputedStyle(h).boxShadow);
      continue;
    }
    told.views = await everyView(page);
    if (shots) {
      await press(page, 'view', '.view[data-view="map"]'); await page.waitForTimeout(400); await shoot(page, `${name}-map`);
      await opened(page, 'view'); await shoot(page, `${name}-view-menu`); await closed(page, 'view');
    }
    if (name === 'gold') {
      await opened(page, 'about');
      await page.evaluate(() => document.querySelector('.about h2').style.setProperty('color', '#2a2a2a', 'important'));
      out.planted = (await page.evaluate(scan)).failures;
      await closed(page, 'about');
    }
    await sheets(page, told);
    told.left.push(...await everyLeft(page));
    await shoot(page, `${name}-data`);
    told.data = await everyView(page);
    await page.context().close();
  }

  // ProntoView's own dark theme, with no look.
  {
    const page = await open(`${hosts}plain/`, 'dark');
    out.ownDark = { ground: (await surfaces(page)).ground };
    await sheets(page, out.ownDark);
    await shoot(page, 'own-dark-data');
    await page.context().close();
  }

  // A person's own choice, by the menu, on the dark host.
  {
    const page = await open(`${hosts}gold/`, 'light');
    const chosen = out.chosen = { names: await names(page) };
    const theme = async name => { await opened(page, 'actions'); await page.click(`.themes [data-theme="${name}"]`); await closed(page, 'actions'); };
    const contrast = () => press(page, 'actions', '.actions-menu > .toggle[aria-pressed]:not(.reset)');
    await theme('light');
    chosen.light = await surfaces(page);
    await page.reload(); await ready(page);
    chosen.reloaded = await surfaces(page);
    await theme('device');
    chosen.back = await surfaces(page);
    await contrast();
    chosen.high = await surfaces(page);
    chosen.highViews = await everyView(page);
    await contrast();
    chosen.highOff = await surfaces(page);
    await page.context().close();
  }

  // The published page before it has read anything, and one whose look holds what is no colour.
  {
    const context = await browser.newContext({ colorScheme: 'light' });
    const page = await context.newPage();
    await page.route('**/sources.json', () => {});
    await page.goto(still, { waitUntil: 'domcontentloaded' });
    await page.waitForSelector('.site-header', { state: 'attached' });
    out.early = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
    await context.close();
    const other = await browser.newContext({ colorScheme: 'light' }), bad = await other.newPage();
    await bad.route(still, async route => {
      const answer = await route.fetch(), text = await answer.text();
      await route.fulfill({ response: answer, body: text.replace('&quot;bg&quot;:&quot;#0b0b0c&quot;', '&quot;bg&quot;:&quot;url(https://example.org/x)&quot;') });
    });
    await bad.goto(still); await ready(bad);
    out.tampered = await bad.evaluate(() => ({ bg: document.documentElement.style.getPropertyValue('--bg'), ink: document.documentElement.style.getPropertyValue('--ink'),
                                               image: getComputedStyle(document.body).backgroundImage }));
    await other.close();
  }
  out.errors = errors;
  console.log(JSON.stringify(out));
  await browser.close();
})();
