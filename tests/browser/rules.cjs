// Reads a class's rules in words, lists the shapes in the Rules view, defines a rule on a class that has a shape and on
// one that has none, removes the first rule again, and looks for any rule form on a read-only source. Prints one JSON
// line of what it saw; the Python test reads the file and judges.
const { press } = require('./bar.cjs');
const { chromium } = require('playwright');
(async () => {
  const [url, shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  const errors = [], seen = {};
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  const notice = async words => {
    await page.waitForFunction(w => [...document.querySelectorAll('.notice, .warning[role="alert"]')].some(n => n.textContent.includes(w)), words);
    return page.$$eval('.notice, .warning[role="alert"]', (nodes, w) => nodes.map(n => n.textContent).find(t => t.includes(w)), words);
  };
  const open = async (word, iri) => {
    await page.focus('#search'); await page.fill('#search', ''); await page.keyboard.type(word);
    await page.waitForSelector('#results li'); await page.keyboard.press('ArrowDown'); await page.keyboard.press('Enter');
    await page.waitForFunction(i => !document.querySelector('.detail[aria-busy]') && document.querySelector('.detail .iri')?.textContent === i, iri);
  };
  // Each rule of the detail panel as one line, said as the page says it.
  const rules = () => page.$$eval('.detail .shape > ul.rules > li', items => items.map(li =>
    [...li.childNodes].filter(n => !(n.matches && n.matches('ul, .rule-message, button, details'))).map(n => n.textContent).join('').trim()));
  const listed = async () => {
    await press(page, 'view', '[data-perspective="rules"]'); await press(page, 'view', '[data-view="outline"]');
    await page.waitForSelector('.rules-pane .note[role="status"]');
    const names = await page.$$eval('.shape-entry > summary .rule-path', s => s.map(x => x.textContent));
    await press(page, 'view', '[data-perspective="hierarchy"]'); await press(page, 'view', '[data-view="picture"]');
    return names;
  };
  await page.goto(url);
  await page.waitForSelector('.detail h2', { state: 'attached' });
  await open('Vessel', 'https://example.org/fleet#Vessel');
  await page.waitForSelector('.detail .shape');
  seen.before = await rules();
  seen.listed = await listed();
  await page.click('.detail summary:text("Add a rule")');
  const form = 'form[aria-label="Add a rule to Vessel"]';
  await page.fill(`${form} input[name="path"]`, 'https://example.org/fleet#hull');
  await page.fill(`${form} input[name="name"]`, 'Hull number');
  await page.check(`${form} input[name="required"]`);
  await page.check(`${form} input[name="single"]`);
  await page.selectOption(`${form} select[name="kind"]`, 'text');
  await page.fill(`${form} input[name="message"]`, 'Every vessel has one hull number.');
  await page.click(`${form} button[type="submit"]`);
  seen.added = await notice('Add a rule');
  await page.waitForFunction(() => document.querySelector('.detail')?.textContent.includes('Hull number'));
  seen.after = await rules();
  if (shot) await page.screenshot({ path: shot });
  // A class with no shape yet: the page makes its shape and the rule's list of allowed values.
  await open('Person', 'https://example.org/fleet#Person');
  await page.click('.detail summary:text("Add a rule")');
  const second = 'form[aria-label="Add a rule to Person"]';
  await page.fill(`${second} input[name="path"]`, 'https://example.org/fleet#name');
  await page.selectOption(`${second} select[name="kind"]`, 'list');
  await page.fill(`${second} textarea[name="values"]`, 'Captain\nOwner');
  await page.click(`${second} button[type="submit"]`);
  seen.person_added = await notice('Add a rule to Person');
  seen.listed_after = await listed();
  await open('Vessel', 'https://example.org/fleet#Vessel');
  await page.click('button[aria-label="Remove the rule on Hull number"]');
  seen.removed = await notice('Remove a rule');
  seen.after_removal = await rules();
  // The same shapes in a source that cannot be edited: read, never defined.
  await page.selectOption('#source', 'published');
  await page.waitForFunction(() => document.querySelector('.banner h1')?.textContent === 'published');
  await open('Vessel', 'https://example.org/fleet#Vessel');
  await page.waitForSelector('.detail .shape');
  seen.read_only_forms = await page.$$eval('form[aria-label^="Add a rule"], .add-rule', f => f.length);
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})();
