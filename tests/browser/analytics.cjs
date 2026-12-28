// Opens the site's pages as a visitor does (change 086), at its own address and at another address, with every request
// answered from the built folder and Google's own script answered empty, so nothing leaves the machine. Prints one JSON
// line: what each address asked of Google, and what the visitor's choice did.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml',
                '.png': 'image/png', '.woff2': 'font/woff2', '.ttl': 'text/turtle' };
(async () => {
  const folder = process.argv[2];
  const browser = await chromium.launch();
  const open = async host => {
    const context = await browser.newContext(); const google = [], errors = [];
    await context.route('**/*', route => {
      const url = new URL(route.request().url());
      if (url.href === 'https://dromologue.ai/prontoview/handover/') return route.abort(); // R-21, judged by moved.cjs
      if (url.hostname !== host) { google.push(url.href); return route.fulfill({ contentType: 'text/javascript', body: '' }); }
      let file = path.join(folder, decodeURIComponent(url.pathname.replace(/^\//, '')));
      if (url.pathname.endsWith('/')) file = path.join(file, 'index.html');
      if (!fs.existsSync(file)) return route.fulfill({ status: 404, body: '' });
      return route.fulfill({ contentType: TYPES[path.extname(file)] || 'application/octet-stream', body: fs.readFileSync(file) });
    });
    const page = await context.newPage(); page.on('pageerror', e => errors.push(String(e)));
    return { page, google, errors, at: p => page.goto(`https://${host}/${p}`) };
  };
  const layer = page => page.evaluate(() => (window.dataLayer || []).map(a => JSON.parse(JSON.stringify([...a]))));
  const shown = page => page.$$eval('.consent:not([hidden])', b => b.length);
  const seen = {};

  const other = await open('example.org'); await other.at('');
  seen.other = { google: other.google, banner: await other.page.$$eval('.consent', b => b.length), choice: await other.page.isVisible('[data-cookie-choice]') };

  const site = await open('prontoview.dromologue.ai'); await site.at('');
  seen.first = { google: [...site.google], banner: await shown(site.page), layer: await layer(site.page) };
  await site.page.click('.consent button:text("Decline")');
  seen.declined = { kept: await site.page.evaluate(() => localStorage.getItem('dromologue_consent')), banner: await shown(site.page), last: (await layer(site.page)).pop() };
  await site.at('guides/');
  seen.later = { banner: await shown(site.page), layer: await layer(site.page) };
  await site.page.click('[data-cookie-choice]');
  seen.again = { banner: await shown(site.page), focus: await site.page.evaluate(() => document.activeElement.textContent) };
  await site.page.keyboard.press('Enter');
  seen.accepted = { kept: await site.page.evaluate(() => localStorage.getItem('dromologue_consent')), last: (await layer(site.page)).pop() };
  await site.at('');
  await site.page.evaluate(() => document.addEventListener('click', e => e.preventDefault()));
  await site.page.click('a[data-start="create"]');
  seen.start = (await layer(site.page)).pop();

  const before = site.google.length;
  await site.at('viewer/');
  await site.page.waitForSelector('.detail:not([aria-busy]) h2', { state: 'attached', timeout: 60000 });
  seen.viewer = { google: site.google.slice(before), layer: await layer(site.page), banner: await site.page.$$eval('.consent', b => b.length) };
  seen.errors = [...other.errors, ...site.errors];
  console.log(JSON.stringify(seen));
  await browser.close();
})();
