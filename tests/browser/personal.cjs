// A person's own marks in the page (spec 005 V-36 to V-39, change 053): a colour, tags and a note set on a term, said in
// words, kept beside the source; a term moved in the picture stays put when the page opens again; the actions sit in
// one menu. Prints one JSON line.
const { press, details } = require('./bar.cjs');
const { chromium } = require('playwright');
(async () => {
  const [base, token, iri, shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 900 } });
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  const seen = {};
  await page.goto(`${base}/?token=${token}`);
  await page.waitForFunction(() => document.querySelector('#diagram .dg-node'));
  // The clinic opens on its concepts (change 094); the marks here are on its classes, so they are shown in the hierarchy.
  await press(page, 'view', '[data-perspective="hierarchy"]');
  const open = async label => {
    await page.focus('#search'); await page.fill('#search', label);
    await page.waitForSelector(`#results li:has-text("${label}")`);
    await page.click(`#results li:has-text("${label}")`);
    await page.waitForFunction(l => document.querySelector('.detail h2')?.textContent === l && document.querySelector('#diagram .dg-focus')?.getAttribute('aria-label').startsWith(l + ','), label);
  };
  await open('Room');

  // The menu: closed until opened, and holding the actions.
  const menu = { closed: await page.$eval('#actions-menu', m => m.hidden) };
  await page.click('.actions-toggle');
  menu.opened = !(await page.$eval('#actions-menu', m => m.hidden));
  menu.items = await page.$$eval('#actions-menu button:not([hidden])', b => b.map(x => x.textContent));
  await page.keyboard.press('Escape');
  seen.menu = menu;

  // Marks set in the detail panel.
  await page.click('.detail .personalise summary');
  await page.check('.personal-form input[name="use-colour"]');
  await page.fill('.personal-form input[name="colour"]', '#2a6f97');
  await page.fill('.personal-form input[name="tags"]', 'estate, review');
  await page.fill('.personal-form textarea[name="note"]', '<b>not bold</b>');
  await page.click('.personal-form button[type="submit"]');
  await page.waitForSelector('.detail .marks');
  seen.saved = await page.textContent('.personal-form [role="status"]');
  seen.marks = await page.textContent('.detail .marks');
  seen.noteIsText = (await page.$$('.detail .marks b')).length === 0;
  await page.waitForSelector('#diagram .dg-focus .dg-mark');
  seen.twin = await page.textContent('#diagram-twin .dg-twin-focus');
  seen.ringColour = await page.$eval('#diagram .dg-focus .dg-mark', n => getComputedStyle(n).stroke);
  seen.tagList = await page.$$eval('.your-tags .tag', b => b.map(x => x.textContent));

  // A term moved in the diagram, and the diagram chosen as the view, stay as they were left.
  // The diagram is answered slowly here, as on a loaded machine: the shapes of the picture drawn before the table must not
  // be taken for the new one, so the page says it is busy until the new picture is drawn.
  let slow = true;
  await page.route(/\/api\/diagram\?/, async route => { if (slow) await new Promise(r => setTimeout(r, 800)); await route.continue(); });
  await press(page, 'view', '[data-view="table"]'); await press(page, 'view', '[data-view="picture"]');
  seen.busyWhileDrawing = await page.$eval('#diagram', d => d.getAttribute('aria-busy'));
  await page.waitForSelector('#diagram:not([aria-busy])');
  slow = false;
  await page.waitForSelector('#diagram .dg-node:not(.dg-focus)');
  await page.$eval('#diagram', n => n.scrollIntoView({ block: 'end' }));
  const key = await page.$eval('#diagram .dg-node:not(.dg-focus)', n => n.dataset.id);
  const place = () => page.$eval(`#diagram .dg-node[data-id="${key}"]`, n => { const r = n.getBoundingClientRect(), d = document.querySelector('#diagram').getBoundingClientRect(); return [r.left - d.left, r.top - d.top]; });
  const box = await (await page.$(`#diagram .dg-node[data-id="${key}"] .dg-shape`)).boundingBox();
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width / 2 + 70, box.y + box.height / 2 + 50, { steps: 8 });
  await page.mouse.up();
  const where = await place();
  await page.waitForTimeout(1200);
  if (shot) await page.screenshot({ path: shot });
  await page.reload();
  await page.waitForFunction(() => document.querySelector('#diagram .dg-focus'));
  if (!(await page.textContent('.detail h2')).startsWith('Room')) await open('Room');
  await details(page);
  await page.waitForTimeout(300);
  await page.$eval('#diagram', n => n.scrollIntoView({ block: 'end' }));
  const after = await place();
  seen.pinnedAfterReload = Math.abs(after[0] - where[0]) < 10 && Math.abs(after[1] - where[1]) < 10;
  seen.where = [where, after];
  seen.url = page.url(); seen.pressed = await page.$$eval('.view', b => b.map(x => x.dataset.view + ':' + x.getAttribute('aria-pressed')));
  seen.viewAfterReload = await page.getAttribute('.view[aria-pressed="true"]', 'data-view', { timeout: 2000 }).catch(() => null);
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
