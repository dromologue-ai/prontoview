// Build your own (change 059), as a visitor to a hosted site: the guide is in sight beside the menu and at the address
// #build; it offers ProntoView's own skill from this page's release, a link to the ontology site for the ontology
// skills (change 078), and its guides; from it the visitor creates an ontology, adds a class, links it to a class it
// names, gives it a detail, and downloads the Turtle. The host sees only GET requests.
// Prints one JSON line; the Python test judges it.
const fs = require('fs');
const { opened, press } = require('./bar.cjs');
const { chromium } = require('playwright');
(async () => {
  const [url, password, shot] = process.argv.slice(2);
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
  // The address #build opens the guide at once, over the first source.
  await page.goto(url + '#build');
  await page.waitForSelector('.detail h2:text("Build your own")');
  seen.byAddress = await page.textContent('.detail h2');
  await page.goto(url);
  await page.waitForSelector('.detail h2', { state: 'attached' });
  // The button is in the menu (change 093), and reached by the keyboard.
  await opened(page, 'actions');
  seen.visible = await page.isVisible('.title-row .build-own');
  await page.focus('.title-row .build-own');
  await page.keyboard.press('Enter');
  await page.waitForSelector('.detail h2:text("Build your own")');
  seen.ways = await page.$$eval('.detail .guide-way h3', h => h.map(x => x.textContent));
  seen.skills = await page.$$eval('.detail [data-skill]', a => a.map(x => x.getAttribute('href')));
  seen.skillsSite = await page.getAttribute('.detail [data-skills-site]', 'href');
  seen.guides = await page.$$eval('.detail [data-guide-link]', a => a.map(x => x.getAttribute('href')));
  seen.code = await page.textContent('.detail .guide-code');
  if (shot) await page.screenshot({ path: shot });
  // From the guide: create an ontology, add a class, link it and give it a detail, all in words.
  await page.click('.detail [data-guide="create"]');
  await page.click('.card[data-kind="ontology"]');
  await page.fill('form[aria-label="Create"] input[name="title"]', 'Rota');
  await page.fill('form[aria-label="Create"] input[name="namespace"]', 'https://example.org/rota#');
  await page.click('form[aria-label="Create"] button[type="submit"]');
  await page.waitForFunction(() => document.querySelector('.banner h1')?.textContent === 'Rota');
  const add = page.locator('.detail form[aria-label="Add a class to the ontology"]');
  await add.locator('input[name="label"]').fill('Shift');
  await add.locator('button[type="submit"]').click();
  await notice('Add Shift');
  await page.click('.detail .add-link summary');
  const link = page.locator('.detail form[aria-label="Link it to another class"]');
  await link.locator('input[name="name"]').fill('is staffed by');
  await link.locator('input[name="to"]').fill('Volunteer');
  await link.locator('button[type="submit"]').click();
  seen.linked = await notice('Link is staffed by to Volunteer');
  await page.click('.detail .add-detail summary');
  const detail = page.locator('.detail form[aria-label="Give it a detail"]');
  await detail.locator('input[name="name"]').fill('start date');
  await detail.locator('select[name="kind"]').selectOption('date');
  await detail.locator('button[type="submit"]').click();
  seen.detailed = await notice('Add the detail start date');
  // A second link to the class now known reuses it rather than making another.
  await page.click('.detail .add-link summary');
  await link.locator('input[name="name"]').fill('is led by');
  await link.locator('input[name="to"]').fill('volunteer');
  await link.locator('button[type="submit"]').click();
  await notice('Link is led by to volunteer');
  const [download] = await Promise.all([page.waitForEvent('download'), press(page, 'actions', 'text=Download as Turtle')]);
  seen.download = { name: download.suggestedFilename(), text: fs.readFileSync(await download.path(), 'utf8') };
  seen.writes = writes;
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})();
