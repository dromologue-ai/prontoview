// Edits an item of mapped data through its owner, by keyboard: the form the rules make, a planted bad value blocked
// beside its field, then the stand-in service in propose, refuse and apply modes; then Add an item; then a hosted build
// and a published view, which must offer no edit. Prints one JSON line of what it saw; the Python test judges.
const { chromium } = require('playwright');
(async () => {
  const [url, serviceUrl, hostedUrl, publishedUrl, shot] = process.argv.slice(2);
  const control = serviceUrl.replace(/\/changes$/, '/mode?set=');
  const mode = async m => (await fetch(control + m)).json();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  // Each step reindexes or reopens a source; under the full suite's load the default 30 seconds was once too short.
  page.setDefaultTimeout(90000);
  const errors = [], seen = {};
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error' && !/status of (409|422)/.test(m.text())) errors.push(m.text()); });
  const open = async (p, words, iri) => {
    await p.focus('#search'); await p.fill('#search', ''); await p.keyboard.type(words);
    await p.waitForSelector('#results li'); await p.keyboard.press('ArrowDown'); await p.keyboard.press('Enter');
    // The panel is busy until the last focus asked for is drawn, so a start point already showing this term does not
    // pass for the person's own opening of it, which would redraw the panel under the next step (change 048).
    await p.waitForFunction(i => !document.querySelector('.detail[aria-busy]') && document.querySelector('.detail .iri')?.textContent === i, iri);
  };
  const statement = p => page.$$eval('.detail table tbody tr', (rows, name) =>
    rows.map(r => [r.querySelector('th')?.textContent, r.querySelector('td')?.textContent]).find(([k]) => k === name)?.[1], p);
  const edit = 'form[aria-label="Edit this item"]';
  const openEdit = async () => {
    await page.waitForSelector('summary:text("Edit this item")');
    await page.focus('summary:text("Edit this item")'); await page.keyboard.press('Enter');
    await page.waitForSelector(`${edit} .field`);
  };
  const roleTo = async target => {  // by keyboard: the select's arrows, as a person would
    const select = `${edit} select[name="https://example.org/team#role"]`;
    await page.focus(select);
    for (let i = 0; i < 3 && await page.$eval(select, s => s.value) !== target; i++) await page.keyboard.press('ArrowDown');
  };
  const send = async () => { await page.focus(`${edit} button[type="submit"]`); await page.keyboard.press('Enter'); };
  // Waits for the words in the form's own message, or (where) in the notice the panel shows once it is drawn again.
  const said = async (words, where = '.notice') => {
    await page.waitForFunction(([w, s]) => [...document.querySelectorAll(s)].some(n => n.textContent.includes(w)), [words, where]);
    return page.$$eval(where, (nodes, w) => nodes.map(n => n.textContent).find(t => t.includes(w)), words);
  };

  await page.goto(url);
  await page.waitForSelector('#source option[value="people"]', { state: 'attached' });
  await page.selectOption('#source', 'people');
  await page.waitForSelector('.layer-line', { state: 'attached' });
  await open(page, 'Ada', 'https://example.org/data/ada');
  await openEdit();
  seen.fields = await page.$$eval(`${edit} .field`, fs => fs.map(f => (f.querySelector(':scope > label, fieldset > legend')?.textContent || '').trim()));

  // A planted change that removes a required value: blocked beside the field, announced, focus on the alert.
  const name = `${edit} input[name="https://example.org/team#name"]`;
  await page.focus(name); await page.keyboard.press('Control+A'); await page.keyboard.press('Delete');
  await page.keyboard.press('Enter');
  await page.waitForSelector(`${edit} .problems:not([hidden])`);
  seen.blocked = await page.evaluate(([form, input]) => ({
    alert: document.querySelector(`${form} .problems`).textContent,
    beside: document.getElementById(document.querySelector(input).getAttribute('aria-describedby').split(' ')[1]).textContent,
    invalid: document.querySelector(input).getAttribute('aria-invalid') === 'true',
    focused: document.activeElement.getAttribute('role') }), [edit, name]);
  await page.focus(name); await page.keyboard.type('Ada');
  // A planted value outside the list, put into a tampered page: the server's check still blocks it.
  await page.$eval(`${edit} select[name="https://example.org/team#role"]`, s => { const o = document.createElement('option'); o.value = o.textContent = 'boss'; s.append(o); s.value = 'boss'; });
  await send();
  await page.waitForFunction(f => document.querySelector(`${f} .problems:not([hidden])`)?.textContent.includes('boss'), edit);
  seen.outside = await page.textContent(`${edit} .problems`);
  seen.receivedAfterBlocked = (await mode('propose')).received;

  // Propose: pending, with its approver; nothing shown changes.
  await page.$eval(`${edit} select[name="https://example.org/team#role"]`, s => { s.querySelector('option[value="boss"]').remove(); s.value = 'lead'; });
  await roleTo('member');
  await page.focus(`${edit} textarea`); await page.keyboard.type('Ada hands the lead to Bea');
  await send();
  seen.proposed = await said('must approve it');
  await page.waitForSelector('.pending');
  seen.pending = await page.textContent('.pending');
  seen.roleAfterPropose = await statement('role');
  if (shot) await page.screenshot({ path: shot.replace(/\.png$/, '-pending.png') });

  // Refuse: the reason in the service's words, as text.
  await mode('markup');
  await openEdit(); await roleTo('member'); await send();
  seen.refused = await said('Refused by', '.message');
  seen.images = await page.$$eval('.detail img', i => i.length);

  // Apply: the source reopens at the new revision.
  await mode('apply');
  await send();
  seen.applied = await said('Applied by');
  seen.roleAfterApply = await statement('role');

  // Add an item of a class: the class's fields, empty, and an address.
  await open(page, 'Project', 'https://example.org/team#Project');
  await page.focus('summary:text("Add an item of Project")'); await page.keyboard.press('Enter');
  const add = 'form[aria-label="Add an item of Project"]';
  await page.waitForSelector(`${add} .field`);
  seen.addFields = await page.$$eval(`${add} .field`, fs => fs.map(f => (f.querySelector(':scope > label, fieldset > legend')?.textContent || '').trim())
    .filter(t => !t.startsWith('Address')));
  await page.focus(`${add} input[type="url"]`); await page.keyboard.press('End'); await page.keyboard.type('zeus');
  await page.focus(`${add} input[name="https://example.org/team#title"]`); await page.keyboard.type('Zeus');
  await page.focus(`${add} button[type="submit"]`); await page.keyboard.press('Enter');
  seen.added = await said('Applied by');
  if (shot) await page.screenshot({ path: shot });

  // The hosted build and a published view: no Edit, no Add an item, no item form.
  const offered = async (target, headers) => {
    const context = await browser.newContext({ viewport: { width: 1400, height: 1000 }, extraHTTPHeaders: headers });
    const p = await context.newPage();
    p.setDefaultTimeout(90000);
    p.on('pageerror', e => errors.push(String(e)));
    await p.goto(target);
    // A published source's name carries the drafts' prefix; its value still ends with the source's own name.
    await p.waitForSelector('#source option[value$="people"]', { state: 'attached' });
    await p.selectOption('#source', await p.$eval('#source option[value$="people"]', o => o.value));
    await p.waitForSelector('.layer-line', { state: 'attached' });
    await open(p, 'Ada', 'https://example.org/data/ada');
    const item = await p.evaluate(() => ({ edit: [...document.querySelectorAll('summary')].filter(s => s.textContent === 'Edit this item').length,
                                           forms: document.querySelectorAll('.item-form').length }));
    await open(p, 'Project', 'https://example.org/team#Project');
    await p.waitForTimeout(300);
    const add = await p.evaluate(() => [...document.querySelectorAll('summary')].filter(s => s.textContent.startsWith('Add an item')).length);
    await context.close();
    return { edit: item.edit, add, forms: item.forms };
  };
  seen.hosted = await offered(hostedUrl, { 'X-Pronto-Preview': 'pw' });
  seen.published = await offered(publishedUrl, {});
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})();
