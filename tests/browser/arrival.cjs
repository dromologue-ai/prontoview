// Change 100: a page that explains something step by step links each step to the items it touched, and shows them beside it.
// arrival.cjs HOST OTHER SERVER PUBLISHED FRAMED OPEN SHOTS: a host's site, a site of another origin, the local server, a published
// site that allows no frame, one that allows its own origin's, and one that sets no limit, each with pages that try to frame it.
const { chromium } = require('playwright');
const [host, other, server, published, framed, open_, shots] = process.argv.slice(2);
const EX = 'https://example.org/clinic/', T = 'https://example.org/terms#';
const settled = async at => {
  await at.waitForFunction(() => document.querySelector('.detail h2, #data-pane h2') && !document.querySelector('.detail[aria-busy], #diagram[aria-busy], #data-pane[aria-busy]'));
  await at.waitForTimeout(150);
};
const link = (base, params) => `${base}#${new URLSearchParams(params)}`;
const strip = at => at.evaluate(() => {
  const s = document.querySelector('.named-strip');
  return s.hidden ? null : { items: [...s.querySelectorAll('li')].map(l => l.textContent), missing: s.querySelector('[role=status]')?.textContent ?? '',
    notes: [...s.querySelectorAll(':scope > .note')].map(n => n.textContent) };
});
const marks = at => at.evaluate(() => {
  const box = document.querySelector('.diagram-svg').getBoundingClientRect();
  return { shapes: [...document.querySelectorAll('.diagram-svg .dg-named')].map(g => g.getAttribute('aria-label')).sort(),
    rings: document.querySelectorAll('.diagram-svg .dg-named-ring').length,
    outside: [...document.querySelectorAll('.diagram-svg .dg-named-ring')].filter(r => { const b = r.getBoundingClientRect(); return b.left < box.left || b.right > box.right || b.top < box.top || b.bottom > box.bottom
      || [...document.querySelectorAll('.diagram-bar, .diagram-zoom')].some(o => { const c = o.getBoundingClientRect(); return b.left < c.right && b.right > c.left && b.top < c.bottom && b.bottom > c.top; }); }).length,
    twin: [...document.querySelectorAll('#diagram-twin li')].map(l => l.querySelector('button')?.textContent ?? l.textContent).filter(w => w.includes(', marked')).sort(),
    focus: document.querySelector('.detail h2')?.textContent, view: document.querySelector('.button-now').textContent };
});
const leads = at => at.evaluate(() => ({ bar: document.querySelector('.back-link').hidden ? null : { href: document.querySelector('.back-link').href, words: document.querySelector('.back-link').textContent },
  about: document.querySelector('.home').hidden ? null : { href: document.querySelector('.home').href, words: document.querySelector('.home').textContent },
  title: document.querySelector('.brand').href ?? null, markup: document.querySelectorAll('.back-link b, .home b').length }));

