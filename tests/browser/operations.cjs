// Works an implementer's operations with no record chosen, by the page alone (change 097): adds a section and a book in it,
// changes the library's name and version, loads a pack, and adds and changes a class and a subject, with a refusal of each
// kind. Prints one JSON line; the Python test judges it against what the service then holds.
const { chromium } = require('playwright');
(async () => {
  const [url, bare, shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 }, deviceScaleFactor: 2 });
  const errors = [], seen = { said: {} };
  page.on('pageerror', e => errors.push(String(e)));
  // The browser itself logs each refusal's 4xx answer, which is what a refusal is.
  page.on('console', m => { if (m.type() === 'error' && !/status of 40[09]/.test(m.text())) errors.push(m.text()); });
  await page.goto(url);
  await page.waitForSelector('.detail h2', { state: 'attached' });
  const area = '.source-edits ';
  // By keyboard: the menu, then Change this source, which leaves the focus on the first form's name.
  async function change() {
    if (await page.isVisible('.source-edits')) return;
    await page.focus('.actions-toggle');
    await page.keyboard.press('Enter');
    await page.focus('[data-action="change-source"]');
    await page.keyboard.press('Enter');
    await page.waitForSelector('.source-edits', { state: 'visible' });
  }
  async function open(name) {
    await change();
    const box = area + `[data-start="${name}"]`;
    await page.focus(box + ' summary');
    if (!await page.$eval(box, d => d.open)) await page.keyboard.press('Enter');
    await page.waitForSelector(box + ' form');
    return box + ' form ';
  }
  const fill = async (form, values) => { for (const [name, value] of Object.entries(values)) {
    const at = `${form}[name="${name}"]`;
    if (await page.$eval(at, i => i.tagName === 'SELECT')) await page.selectOption(at, value); else await page.fill(at, value);
  } };
  async function refused(form, called) {
    await page.focus(form + 'button[type="submit"]');
    await page.keyboard.press('Enter');
    await page.waitForFunction(at => /^(Refused|Accepted)/.test(document.querySelector(at)?.textContent || ''), form + '.message');
    seen.said[called] = await page.textContent(form + '.message');
  }
  // Each acceptance names its own revision, so a notice other than the last one is this one's.
  async function accepted(form, called) {
    const before = await page.$$eval('.notice', all => all[0]?.textContent || '');
    await page.focus(form + 'button[type="submit"]');
    await page.keyboard.press('Enter');
    await page.waitForFunction(was => { const now = document.querySelector('.notice')?.textContent || ''; return /^Accepted/.test(now) && now !== was; }, before);
    seen.said[called] = await page.textContent('.notice');
    seen.said[called + ' shows'] = await page.textContent('.detail h2');
  }
  await change();
  seen.focus = await page.evaluate(() => document.activeElement?.closest('.source-edits') !== null);
  seen.offered = await page.$$eval('.source-edits h4, .source-edits summary', all => all.map(n => n.textContent));

  let form = await open('save-section');
  await fill(form, { id: 'Not An Id', label: 'Poetry' });
  await refused(form, 'bad section');
  seen.kept = await page.inputValue(form + '[name="label"]');
  await fill(form, { id: 'poetry' });
  await accepted(form, 'section');

  form = await open('save-book');
  if (!bare) {
    seen.sections = await page.$$eval(form + '[name="section"] option', all => all.map(o => o.textContent));
    seen.legend = await page.textContent(form + 'legend');
  }
  await fill(form, { id: 'poetry-01', label: 'Harbour Lines', section: 'poetry' });
  await refused(form, 'book with no author');
  if (shot) await page.screenshot({ path: shot });
  if (bare) await page.fill(form + '[name="author"]', 'person-ada-moor\nperson-tom-hale');
  else { await page.check(form + '[value="person-ada-moor"]'); await page.check(form + '[value="person-tom-hale"]'); }
  await accepted(form, 'book');

  form = await open('save-library');
  seen.library = await page.$$eval(form + 'input', all => all.map(i => i.value));
  seen.unknown = await page.$$eval(area + '[data-start="save-library"] > .note', all => all.map(n => n.textContent));
  await fill(form, { name: 'Riverside and Quay', version: 'two' });
  await refused(form, 'bad version');
  await fill(form, { version: '1.1.0' });
  await accepted(form, 'library');

  form = await open('add-pack');
  await refused(form, 'no pack');
  await fill(form, { pack: 'seaside' });
  // Pressed again while the first press is on its way, it is sent once.
  let sent = 0;
  page.on('request', r => { if (r.method() === 'POST' && r.url().endsWith('/api/edit')) sent += 1; });
  await page.$eval(form.trim(), f => f.addEventListener('submit', () => setTimeout(() => f.dispatchEvent(new Event('submit', { cancelable: true }))), { once: true }));
  await accepted(form, 'pack');
  seen.sent = sent;

  form = await open('save-class');
  await fill(form, { id: 'Book', label: 'Book' });
  await refused(form, 'class there');
  await fill(form, { id: 'Atlas', label: 'Atlas', parent: 'Book', synonym: 'Book of maps\nMap book' });
  await accepted(form, 'class');
  // The class it made is in view: the same operation now changes it, filled with what it holds.
  const there = '.detail form[data-operation="save-class"] ';
  await page.waitForSelector(there);
  seen.heading = await page.$$eval('.detail h3', all => all.map(n => n.textContent).filter(t => t.startsWith('Change this')));
  seen.synonyms = await page.inputValue(there + '[name="synonym"]');
  await page.fill(there + '[name="synonym"]', 'Book of maps\nMap book\nChart book');
  await accepted(there, 'class again');

  form = await open('save-subject');
  await fill(form, { id: 'coast', label: 'Coast', broader: 'nature', synonym: 'Seaside' });
  await accepted(form, 'subject');

  // Beside the class an operation edits, a new record of it is offered.
  await page.focus('#search');
  await page.keyboard.type('Section');
  await page.waitForSelector('#results li');
  const at = await page.$$eval('#results li', all => all.findIndex(li => /^Section/.test(li.textContent)));
  for (let i = 0; i <= at; i++) await page.keyboard.press('ArrowDown');
  await page.keyboard.press('Enter');
  await page.waitForSelector('.detail [data-start="save-section"]');
  seen.beside = await page.$$eval('.detail [data-start] summary', all => all.map(n => n.textContent));
  await page.click('.view-toggle');
  await page.click('.view[data-view="table"]');
  await page.waitForSelector('.table-add [data-start]', { state: 'attached' });
  seen.table = await page.$$eval('.table-add [data-start] summary', all => all.map(n => n.textContent));
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})();
