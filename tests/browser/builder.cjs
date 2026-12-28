// The ontology builder in the page, on a draft file of the person's own that holds two proposals: the review panel lists
// them with their evidence; one is accepted and one rejected; then a thing is added by its archetype with an open term,
// and its archetype is said in words. Prints one JSON line of what it saw; the Python test reads the file and judges.
const { press } = require('./bar.cjs');
const { chromium } = require('playwright');
(async () => {
  const [url, shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  const errors = [], seen = {};
  page.on('pageerror', e => errors.push(String(e)));
  // A failed request is judged by its address: after a rejection the page asks once whether the term it showed is gone,
  // and that one answer is a 404 by design. Every other failure counts.
  page.on('console', m => { if (m.type() === 'error' && !m.text().startsWith('Failed to load resource')) errors.push(m.text()); });
  page.on('response', r => { if (r.status() >= 400 && !(r.status() === 404 && r.url().endsWith('%23KeyHolder'))) errors.push(`${r.status()} ${r.url()}`); });
  const notice = async words => {
    await page.waitForFunction(w => [...document.querySelectorAll('.notice, .warning[role="alert"]')].some(n => n.textContent.includes(w)), words);
    return page.$$eval('.notice, .warning[role="alert"]', (nodes, w) => nodes.map(n => n.textContent).find(t => t.includes(w)), words);
  };
  await page.goto(url);
  await page.waitForSelector('.review-panel:not([hidden]) .proposals li', { state: 'attached' });
  seen.waiting = await page.textContent('.about-toggle');
  seen.heading = await page.textContent('.review-panel h2');
  seen.proposals = await page.$$eval('.proposals li', items => items.map(li => ({ text: li.textContent, colour: li.dataset.colour })));
  await press(page, 'about', 'button:text("Accept Shift")');
  seen.accepted = await notice('Accept Shift');
  await page.waitForSelector('button:text("Reject Key holder")', { state: 'attached' });
  await press(page, 'about', 'button:text("Reject Key holder")');
  seen.rejected = await notice('Reject Key holder');
  await page.waitForFunction(() => document.querySelector('.review-panel').hidden);
  await page.focus('#search'); await page.keyboard.type('Shift');
  await page.waitForSelector('#results li'); await page.keyboard.press('ArrowDown'); await page.keyboard.press('Enter');
  await page.waitForSelector('.detail .archetype');
  seen.shiftArchetype = await page.textContent('.detail .archetype');
  await page.click('summary:text("Add a thing by its archetype")');
  const form = 'form[aria-label="Add a thing by its archetype"]';
  await page.selectOption(`${form} select[name="archetype"]`, 'https://dromologue.ai/ns/archetypes#Role');
  seen.offered = await page.$$eval(`${form} select[name="reuse"] option`, o => o.map(x => x.textContent));
  await page.fill(`${form} input[name="name"]`, 'Volunteer');
  await page.fill(`${form} input[name="label"]`, 'Volunteer');
  await page.fill(`${form} input[name="definition"]`, 'A person taking part as a volunteer.');
  await page.selectOption(`${form} select[name="reuse"]`, 'Align|http://www.w3.org/ns/org#Membership');
  seen.credit = await page.textContent(`${form} .credit`);
  await page.click(`${form} button[type="submit"]`);
  seen.added = await notice('Add Volunteer');
  await page.waitForFunction(() => document.querySelector('.detail .iri')?.textContent === 'https://example.org/pantry#Volunteer');
  seen.volunteerArchetype = await page.textContent('.detail .archetype');
  if (shot) await page.screenshot({ path: shot });
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})();
