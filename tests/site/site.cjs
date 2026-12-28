// The acceptance test on the Pronto site's hosted viewer: the read-only web build, served by Pronto, showing the
// Calderbank demo ontology. Prints one JSON line of what it saw and exits non-zero when a check fails.
// Usage: node site.cjs URL [screenshot]; the preview password, while the site has one, comes from PRONTO_PREVIEW_PASSWORD.
// SERVED names the release the site serves (tools/served_release.py), HEAD when it is main's build or none is known.
// Change 054: main's check runs whichever release is served, so a check added after v0.16.0 must say the release it
// starts at, as `if (since('v0.21.0')) check(...)`, and the page is held only to the checks its release already had.
const { chromium } = require('playwright');
const bar = require('../browser/bar.cjs');
// From v0.24.0 an ontology is drawn as a VOWL diagram of one perspective (change 060); before, as a ring round the focus.
// The page says which it has by offering perspectives.
const ITEMS = { ring: { all: '.ring-node', shapes: '.ring-node', other: '.ring-node:not(.ring-focus)', area: '.picture', twin: '#twin button' },
                vowl: { all: '#diagram .dg-node, #diagram .dg-edge', shapes: '#diagram .dg-node .dg-shape, #diagram .dg-label .dg-label-box',
                        other: '#diagram .dg-node:not(.dg-focus) .dg-shape', area: '#diagram', twin: '#diagram-twin li' } };
