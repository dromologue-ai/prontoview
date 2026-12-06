// The acceptance test on the Pronto site's hosted viewer: the read-only web build, served by Pronto, showing the
// Calderbank demo ontology. Prints one JSON line of what it saw and exits non-zero when a check fails.
// Usage: node site.cjs URL [screenshot]; the preview password, while the site has one, comes from PRONTO_PREVIEW_PASSWORD.
const { chromium } = require('playwright');
(async () => {
  const [url, shot] = process.argv.slice(2);
  const headers = process.env.PRONTO_PREVIEW_PASSWORD ? { 'X-Pronto-Preview': process.env.PRONTO_PREVIEW_PASSWORD } : {};
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1400, height: 900 }, extraHTTPHeaders: headers });
  const page = await context.newPage();
  const errors = [], seen = {}, failures = [];
  const check = (ok, what) => { if (!ok) failures.push(what); };
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  try {
    const response = await page.goto(url, { waitUntil: 'domcontentloaded' });
    seen.status = response.status();
    seen.csp = response.headers()['content-security-policy'] || '';
    check(seen.status === 200, 'the page answers 200');
    if (seen.status !== 200) throw new Error(`The page answered ${seen.status}`);
    check(/script-src[^;]*'self'/.test(seen.csp) && !/unsafe-inline|unsafe-eval/.test(seen.csp.split(';').find(d => d.trim().startsWith('script-src')) || ''),
          'scripts only from the site itself');
    await page.waitForSelector('.ring-focus', { timeout: 60000 });
    const session = await page.evaluate(async () => (await fetch('api/session', { credentials: 'same-origin' })).json());
    seen.contract = session.contract.version;
    seen.sources = session.sources.map(s => s.name);
    check(session.read_only === true && session.sources.every(s => !s.editable && !s.file_editable), 'every source read-only');
    check(seen.sources.includes('calderbank'), 'the Calderbank demo is offered');
    // Asked from outside the page, so the refusal is not counted as one of the page's own errors.
    seen.edit = (await context.request.post(new URL('api/edit', url).href, { data: {}, failOnStatusCode: false })).status();
    check(seen.edit === 404 || seen.edit === 403 || seen.edit === 405, 'no edit path');
    await page.selectOption('#source', 'calderbank');
    await page.waitForFunction(() => /calderbank/i.test(document.querySelector('#source')?.value || ''));
    await page.focus('#search');
    await page.keyboard.type('practice');
    await page.waitForSelector('#results li', { timeout: 30000 });
    // Step down the results to the first that is not already the focus, so the search must move the picture.
    const before = (await page.textContent('.ring-focus')).trim();
    let chosen = '';
    for (let step = 0; step < 5 && (!chosen || chosen === before); step++) {
      await page.keyboard.press('ArrowDown');
      chosen = (await page.textContent('#results [aria-selected="true"] .result-label') || '').trim();
    }
    seen.chosen = chosen;
    check(chosen && chosen !== before, 'search offers a term other than the starting focus');
    await page.keyboard.press('Enter');
    await page.waitForFunction(c => document.querySelector('.ring-focus')?.textContent.trim() === c
                                    && document.querySelector('.detail h2')?.textContent.trim() === c, chosen, { timeout: 30000 });
    seen.focus = await page.textContent('.ring-focus');
    seen.overlaps = await page.$$eval('.ring-node', nodes => {
      const boxes = nodes.map(n => [n.textContent, n.getBoundingClientRect()]), found = [];
      for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
        const [a, p] = boxes[i], [b, q] = boxes[j];
        if (p.left < q.right - 1 && q.left < p.right - 1 && p.top < q.bottom - 1 && q.top < p.bottom - 1) found.push([a, b]);
      }
      return found;
    });
    check(seen.overlaps.length === 0, 'no two labels in the picture overlap');
    seen.picture = await page.$$eval('.ring-node', nodes => nodes.map(n => n.dataset.key).sort());
    seen.twin = await page.$$eval('#twin button', nodes => nodes.map(n => n.dataset.key).sort());
    check(seen.picture.length > 1 && JSON.stringify(seen.picture) === JSON.stringify(seen.twin), 'the picture and its text twin agree');
    seen.forms = await page.$$eval('form', forms => forms.map(f => f.getAttribute('aria-label')));
    check(seen.forms.length === 0, 'no edit form is offered');
    seen.injected = await page.evaluate(() => document.querySelectorAll('#app script, #app img, #app iframe').length);
    check(seen.injected === 0, 'source text is never markup');
    if (shot) await page.screenshot({ path: shot });
  } catch (error) {
    failures.push(String(error).split('\n')[0]);
  }
  seen.errors = errors;
  check(errors.length === 0, 'no console errors');
  seen.failures = failures;
  console.log(JSON.stringify(seen));
  await browser.close();
  process.exit(failures.length ? 1 : 0);
})();
