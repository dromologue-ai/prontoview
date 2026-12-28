// The readings a source declares, in a real browser (changes 038 to 044): addresses that open a view and survive going
// back; questions drawn as a heat map and a diagram, each with its table; facets and start points; a picture and a
// document beside the source and a link to the web; a crowded relation grouped by class; two data sources compared,
// one with its note; and a reference field that also allows "unknown". Then the same questions and picture on a
// published site. Prints one JSON line; the Python test judges it.
const { opened, details } = require('./bar.cjs');
const { chromium } = require('playwright');
(async () => {
  const [base, token, site, O, D] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text() + ' ' + (m.location().url || '')); });
  const seen = {};
  const hash = params => '#' + new URLSearchParams(params).toString();
  const ready = () => page.waitForFunction(() => document.querySelector('.detail h2') || document.querySelector('.answer') || document.querySelector('.comparison'));

  // An address opens the questions view at one question: the heat map, with its numbers as text and its table.
  await page.goto(`${base}/?token=${token}`);
  await page.waitForFunction(() => document.querySelector('.detail h2') && location.hash.includes('source='));
  seen.first = await page.evaluate(() => ({ search: location.search, hash: decodeURIComponent(location.hash) }));
  await page.goto(`${base}/${hash({ source: 'records', view: 'questions', question: O + 'Q-heat' })}`);
  await page.waitForFunction(() => document.querySelector('.heat-map'));
  seen.heat = await page.evaluate(() => ({
    cells: document.querySelectorAll('.heat-map rect').length,
    values: [...document.querySelectorAll('.heat-map .heat-value')].map(t => t.textContent).filter(Boolean),
    label: document.querySelector('.heat-map').getAttribute('aria-label'),
    table: [...document.querySelectorAll('.answer-table tbody tr')].map(r => r.innerText.replace(/\s+/g, ' ').trim()),
    pressed: document.querySelector('.views button[aria-pressed="true"]').textContent }));
  // Choosing another question writes it into the address; the diagram lists its arrows as text.
  await page.click('.answer-back');
  await page.getByRole('button', { name: 'How does a request flow?' }).click();
  await page.waitForFunction(() => document.querySelector('.diagram'));
  seen.diagram = await page.evaluate(() => ({ nodes: [...document.querySelectorAll('.diagram-node')].map(n => n.getAttribute('aria-label')),
    arrows: [...document.querySelectorAll('.arrows li')].map(l => l.textContent), address: decodeURIComponent(location.hash) }));
  // Going back returns to the list, and then to the heat map.
  await page.goBack();
  await page.waitForFunction(() => document.querySelector('.question-list') && !document.querySelector('.answer'));
  await page.goBack();
  await page.waitForFunction(() => document.querySelector('.heat-map'));
  seen.back = decodeURIComponent(await page.evaluate(() => location.hash));
  // A refused question says why and draws nothing.
  await page.click('.answer-back');
  await page.getByRole('button', { name: 'A question that reaches out' }).click();
  await page.waitForFunction(() => document.querySelector('.answer .warning'));
  seen.refused = await page.textContent('.answer .warning');

  // Facets and start points; a class under a facet opens the table of its items, and the address says so.
  await opened(page, 'view');
  await page.getByRole('button', { name: 'Picture', exact: true }).click();
  await page.waitForFunction(() => document.querySelector('.facets-pane h2'));
  // Start points and facets are folded away in the View menu (changes 060 and 093) until opened.
  if (!(await page.$('.side-extras[open]'))) await page.click('.side-extras > summary');
  seen.start = await page.$$eval('.start-points button', b => b.map(x => x.textContent));
  seen.facets = await page.$$eval('.facet summary', s => s.map(x => x.textContent));
  await page.click('.facet button:text("Person")');
  await page.waitForFunction(() => document.body.classList.contains('table-view') && document.querySelectorAll('#table tbody tr').length === 2);
  seen.classTable = { rows: await page.$$eval('#table tbody th', t => t.map(x => x.textContent)), address: decodeURIComponent(await page.evaluate(() => location.hash)) };

  // A term's picture is shown from beside the source, its document is offered, and the web address is only a link.
  await page.goto(`${base}/${hash({ source: 'records', focus: D + 'platform' })}`);
  await page.waitForFunction(() => document.querySelector('.linked img'));
  seen.linked = await page.evaluate(() => ({
    img: document.querySelector('.linked img').getAttribute('src').slice(0, 22), alt: document.querySelector('.linked img').getAttribute('alt'),
    open: [...document.querySelectorAll('.linked button')].map(b => b.textContent),
    web: [...document.querySelectorAll('.linked a')].map(a => [a.getAttribute('href'), a.getAttribute('rel')]),
    unavailable: [...document.querySelectorAll('.linked .note')].map(n => n.textContent),
    questions: [...document.querySelectorAll('.detail h3 + ul button')].map(b => b.textContent) }));
  await details(page);
  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Open charter.pdf' }).click();
  seen.download = (await download).suggestedFilename();

  // A crowded relation of several classes opens by class first.
  await page.goto(`${base}/${hash({ source: 'crowd', focus: D + 'hub', view: 'text' })}`);
  await page.waitForFunction(() => document.querySelector('.twin-group'));
  await page.click('.twin-group:text("near")');
  await page.waitForFunction(() => document.querySelector('.twin-group') && /Person \(14\)/.test(document.querySelector('.twin').innerText));
  seen.classes = await page.$$eval('.twin .twin-group', b => b.map(x => x.textContent));
  await page.click('.twin-group:text("Service (4)")');
  await page.waitForFunction(() => /Service 3/.test(document.querySelector('.twin').innerText));
  seen.services = await page.$$eval('.twin .twin-term', b => b.map(x => x.textContent));

  // Two data sources compared, the run's note on the comparison and on each of its items.
  await page.goto(`${base}/${hash({ source: 'records', view: 'compare' })}`);
  await page.waitForFunction(() => document.querySelector('.comparison'));
  seen.compare = await page.evaluate(() => ({ status: document.querySelector('.comparison [role="status"]').textContent,
    headings: [...document.querySelectorAll('.comparison h3')].map(h => h.textContent),
    changed: [...document.querySelectorAll('.compare-table tbody tr')].map(r => r.innerText.replace(/\s+/g, ' ').trim()) }));
  await page.goto(`${base}/${hash({ source: 'run', focus: D + 'ada' })}`);
  await page.waitForFunction(() => document.querySelector('.source-note'));
  seen.note = await page.textContent('.source-note');

  // A reference that allows "unknown": both classes are searched, and the word is one more choice.
  // The answers are slow here, as on a loaded machine. Changing the address only (no reload) leaves the last source's
  // term in the detail panel while the new source opens, so the panel must say it is busy until the term asked is shown,
  // and the test waits for that rather than for the first edit form it finds (change 061).
  let slow = true;
  await page.route(/\/api\//, async route => { if (slow) await new Promise(r => setTimeout(r, 300)); await route.fallback(); });
  await page.goto(`${base}/${hash({ source: 'costs', focus: D + 'change-portfolio' })}`);
  seen.busyWhileOpening = await page.$eval('.detail', d => d.getAttribute('aria-busy'));
  await page.waitForFunction(i => !document.querySelector('.detail[aria-busy]') && document.querySelector('.detail .iri')?.textContent === i, D + 'change-portfolio');
  slow = false;
  await page.waitForFunction(() => document.querySelector('.item-edit summary'));
  await details(page);
  await page.click('.item-edit summary');
  await page.waitForFunction(() => document.querySelector('.field[data-path$="owner"] datalist option'));
  seen.reference = await page.evaluate(() => {
    const field = document.querySelector('.field[data-path$="owner"]');
    return { hint: field.querySelector('.hint[id$="-hint"]').textContent, options: [...field.querySelectorAll('datalist option')].map(o => o.value) };
  });
  await page.fill('.field[data-path$="owner"] input', 'Pla');
  await page.waitForFunction(() => [...document.querySelectorAll('.field[data-path$="owner"] datalist option')].some(o => o.textContent === 'Platform'));
  seen.found = await page.$$eval('.field[data-path$="owner"] datalist option', o => o.map(x => x.textContent));

  // The same questions and picture on a published site, read from what publish worked out.
  const published = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  published.on('pageerror', e => errors.push(String(e)));
  await published.goto(`${site}${hash({ source: 'records', view: 'questions', question: O + 'Q-members' })}`);
  await published.waitForFunction(() => document.querySelectorAll('.answer-table tbody tr').length === 2);
  seen.publishedAnswer = await published.$$eval('.answer-table tbody tr', r => r.map(x => x.innerText.replace(/\s+/g, ' ').trim()));
  await published.goto(`${site}${hash({ source: 'records', focus: D + 'platform' })}`);
  await published.reload();
  await published.waitForFunction(() => document.querySelector('.linked img'));
  seen.publishedPicture = await published.$eval('.linked img', i => i.getAttribute('src'));
  seen.publishedFacets = await published.$$eval('.facet summary', s => s.map(x => x.textContent));

  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