let drawing = ITEMS.ring;
const overlaps = page => page.$$eval(drawing.shapes, nodes => {
  const visible = n => n.getBoundingClientRect().width > 0 && (n.offsetParent !== undefined ? (n.offsetParent || n.closest('svg')) : true);
  const boxes = nodes.filter(visible).map(n => [n.textContent || n.parentNode.dataset.id, n.getBoundingClientRect()]), found = [];
  for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
    const [a, p] = boxes[i], [b, q] = boxes[j];
    if (p.left < q.right - 1 && q.left < p.right - 1 && p.top < q.bottom - 1 && q.top < p.bottom - 1) found.push([a, b]);
  }
  return found;
});
(async () => {
  const [url, shot] = process.argv.slice(2);
  const headers = process.env.PRONTO_PREVIEW_PASSWORD ? { 'X-Pronto-Preview': process.env.PRONTO_PREVIEW_PASSWORD } : {};
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1400, height: 900 }, extraHTTPHeaders: headers });
  const page = await context.newPage();
  const errors = [], seen = {}, failures = [];
  const check = (ok, what) => { if (!ok) failures.push(what); };
  const served = process.env.SERVED || 'HEAD';
  const parts = v => v === 'HEAD' ? [Infinity] : v.replace(/^v/, '').split('.').map(Number);
  const since = v => { const [a, b] = [parts(served), parts(v)]; for (let i = 0; i < 3; i++) if ((a[i] || 0) !== (b[i] || 0)) return (a[i] || 0) > (b[i] || 0); return true; };
  seen.served = served;
  check(since('v0.16.0'), 'the site serves v0.16.0 or later, the oldest release this check knows');
  // The page is settled when nothing it asked for is still on its way and nothing it shows is marked busy. Each step
  // that acts on what a source shows waits for this first: a source still opening redraws the picture, the detail and
  // the title row when its answers arrive, and a click or drag made in that moment lands on what is about to go. Built
  // only from what any release of the page does, so it holds whichever release the site serves (change 054).
  // Playwright's own 'networkidle' is a state of the page's first load and is passed at once afterwards, so the page's
  // requests are counted here instead, and settled means none in flight for half a second.
  let inFlight = 0, quietSince = Date.now();
  const done = () => { inFlight = Math.max(0, inFlight - 1); if (!inFlight) quietSince = Date.now(); };
  page.on('request', () => { inFlight++; });
  page.on('requestfinished', done);
  page.on('requestfailed', done);
  const settled = async () => {
    for (const end = Date.now() + 60000; Date.now() < end;) {
      if (!inFlight && Date.now() - quietSince >= 500) break;
      await page.waitForTimeout(100);
    }
    await page.waitForFunction(() => !document.querySelector('[aria-busy="true"]'), null, { timeout: 60000 });
  };
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  try {
    // A release also tells Pronto, which deploys at once, so the page can be asked for while its host is replaced.
    // 502, 503 and 504 are waited through for up to ten minutes, at the pause the host asks for in Retry-After (held
    // between 0 and 60 seconds) or fifteen seconds; any other answer is judged at once (change 080).
    let response = await page.goto(url, { waitUntil: 'domcontentloaded' });
    seen.waited = 0;
    for (const end = Date.now() + 600000; [502, 503, 504].includes(response.status());) {
      const asked = Number(response.headers()['retry-after']);
      const pause = Number.isFinite(asked) ? Math.min(60, Math.max(0, asked)) * 1000 : 15000;
      if (Date.now() + pause > end) break;
      seen.waited++;
      await page.waitForTimeout(pause);
      errors.length = 0;  // the console's report of the unavailable answer belongs to the page now replaced
      response = await page.goto(url, { waitUntil: 'domcontentloaded' });
    }
    seen.status = response.status();
    seen.csp = response.headers()['content-security-policy'] || '';
    check(seen.status === 200, 'the page answers 200');
    if (seen.status !== 200) throw new Error(`The page answered ${seen.status}`);
    check(/script-src[^;]*'self'/.test(seen.csp) && !/unsafe-inline|unsafe-eval/.test(seen.csp.split(';').find(d => d.trim().startsWith('script-src')) || ''),
          'scripts only from the site itself');
    // From v0.41.0 (change 093) the view has the window: what to look at, what is said of the source and the actions are in
    // panels of the bar, and the details are beside the view only once asked for. An earlier release shows them at once,
    // so which it is is read from the page itself.
    const press = (menu, selector) => barred ? bar.press(page, menu, selector) : page.click(selector);
    await page.waitForSelector('.detail h2', { state: 'attached', timeout: 60000 });
    const barred = !!(await page.$('[data-menu="view"]'));
    if (since('v0.41.0')) {
      seen.space = await page.evaluate(() => {
        const r = document.querySelector('#diagram').getBoundingClientRect();
        return Math.round(100 * r.width * (Math.min(r.bottom, innerHeight) - r.top) / (innerWidth * innerHeight));
      });
      check(seen.space >= 90, 'the view has at least nine tenths of the window (change 093)');
    }
    // Which drawing the page has is read from the page itself, so the check holds whichever release is served.
    const perspectives = !!(await page.$('[data-perspective]'));
    if (perspectives) drawing = ITEMS.vowl;
    // From v0.42.0 an ontology whose things are placed in concepts opens on its concepts, and any other on its hierarchy
    // (change 094). Which it should be is read from the host's own answer about the source shown.
    if (since('v0.42.0')) {
      await page.waitForSelector('#diagram:not([aria-busy]) .dg-node');
      seen.start = await page.evaluate(async () => ({ now: document.querySelector('.perspective[aria-pressed="true"]').dataset.perspective,
        areas: (await (await fetch(`api/overview?source=${encodeURIComponent(document.querySelector('#source').value)}`, { credentials: 'same-origin' })).json()).areas }));
      check(seen.start.now === (seen.start.areas ? 'concepts' : 'hierarchy'), 'an ontology with areas opens on its concepts');
    }
    const session = await page.evaluate(async () => (await fetch('api/session', { credentials: 'same-origin' })).json());
    seen.contract = session.contract.version;
    seen.sources = session.sources.map(s => s.name);
    check(session.read_only === true && session.sources.every(s => !s.editable && !s.file_editable), 'every source read-only');
    check(seen.sources.includes('calderbank'), 'the Calderbank demo is offered');
    // Asked from outside the page, so the refusal is not counted as one of the page's own errors.
    seen.edit = (await context.request.post(new URL('api/edit', url).href, { data: {}, failOnStatusCode: false })).status();
    check(seen.edit === 404 || seen.edit === 403 || seen.edit === 405, 'no edit path');
    // The Calderbank demo is named for what it is: a fictional example.
    const demo = session.sources.find(s => s.name === 'calderbank') || {};
    seen.demo = { title: demo.title, description: demo.description, kind: demo.kind };
    check(/fictional/i.test(`${demo.title} ${demo.description}`), 'the Calderbank demo is labelled as a fictional example');
    // A way back to the site that hosts the viewer.
    seen.home = await page.$eval('.home', a => (a.hidden ? null : { href: a.getAttribute('href'), text: a.textContent })).catch(() => null);
    check(!!seen.home && !!seen.home.href, 'a link back to the site');
    await page.selectOption('#source', 'calderbank');
    await page.waitForFunction(() => /calderbank/i.test(document.querySelector('#source')?.value || ''));
    await page.waitForFunction(() => document.querySelector('.banner h1, .banner h2')?.textContent);
    await settled();
    seen.banner = await page.textContent('.banner h1, .banner h2');
    // The site's look (change 023): its white workspace, ProntoView's plum masthead (change 025) and its own typefaces, shipped with the viewer and served by the site.
    seen.look = await page.evaluate(async () => {
      const faces = [...document.fonts];
      await Promise.allSettled(faces.map(f => f.load()));
      return { background: getComputedStyle(document.body).backgroundColor, band: getComputedStyle(document.querySelector('.site-header')).backgroundColor, faces: faces.length,
               loaded: [...new Set(faces.filter(f => f.status === 'loaded').map(f => f.family.replace(/"/g, '')))].sort() };
    });
    seen.frame = await page.evaluate(() => ({ brand: document.querySelector('.site-header .brand-word')?.textContent,
      nav: [...document.querySelectorAll('.menu-panel a, .site-nav a')].map(a => a.textContent),
      current: document.querySelector('.sub-panel a[aria-current="page"], .menu-panel a[aria-current="page"], .site-nav a[aria-current="page"]')?.textContent || null,
      band: !!document.querySelector('.section-nav') }));
    // No link on the page runs script, whatever the host passes.
    seen.links = await page.evaluate(() => [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href')).filter(h => /^\s*javascript:/i.test(h)));
    check(seen.links.length === 0, 'no link runs script');
    check(seen.frame.brand === 'ProntoView' && seen.frame.nav.join('|') === 'Dromopronto|Skill-O|dromologue.ai',
      'ProntoView\'s own menu: Dromopronto, Skill-O and dromologue.ai, and no host menu (change 028)');
    check(!seen.frame.band, 'no band of the site\'s pages');
    check(seen.look.background === 'rgb(255, 255, 255)' && seen.look.band === 'rgb(74, 38, 96)', 'the white workspace and ProntoView\'s plum masthead (change 025)');
    check(seen.look.faces > 0 && seen.look.loaded.length === 3, 'the site typefaces load');
    await page.waitForTimeout(500);
    seen.startOverlaps = await overlaps(page);
    check(seen.startOverlaps.length === 0, 'no two labels overlap on the starting view');
    // Dragging a term moves it and leaves no overlap.
    await settled();
    const moved = page.locator(drawing.other).first();
    if (await moved.count()) {
      await moved.waitFor({ state: 'visible', timeout: 30000 });
      await moved.scrollIntoViewIfNeeded();
      const box = await moved.boundingBox(), area = await page.$eval(drawing.area, n => { const r = n.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; });
      await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2); await page.mouse.down();
      for (let i = 1; i <= 8; i++) await page.mouse.move(box.x + (area[0] + area[2] * 0.2 - box.x) * i / 8, box.y + (area[1] + area[3] * 0.85 - box.y) * i / 8);
      await page.mouse.up();
      seen.dragOverlaps = await overlaps(page);
      check(seen.dragOverlaps.length === 0, 'a dragged term leaves no overlap');
      await press('view', 'text=Reset layout');
    }
    await settled();
    await page.focus('#search');
    await page.keyboard.type('practice');
    await page.waitForSelector('#results li', { timeout: 30000 });
    // Step down the results to the first that is not already the focus, so the search must move the picture.
    const before = (await page.textContent('.detail h2')).trim();
    let chosen = '';
    for (let step = 0; step < 5 && (!chosen || chosen === before); step++) {
      await page.keyboard.press('ArrowDown');
      chosen = (await page.textContent('#results [aria-selected="true"] .result-label') || '').trim();
    }
    seen.chosen = chosen;
    check(chosen && chosen !== before, 'search offers a term other than the starting focus');
    await page.keyboard.press('Enter');
    await page.waitForFunction(c => document.querySelector('.detail h2')?.textContent.trim() === c, chosen, { timeout: 30000 });
    await settled();
    seen.focus = await page.textContent('.detail h2');
    seen.overlaps = await overlaps(page);
    check(seen.overlaps.length === 0, 'no two labels in the picture overlap');
    seen.picture = await page.$$eval(drawing.all, nodes => nodes.map(n => n.dataset.key || n.dataset.id || n.dataset.edge).sort());
    seen.twin = await page.$$eval(drawing.twin, nodes => nodes.map(n => n.dataset.key || n.dataset.id || n.dataset.edge).sort());
    check(seen.picture.length > 1 && JSON.stringify(seen.picture) === JSON.stringify(seen.twin), 'the picture and its text twin agree');
    // A visitor's own colour, tags and note (change 053) are kept in their browser and change nothing on the host.
    seen.forms = await page.$$eval('form:not(.personal-form)', forms => forms.map(f => f.getAttribute('aria-label')));
    check(seen.forms.length === 0, 'no edit form is offered');
    seen.injected = await page.evaluate(() => document.querySelectorAll('#app script, #app img, #app iframe').length);
    check(seen.injected === 0, 'source text is never markup');
    // The demo's rules, its SHACL shapes, are listed and said in words.
    // From v0.24.0 the rules are a perspective, and their list is its outline (change 060).
    if (perspectives) { await press('view', '[data-perspective="rules"]'); await press('view', '[data-view="outline"]'); }
    else await page.click('[data-view="rules"]');
    await page.waitForSelector('.rules-pane .note[role="status"]');
    const entry = await page.$('.shape-entry > summary');
    if (entry) { await entry.click(); await page.waitForSelector('.shape-entry .shape li', { timeout: 30000 }).catch(() => null); }
    seen.rules = { shapes: await page.$$eval('.shape-entry', e => e.length),
                   first: await page.$$eval('.shape-entry .shape li', items => items.slice(0, 3).map(i => i.textContent)) };
    check(seen.rules.shapes > 0 && seen.rules.first.length > 0, 'the demo\'s rules are shown in words');
    if (perspectives) await press('view', '[data-perspective="hierarchy"]');
    await press('view', '[data-view="picture"]');
    // The ontology and its data apart: the demo's starting term is part of its ontology, and the demo's own records
    // are offered as data mapped onto it, counted by class and checked against its rules.
    seen.startLayer = await page.$eval('.detail .layer-line', n => n.dataset.layer).catch(() => null);
    const mapped = session.sources.find(s => s.kind === 'data' && s.ontology === 'calderbank');
    check(!!mapped, 'the demo\'s records are offered as data mapped onto its ontology');
    if (mapped) {
      await page.selectOption('#source', mapped.name);
      await settled();
      await page.waitForSelector('.layer[data-layer="data"][aria-pressed="true"]', { state: 'attached', timeout: 30000 });
      await page.waitForSelector('.data-panel:not([hidden]) .class-counts li', { state: 'attached', timeout: 30000 });
      seen.data = { name: mapped.name, title: mapped.title, layers: await page.$$eval('.layers .layer', b => b.map(x => x.textContent)),
                    classes: await page.$$eval('.class-counts li', l => l.slice(0, 5).map(x => x.textContent)),
                    focusLayer: await page.waitForSelector('.detail .layer-line[data-layer="data"]', { state: 'attached', timeout: 30000 })
                      .then(n => n.getAttribute('data-layer')).catch(() => null) };
      await press('about', '.data-panel button:text("Check the data against the rules")');
      await page.waitForFunction(() => /meet every rule/.test(document.querySelector('.check-result')?.textContent || ''), null, { timeout: 60000 });
      seen.data.check = await page.textContent('.check-result > p');
      check(seen.data.classes.length > 0 && seen.data.focusLayer === 'data', 'the data is shown by class, each item marked as data');
      check(/^[\d,]+ of [\d,]+ items? checked meet every rule/.test(seen.data.check), 'the data is checked against the rules');
      await page.selectOption('#source', 'calderbank');
      await page.waitForFunction(() => document.querySelector('#source')?.value === 'calderbank');
      await settled();
    }
    check(seen.startLayer === 'ontology', 'the demo opens on its ontology');
    // A vocabulary opens as a table of terms with their definitions.
    seen.vocabularies = {};
    for (const source of session.sources.filter(s => s.kind === 'vocabulary')) {
      await page.selectOption('#source', source.name);
      await settled();
      await page.waitForFunction(() => document.querySelectorAll('.terms tbody tr').length > 0, null, { timeout: 30000 });
      const shown = { view: await page.getAttribute('.view[aria-pressed="true"]', 'data-view'), rows: await page.locator('.terms tbody tr').count(),
                      defined: await page.$$eval('.terms tbody td:nth-child(2)', cells => cells.filter(c => c.textContent.trim()).length) };
      seen.vocabularies[source.name] = shown;
      check(shown.view === 'table' && shown.rows > 0 && shown.defined > 0, `the ${source.name} vocabulary is a table of terms and definitions`);
    }
    // From 0.24.0 (change 059): the page offers Build your own, in its menu from v0.41.0, with the skills of the release the site
    // serves, each one there to download.
    if (since('v0.24.0')) {
      await settled();
      await press('actions', '.title-row .build-own');
      await page.waitForSelector('.detail h2:text("Build your own")', { timeout: 30000 });
      seen.skills = await page.$$eval('.detail [data-skill]', a => a.map(x => x.getAttribute('href')));
      const asset = /^https:\/\/github\.com\/dromologue-ai\/prontoview\/releases\/download\/(v[\d.]+)\/[\w-]+\.zip$/;
      check(seen.skills.length >= (since('v0.31.0') ? 1 : 2) && seen.skills.every(h => asset.test(h) && (served === 'HEAD' || h.match(asset)[1] === served)),
            'Build your own offers the skills of the release the site serves');
      // From 0.31.0 (change 078): the page offers ProntoView's own skill alone, and links to the ontology site for the
      // ontology skills, which it no longer offers a second copy of.
      if (since('v0.31.0')) {
        seen.skillsSite = await page.getAttribute('.detail [data-skills-site]', 'href');
        check(seen.skills.every(h => /\/prontoview-ontology-wizard\.zip$/.test(h)), 'Build your own offers only ProntoView\'s own skill');
        check(seen.skillsSite === 'https://ontology.dromologue.ai/downloads/', 'Build your own links to the ontology site for the ontology skills');
      }
      if (served !== 'HEAD') for (const h of seen.skills) {
        const answer = await fetch(h, { method: 'HEAD', redirect: 'follow', signal: AbortSignal.timeout(20000) }).catch(e => ({ status: String(e) }));
        check(answer.status === 200, `the skill ${h} can be downloaded`);
      }
    }
    // A visitor creates a vocabulary of their own in the page; it stays in their browser and the site receives no write.
    const writes = [];
    page.on('request', r => { if (r.method() !== 'GET') writes.push(r.method()); });
    await settled();
    await page.evaluate(() => window.scrollTo(0, 0));
    // From 0.21.0 the actions sit in a menu (change 053); a host still serving an earlier release shows them at once.
    if (await page.$('.actions-toggle')) await page.click('.actions-toggle');
    await page.click('.title-row .action');
    await page.click('.card[data-kind="vocabulary"]');
    await page.fill('form[aria-label="Create"] input[name="title"]', 'Site check terms');
    await page.click('form[aria-label="Create"] button[type="submit"]');
    await page.waitForFunction(() => document.querySelector('.banner h1')?.textContent === 'Site check terms', null, { timeout: 30000 });
    if (barred) await bar.details(page);
    const add = page.locator('.detail form[aria-label="Add a term to the vocabulary"]');
    await add.locator('input[name="label"]').fill('Retention');
    await add.locator('textarea[name="definition"]').fill('How long records are kept.');
    await add.locator('button[type="submit"]').click();
    await page.waitForFunction(() => document.querySelectorAll('.terms tbody tr').length === 1, null, { timeout: 30000 });
    seen.draft = { row: await page.$$eval('.terms tbody tr > *', cells => cells.slice(0, 2).map(c => c.textContent)), writes };
    check(seen.draft.row[0] === 'Retention' && seen.draft.row[1] === 'How long records are kept.', 'a visitor can create a vocabulary and add a term');
    check(writes.length === 0, 'creating sends nothing to the site');
    if (shot) await page.screenshot({ path: shot });
  } catch (error) {
    // Where it stopped, so a failure names its step.
    failures.push(`${String(error).split('\n')[0]} (site.cjs line ${((error.stack || '').match(/site\.cjs:(\d+)/) || [])[1] || '?'})`);
  }
  seen.errors = errors;
  check(errors.length === 0, 'no console errors');
  seen.failures = failures;
  console.log(JSON.stringify(seen));
  await browser.close();
  process.exit(failures.length ? 1 : 0);
})();