(async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await context.newPage();
  const seen = { errors: [], sent: [] };
  page.on('pageerror', e => seen.errors.push(String(e)));
  page.on('request', r => { if (r.url().includes('back')) seen.sent.push(r.url()); });
  const viewer = `${host}viewer/`;
  const open = async (url, on = page) => { await on.goto('about:blank'); await on.goto(url); await settled(on); };
  const four = [EX + 'ada', EX + 'group9', EX + 'scans', EX + 'far40'].join(' ');

  // Four items, one of them forty steps from the first, and one of them far beyond what one drawing holds.
  await open(link(viewer, { source: 'records', items: four }));
  seen.four = { strip: await strip(page), marks: await marks(page), hash: page.url() };
  if (shots) await page.screenshot({ path: `${shots}/four.png` });
  await page.reload(); await settled(page);
  seen.reloaded = (await marks(page)).shapes;
  // Opening another keeps the marks and moves the focus; going back returns.
  await page.click('.named-strip li:nth-child(3) button'); await settled(page);
  seen.moved = { marks: await marks(page), strip: await strip(page) };
  await page.goBack(); await settled(page);
  seen.returned = (await marks(page)).focus;
  // Folding one's parent away folds it, as for any other term; the marks can be cleared by keyboard.
  await page.focus('.named-strip > button'); await page.keyboard.press('Enter'); await settled(page);
  seen.cleared = { strip: await strip(page), shapes: (await marks(page)).shapes, hash: page.url(), at: await page.evaluate(() => document.activeElement.id) };

  await open(link(viewer, { source: 'records', items: [EX + 'ada', EX + 'nobody"><b>x</b>', EX + 'scans', EX + 'group9'].join(' ') }));
  seen.unknown = { strip: await strip(page), shapes: (await marks(page)).shapes, markup: await page.evaluate(() => document.querySelectorAll('.named-strip b').length) };
  await open(link(viewer, { source: 'records', items: [EX + 'no-one', EX + 'nothing'].join(' ') }));
  seen.none = { strip: await strip(page), focus: (await marks(page)).focus };
  await open(link(viewer, { source: 'records', items: Array.from({ length: 14 }, (_, i) => `${EX}far${i + 1}`).join(' ') }));
  seen.many = { strip: await strip(page), shapes: (await marks(page)).shapes.length };

  // The ontology's own drawings, and the data's others.
  const classes = [T + 'Person', T + 'Agent', T + 'holds'].join(' ');
  for (const [where, base] of [['ontology', viewer], ['published', framed]]) for (const [perspective, view] of [['hierarchy', ''], ['links', ''], ['links', 'uml'], ['concepts', ''], ['hierarchy', 'map']]) {
    await open(link(base, { source: 'terms', items: classes, ...(perspective === 'hierarchy' ? {} : { perspective }), ...(view ? { view } : {}) }));
    (seen[where] ||= {})[`${perspective} ${view}`.trim()] = { strip: await strip(page), shapes: (await marks(page)).shapes,
      tiles: await page.evaluate(() => ({ drawn: document.querySelectorAll('.map-named').length, twin: [...document.querySelectorAll('#map-twin li')].map(l => l.textContent).filter(t => t.includes('marked')) })) };
  }
  await open(link(viewer, { source: 'records', items: four, view: 'picture', layer: 'data' }));
  seen.ring = { strip: await strip(page), named: await page.evaluate(() => [...document.querySelectorAll('.ring-node.named')].map(n => n.getAttribute('aria-label'))),
    twin: await page.evaluate(() => [...document.querySelectorAll('#twin button')].map(b => b.textContent).filter(t => t.includes('marked'))), hash: page.url() };
  await open(link(viewer, { source: 'opened', items: four }));
  seen.asData = { strip: await strip(page), heading: await page.textContent('#data-pane h2') };
  await page.click('.named-strip li:nth-child(2) button'); await settled(page);
  seen.asDataMoved = { strip: await strip(page), heading: await page.textContent('#data-pane h2') };

  // The way back.
  const back = { source: 'records', focus: EX + 'ada' };
  await open(link(viewer, { ...back, back: '../steps/3?at=a%2Fb#here', 'back-label': 'Back to <b>step</b> 3\u202e' }));
  seen.back = await leads(page);
  if (shots) await page.screenshot({ path: `${shots}/back.png` });
  await page.click('.named-strip, .detail h2').catch(() => {});
  await page.fill('#search', 'Scans'); await page.waitForSelector('#results li'); await page.keyboard.press('ArrowDown'); await page.keyboard.press('Enter'); await settled(page);
  seen.backKept = await leads(page);
  await page.click('.back-link'); await page.waitForLoadState();
  seen.followed = page.url();
  seen.refused = {};
  const origin = new URL(host).host;
  for (const bad of ['https://evil.example/', `http://${origin}/steps/3`, '//evil.example/', '/\\evil.example/', '\\\\evil.example/', '\\/evil.example', ' //evil.example', '/\t/evil.example', '\n//evil.example',
    '/%2Fevil.example', '/%5cevil.example', '/%252fevil.example', '/%09/evil.example', '/./%2F/evil.example', '/.//evil.example', '/a/..//evil.example', 'javascript:alert(1)', 'java\tscript:alert(1)', 'JaVaScRiPt:alert(1)',
    'data:text/html,<script>alert(1)</script>', '/x"onclick="alert(1)', '/steps/<script>', 'http:evil.example', 'http:/evil.example', '///evil.example', '/\u00a0/evil.example', 'x'.repeat(2001)]) {
    // Each arrives as the page round a view would send it, by a change of what follows the #.
    await page.goto(link(viewer, { ...back, back: bad, 'back-label': 'Trust me' }));
    await page.waitForFunction(() => !location.hash.includes('back'), null, { timeout: 3000 }).catch(() => {});
    const got = await leads(page);
    if (got.bar || got.about?.words !== 'Back to our site' || got.about.href !== host || got.title !== host || page.url().includes('back')) seen.refused[bad.slice(0, 40)] = got;
  }
  await open(link(viewer, { ...back, back: '//evil.example/', 'back-label': 'Trust me' }));
  seen.refusedAtFirst = await leads(page);
  await open(link(viewer, { ...back, back: '/steps/4' }));
  seen.unlabelled = await leads(page);

  // Frames: a page of the same origin and one of another, each trying to show the view.
  const shown = async (site, src) => {
    const p = await context.newPage();
    await p.goto(`${site}frame.html`);
    await p.evaluate(s => { document.querySelector('iframe').src = s; }, src);
    await p.waitForTimeout(4000);
    const inner = p.frames().at(-1);
    const words = await inner.evaluate(() => ({ detail: document.querySelector('.detail h2')?.textContent ?? '', all: document.body.innerText })).catch(() => ({ detail: '', all: '' }));
    await p.close();
    return { shown: !!words.detail, words: words.all.slice(0, 200) };
  };
  const at = { source: 'records', items: four, form: 'compact' };
  const tried = {
    same: shown(host, link(viewer, at)), other: shown(other, link(viewer, at)),
    closedSame: shown(host, link(`${host}closed/`, at)), closedOther: shown(other, link(`${host}closed/`, at)),
    publishedSame: shown(published, link(published, at)), publishedOther: shown(other, link(published, at)),
    framedSame: shown(framed, link(framed, at)), framedOther: shown(other, link(framed, at)),
    openSame: shown(open_, link(open_, at)), openOther: shown(other, link(open_, at)), openPlain: shown(other, link(open_, { source: 'records', focus: EX + 'ada' })),
    nested: shown(other, `${framed}frame.html?${encodeURIComponent(link(framed, at))}`),
  };
  seen.frames = Object.fromEntries(await Promise.all(Object.entries(tried).map(async ([name, told]) => [name, await told])));
  const sandboxed = await context.newPage();
  await sandboxed.goto(`${other}frame.html?sandbox`); await sandboxed.evaluate(s => { document.querySelector('iframe').src = s; }, link(framed, at)); await sandboxed.waitForTimeout(1200);
  seen.frames.sandboxed = await sandboxed.frames()[1].evaluate(() => !!document.querySelector('.detail h2')).catch(() => false);
  await sandboxed.close();
  // Its own window is never refused.
  await open(link(published, at));
  seen.ownWindow = await marks(page);

  // The compact form, in the host's page, worked by keyboard alone; then moved to the next step by the page round it.
  const step = await context.newPage();
  step.on('pageerror', e => seen.errors.push(String(e)));
  await step.setViewportSize({ width: 1200, height: 700 });
  await step.goto(`${host}frame.html`);
  await step.evaluate(s => { document.querySelector('iframe').src = s; }, link(viewer, { ...at, back: '/steps/3' }));
  await step.waitForTimeout(500);
  const inner = step.frames()[1];
  await settled(inner);
  if (shots) await step.screenshot({ path: `${shots}/compact.png` });
  const visible = () => inner.evaluate(() => ({ bar: [...document.querySelectorAll('.site-header *')].filter(n => n.children.length === 0 && n.getClientRects().length && !n.closest('.visually-hidden') && n.textContent.trim()).map(n => n.textContent.trim()),
    drawing: !!document.querySelector('.diagram-svg').getClientRects().length, words: !!document.querySelector('#diagram-twin').getClientRects().length,
    detail: !!document.querySelector('.detail').getClientRects().length && document.querySelector('.detail h2').textContent,
    skip: document.querySelector('.skip').getAttribute('href'), sideways: document.documentElement.scrollWidth > innerWidth }));
  seen.compact = { first: await visible(), strip: await strip(inner), marks: await marks(inner) };
  const reached = [];
  await step.focus('#before');
  for (let i = 0; i < 60; i++) {
    await step.keyboard.press('Tab');
    const told = await inner.evaluate(() => document.hasFocus() && document.activeElement !== document.body ? (document.activeElement.getAttribute('aria-label') || document.activeElement.textContent).trim() : null).catch(() => null);
    if (told) reached.push(told); else if (reached.length) break;
    if (told === 'Show as text') { await step.keyboard.press('Enter'); await step.waitForTimeout(100); seen.compact.text = await visible(); await step.keyboard.press('Enter'); await step.waitForTimeout(100); }
  }
  seen.compact.reached = reached;
  const steps = await step.evaluate(() => history.length);
  await inner.focus('.named-strip li:nth-child(2) button'); await step.keyboard.press('Enter'); await settled(inner);
  seen.compact.opened = { ...(await visible()), steps: await step.evaluate(() => history.length) - steps };
  await inner.focus('.details-close'); await step.keyboard.press('Enter');
  seen.compact.closed = (await visible()).detail;
  await step.evaluate(s => { document.querySelector('iframe').src = s; }, link(viewer, { source: 'records', items: [EX + 'scans', EX + 'bob'].join(' '), form: 'compact' }));
  await step.waitForTimeout(400); await settled(inner);
  seen.compact.next = { strip: await strip(inner), shapes: (await marks(inner)).shapes };
  await step.setViewportSize({ width: 390, height: 700 }); await step.waitForTimeout(200);
  seen.compact.phone = await visible();
  if (shots) await step.screenshot({ path: `${shots}/compact-phone.png` });

  // An address that uses none of this, and the local server, which nobody may frame.
  await open(link(viewer, back));
  seen.plain = { strip: await strip(page), leads: await leads(page), hash: page.url(), compact: await page.evaluate(() => document.body.classList.contains('compact')) };
  await open(server); // signs in
  seen.serverFrames = [await shown(host, server), await shown(other, server)].map(s => s.shown);
  await browser.close();
  console.log(JSON.stringify(seen));
})().catch(e => { console.error(e); process.exit(1); });
