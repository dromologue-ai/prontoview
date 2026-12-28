// Creating in the page on a read-only host, as a visitor to the hosted site would: a taxonomy and an ontology made from
// nothing, terms added, a rule defined, the ontology downloaded as Turtle, the drafts still there after a reload, a file
// opened from the computer, a change undone and a draft deleted. Every write stays in the browser: the host must see
// only GET requests. Prints one JSON line; the Python test judges it.
const fs = require('fs');
const { press } = require('./bar.cjs');
const { chromium } = require('playwright');
(async () => {
  const [url, password, upload, shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1400, height: 1000 }, acceptDownloads: true,
                                            extraHTTPHeaders: password ? { 'X-Pronto-Preview': password } : {} });
  const page = await context.newPage();
  const errors = [], writes = [], seen = {};
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('request', r => { if (r.method() !== 'GET') writes.push(`${r.method()} ${r.url()}`); });
  const notice = async words => {
    await page.waitForFunction(w => [...document.querySelectorAll('.notice, .warning[role="alert"]')].some(n => n.textContent.includes(w)), words);
    return page.$$eval('.notice, .warning[role="alert"]', (nodes, w) => nodes.map(n => n.textContent).find(t => t.includes(w)), words);
  };
  const title = () => page.textContent('.banner h1');
  const create = async (kind, name, namespace) => {
    await page.click('.actions-toggle'); await page.click('.title-row .action');
    await page.click(`.card[data-kind="${kind}"]`);
    await page.fill('form[aria-label="Create"] input[name="title"]', name);
    if (namespace) await page.fill('form[aria-label="Create"] input[name="namespace"]', namespace);
    await page.click('form[aria-label="Create"] button[type="submit"]');
    await page.waitForFunction(n => document.querySelector('.banner h1')?.textContent === n, name);
  };
  await page.goto(url);
  await page.waitForSelector('.detail h2', { state: 'attached' });
  seen.firstForms = await page.$$eval('form:not(.personal-form)', f => f.length);
  // A taxonomy: two terms, the second narrower than the first.
  await create('taxonomy', 'Fleet kinds', 'https://example.org/fleet-kinds#');
  seen.taxonomy = { eyebrow: await page.textContent('.banner .eyebrow'), view: await page.getAttribute('.view[aria-pressed="true"]', 'data-view'),
                    empty: await page.textContent('.detail h2') };
  const term = async (name, parent) => {
    const form = page.locator('.detail form[aria-label^="Add a term"]');
    if (!(await form.isVisible())) await page.click('.detail .add-term summary');
    await form.locator('input[name="label"]').fill(name);
    if (parent) await form.locator('input[name="parent"]').fill(parent);
    await form.locator('button[type="submit"]').click();
    await notice(`Add ${name}`);
  };
  await term('Vessel');
  await term('Tanker', 'https://example.org/fleet-kinds#vessel');
  // A taxonomy opens in the vocabulary perspective (change 060): its diagram draws the scheme, and Tanker under Vessel.
  const lines = async count => {
    await page.waitForFunction(n => new RegExp(`^Vocabulary in VOWL: ${n} terms?`).test(document.querySelector('.diagram-note')?.textContent || ''), count, { timeout: 5000 })
      .catch(async e => { console.error(await page.evaluate(() => [document.body.className, document.querySelector('.diagram-note')?.textContent, document.querySelector('#diagram-twin')?.textContent])); throw e; });
    return page.$$eval('#diagram-twin li[data-edge]', l => l.map(x => x.textContent));
  };
  seen.tree = await lines(3);
  seen.taxonomyFocus = await page.textContent('.detail h2');
  seen.parents = await page.$$eval('#diagram .dg-node:not(.dg-focus)', n => n.map(x => x.getAttribute('aria-label').split(',')[0]));
  // Undo the last change, then make it again.
  await page.click('button:text("Undo the last change")');
  seen.undone = await notice('Undo the last change');
  seen.afterUndo = await lines(2);
  // An ontology: a class with a rule.
  await create('ontology', 'Fleet', 'https://example.org/fleet#');
  const add = page.locator('.detail form[aria-label="Add a class to the ontology"]');
  await add.locator('input[name="label"]').fill('Ship');
  await add.locator('textarea[name="definition"]').fill('A vessel that goes to sea.');
  await add.locator('button[type="submit"]').click();
  await notice('Add Ship');
  await page.click('.detail summary:text("Add a rule")');
  const rule = 'form[aria-label="Add a rule to Ship"]';
  await page.fill(`${rule} input[name="path"]`, 'http://www.w3.org/2000/01/rdf-schema#label');
  await page.fill(`${rule} input[name="name"]`, 'Name');
  await page.check(`${rule} input[name="required"]`);
  await page.selectOption(`${rule} select[name="kind"]`, 'text');
  await page.click(`${rule} button[type="submit"]`);
  await notice('Add a rule to Ship');
  await page.waitForSelector('.detail .shape li');
  seen.rule = await page.$eval('.detail .shape li', li => [...li.childNodes].filter(n => !(n.matches && n.matches('button'))).map(n => n.textContent).join('').trim());
  await press(page, 'view', '[data-perspective="rules"]'); await press(page, 'view', '[data-view="outline"]');
  await page.waitForSelector('.shape-entry');
  seen.shapes = await page.$$eval('.shape-entry > summary .rule-path', s => s.map(x => x.textContent));
  await press(page, 'view', '[data-perspective="hierarchy"]'); await press(page, 'view', '[data-view="picture"]');
  if (shot) await page.screenshot({ path: shot });
  const [download] = await Promise.all([page.waitForEvent('download'), press(page, 'actions', 'text=Download as Turtle')]);
  seen.download = { name: download.suggestedFilename(), text: fs.readFileSync(await download.path(), 'utf8') };
  // The drafts outlive a reload.
  await page.reload();
  await page.waitForSelector('#source optgroup[label="Your drafts in this browser"]', { state: 'attached' });
  seen.kept = await page.$$eval('#source optgroup[label="Your drafts in this browser"] option', o => o.filter(x => !x.value.includes('\u001f')).map(x => x.textContent));
  // A file from the computer opens as a draft.
  await page.setInputFiles('.title-row input[type="file"]', upload);
  await page.waitForFunction(() => document.querySelector('.banner h1')?.textContent === 'Kit terms');
  await page.waitForFunction(() => document.querySelectorAll('.terms tbody tr').length > 0);
  seen.opened = { view: await page.getAttribute('.view[aria-pressed="true"]', 'data-view'), eyebrow: await page.textContent('.banner .eyebrow'),
                  rows: await page.$$eval('.terms tbody th', r => r.map(x => x.textContent)) };
  // Deleting asks twice.
  await page.click('.actions-toggle');
  await page.click('text=Delete this draft');
  seen.armed = await page.textContent('.title-row [data-action="delete"]');
  await page.click('text=Delete it: press again');
  await page.waitForFunction(() => ![...document.querySelectorAll('#source option')].some(o => o.textContent.startsWith('Kit terms')));
  seen.left = await page.$$eval('#source optgroup[label="Your drafts in this browser"] option', o => o.filter(x => !x.value.includes('\u001f')).map(x => x.textContent));
  seen.title = await title();
  seen.writes = writes;
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})();
