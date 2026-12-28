// The site's front page and the editor's start page (change 089), as a visitor uses them: create, open by choosing and by
// dropping, copy an example, come back and carry on. Prints one JSON line; pictures go to SHOTS when it is set.
const { opened } = require('./bar.cjs');
const { chromium } = require('playwright');
const { readFileSync } = require('fs');
const { basename } = require('path');
(async () => {
  const [url, owl, bad] = process.argv.slice(2);
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await context.newPage();
  page.setDefaultTimeout(12000);
  const seen = { errors: [], asked: [] };
  page.on('pageerror', e => seen.errors.push(String(e)));
  page.on('request', r => { if (r.method() !== 'GET' || !(r.url().startsWith(url) || /^(blob|data):/.test(r.url()))) seen.asked.push(`${r.method()} ${r.url()}`); });
  const shot = async name => { if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/${name}.png`, fullPage: true }); };
  const titled = title => page.waitForFunction(t => document.querySelector('.start-pane')?.hidden && document.querySelector('.banner h1')?.textContent === t
    && document.querySelector('.detail:not([aria-busy]) h2'), title);
  const started = () => page.waitForSelector('.start-pane:not([hidden]) h1');
  const drop = file => page.evaluate(([name, text]) => {
    const carried = new DataTransfer();
    carried.items.add(new File([text], name));
    document.body.dispatchEvent(new DragEvent('dragover', { dataTransfer: carried, bubbles: true, cancelable: true }));
    document.body.dispatchEvent(new DragEvent('drop', { dataTransfer: carried, bubbles: true, cancelable: true }));
  }, [basename(file), readFileSync(file, 'utf8')]);
  const wide = () => page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  const work = () => page.$$eval('.start-mine li strong', n => n.map(x => x.textContent));

  await page.goto(url); await shot('front');
  seen.front = { ways: await page.$$eval('.ways a', n => n.map(a => a.textContent)), drop: await page.isVisible('[data-drop]') };
  // Create new: the editor opens at its form.
  await page.click('.ways >> text=Create new'); await started(); await shot('new');
  seen.newFocus = await page.evaluate(() => document.activeElement.className);
  await page.click('.start-create [data-kind="ontology"]');
  await page.fill('.start-create [name="title"]', 'Garden'); await page.click('.start-create button[type="submit"]');
  await titled('Garden'); await shot('made');
  await opened(page, 'actions');
  seen.download = await page.isVisible('[data-action="download"]');
  await page.goBack(); await started();
  seen.back = await work();
  // Open a file from the front page: chosen, then dropped.
  await page.goto(url);
  await page.setInputFiles('input[type="file"]', owl); await titled('Zoo');
  seen.reloads = await page.evaluate(() => location.hash.includes('source='));
  await page.reload(); await titled('Zoo');
  await page.goto(url); await drop(owl);
  await page.waitForURL(/editor/); await titled('Zoo');
  // A file that is not read is refused on the start page, in words; the same page then takes a good one.
  await page.goto(`${url}editor/`); await started();
  await drop(bad);
  await page.waitForFunction(() => document.querySelector('.start-said').textContent.startsWith('Not opened'));
  seen.refused = await page.textContent('.start-said');
  seen.mine = await work(); await shot('start');
  // An example is copied and changed, and the example itself is as it was.
  await page.click('[aria-label="Edit a copy: A tool library, a fictional example"]');
  await titled('A tool library, a fictional example, my copy');
  await page.evaluate(() => { for (const d of document.querySelectorAll('.detail details')) d.open = true; });
  seen.editable = await page.$$eval('.detail form', n => n.length) > 0;
  await opened(page, 'actions');
  seen.copyOffered = { copy: await page.isVisible('[data-action="copy"]') };
  await page.goBack(); await started();
  await page.click('[aria-label="View: A tool library, a fictional example"]'); await titled('A tool library, a fictional example');
  await opened(page, 'actions');
  seen.copyOffered.example = await page.isVisible('[data-action="copy"]'); await page.click('[data-action="start"]'); await started();
  await page.click('[aria-label="Carry on: Garden"]'); await titled('Garden');
  // Deleting returns to the start page, without it.
  for (let n = 0; n < 2; n++) { if (await page.isHidden('#actions-menu')) await page.click('.actions-toggle'); await page.click('[data-action="delete"]'); }
  await started();
  seen.left = await work();
  // The examples page is the viewer it was: it opens an example, and offers a copy of it.
  await page.goto(`${url}viewer/`); await titled('The Dromologue practices');
  await opened(page, 'actions');
  seen.viewer = { copy: await page.isVisible('[data-action="copy"]') };
  seen.viewer.start = await page.isVisible('[data-action="start"]');
  // On a phone neither page is wider than the screen; with no script the front page still leads to the editor.
  await page.setViewportSize({ width: 360, height: 740 });
  await page.goto(url); seen.phone = [await wide()]; await shot('front-phone');
  await page.goto(`${url}editor/#new`); await started(); seen.phone.push(await wide()); await shot('start-phone');
  const plain = await (await browser.newContext({ javaScriptEnabled: false })).newPage();
  await plain.goto(url);
  seen.plain = { ways: await plain.$$eval('.ways a', n => n.map(a => a.getAttribute('href'))), drop: await plain.isVisible('[data-drop]') };
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(error => { console.error(error); process.exit(1); });
