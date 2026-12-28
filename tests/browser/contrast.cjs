const { opened, closed, press, details } = require('./bar.cjs');
// The contrast scan shared by the theme tests (change 069): every visible piece of text, measured against the ground
// composed from its ancestors, and the same scan run on every view and panel the page offers.
// Every visible piece of text in the page, with the colour it is drawn in and the ground under it, composed from the
// backgrounds of its ancestors. Text drawn in SVG is left to the diagram's own checks. Returns the pairs under the
// threshold: 4.5:1, or 3:1 for large text (WCAG 2.2, 1.4.3).
function scan() {
  const parse = value => {
    const m = /rgba?\(([^)]+)\)/.exec(value);
    if (!m) return null;
    const p = m[1].split(/[\s,/]+/).filter(Boolean).map(Number);
    return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1];
  };
  const over = (top, under) => [0, 1, 2].map(i => top[i] * top[3] + under[i] * (1 - top[3])).concat(1);
  const lum = c => {
    const [r, g, b] = c.slice(0, 3).map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
  const ground = start => {
    const layers = [];
    for (let e = start; e; e = e.parentElement) {
      const c = parse(getComputedStyle(e).backgroundColor);
      if (c && c[3] > 0) { layers.push(c); if (c[3] >= 1) break; }
    }
    let colour = [255, 255, 255, 1];
    for (const layer of layers.reverse()) colour = over(layer, colour);
    return colour;
  };
  const name = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + [...e.classList].map(c => '.' + c).join('');
  const failures = [];
  let checked = 0;
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const done = new Set();
  for (let t = walker.nextNode(); t; t = walker.nextNode()) {
    const e = t.parentElement;
    if (!e || done.has(e) || !t.textContent.trim() || e.closest('svg, .visually-hidden, option')) continue;
    done.add(e);
    const box = e.getBoundingClientRect();
    if (!box.width || !box.height || !e.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
    const style = getComputedStyle(e);
    const under = ground(e);
    const ink = over(parse(style.color), under);
    const size = parseFloat(style.fontSize), bold = Number(style.fontWeight) >= 700;
    const need = size >= 24 || (bold && size >= 18.66) ? 3 : 4.5;
    const r = ratio(ink, under);
    checked += 1;
    if (r < need) failures.push({ element: name(e), text: t.textContent.trim().slice(0, 40), ratio: Math.round(r * 100) / 100 });
  }
  return { checked, failures };
}

// Each view and panel a person reaches from the first page, scanned in turn.
async function everyView(page) {
  const seen = {};
  seen.first = await page.evaluate(scan);
  for (const [name, panel] of [['menu', 'actions'], ['about', 'about'], ['choices', 'view']]) {
    await opened(page, panel);
    seen[name] = await page.evaluate(scan);
    await closed(page, panel);
  }
  await details(page);
  seen.details = await page.evaluate(scan);
  const views = await page.$$eval('.view[data-view]:not([hidden])', b => b.map(x => x.dataset.view));
  for (const view of [...views.filter(v => v !== 'picture'), 'picture']) {
    await press(page, 'view', `.view[data-view="${view}"]`);
    await page.waitForTimeout(400);
    seen[view] = await page.evaluate(scan);
  }
  if (await page.$('.build-own')) {
    await press(page, 'actions', '.build-own');
    await page.waitForTimeout(200);
    seen.guide = await page.evaluate(scan);
    await page.keyboard.press('Escape');
  }
  return seen;
}

module.exports = { scan, everyView };
