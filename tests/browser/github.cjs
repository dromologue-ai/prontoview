// Proposing a change through GitHub in the page (spec 014, change 083), against a stand-in: signing in with a code, picking
// a repository and two files, adding a statement to each, looking at the change and submitting both together. Prints one JSON line.
const { opened } = require('./bar.cjs');
const { chromium } = require('playwright');
(async () => {
  const [base, token, shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 900 } });
  const errors = [], requests = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('request', r => requests.push(r.url()));
  const seen = { errors, requests };
  const shoot = async name => { if (shot) await page.screenshot({ path: `${shot}-${name}.png` }); };
  const addName = async () => {
    await page.waitForSelector('#diagram .dg-node');
    await page.focus('#search'); await page.fill('#search', 'Vessel');
    await page.waitForSelector('#results li:has-text("Vessel")');
    await page.click('#results li:has-text("Vessel")');
    await page.waitForFunction(() => document.querySelector('.detail h2')?.textContent === 'Vessel');
    await page.waitForSelector('.detail:not([aria-busy])', { state: 'attached' });
    await page.click('.detail summary:text-is("Add a statement")');
    await page.fill('form[aria-label="Add a statement"] input[name="value"]', 'Craft');
    await page.click('form[aria-label="Add a statement"] button[type="submit"]');
    await page.waitForSelector('[data-github="review"]:not([hidden])', { state: 'attached' });
    await page.waitForSelector('.detail .notice');
  };
  await page.goto(`${base}/?token=${token}`);
  await page.click('.actions-toggle');
  await page.click('[data-action="github"]');
  await page.click('.detail form button:has-text("Sign in with GitHub")');
  seen.code = await page.textContent('.github-code');
  seen.signInLink = await page.getAttribute('[data-github="enter"]', 'href');
  await shoot('code');
  await page.waitForSelector('.github-who', { timeout: 15000 });
  seen.signedIn = await page.textContent('.github-who span');
  await page.keyboard.type('harbour/ontology');       // the repository field has the focus
  await page.keyboard.press('Enter');
  await page.waitForSelector('.github-files li');
  seen.files = await page.$$eval('.github-files li', items => items.map(i => i.textContent));
  await shoot('files');
  await page.click('.github-files li button');
  await page.waitForSelector('.github-strip:not([hidden])', { state: 'attached' });
  seen.before = await page.textContent('.github-state');
  await addName();
  // The second file, from the same repository, without naming it again.
  seen.waiting = await page.textContent('.about-toggle');
  await opened(page, 'about');
  await page.focus('[data-github="another"]');
  await page.keyboard.press('Enter');
  await page.waitForSelector('.github-files li');
  seen.filesAgain = await page.$$eval('.github-files li', items => items.map(i => i.textContent));
  await page.click('.github-files li:nth-child(2) button');
  await page.waitForFunction(() => document.querySelector('.github-strip')?.textContent.includes('shapes.ttl'));
  await page.waitForFunction(() => document.querySelector('.github-state')?.textContent === 'No change yet.');
  await addName();
  await shoot('changed');
  await opened(page, 'about');
  await page.focus('[data-github="review"]');
  await page.keyboard.press('Enter');
  await page.waitForSelector('.github-diff');
  seen.focusAfterReview = await page.evaluate(() => document.activeElement.textContent);
  seen.diffs = await page.$$eval('.github-diff', all => all.map(d => d.textContent));
  seen.parts = await page.$$eval('.github-file h3', all => all.map(h => h.textContent));
  seen.ticked = await page.$$eval('.github-file input[name="file"]', all => all.map(i => i.checked));
  await page.fill('form[aria-label="Submit your change"] input[name="title"]', 'A second name');
  await page.setViewportSize({ width: 390, height: 844 });
  seen.overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
  if (shot) { await page.waitForTimeout(400); await shoot('phone'); }
  await page.setViewportSize({ width: 1400, height: 900 });
  if (shot) { await page.waitForTimeout(600); await page.$eval('form[aria-label="Submit your change"]', n => n.scrollIntoView({ block: 'end' })); await page.waitForTimeout(300); }
  await shoot('review');
  await page.click('form[aria-label="Submit your change"] button[type="submit"]');
  await page.waitForSelector('[data-github="pull"]', { timeout: 60000 });
  seen.link = await page.getAttribute('[data-github="pull"]', 'href');
  seen.done = await page.textContent('.detail');
  seen.said = await page.textContent('#announce');
  await shoot('done');
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
