// The page's light and dark themes in a real browser (spec 005 P-10 and P-11, change 069): the device's theme is
// followed until the person chooses Light or Dark in the menu, the choice holds across a reload, and every visible
// piece of text on every view meets WCAG 2.2 AA against the ground it sits on, in both themes and in high contrast.
// The diagrams keep their light sheet in both themes. Prints one JSON line; the Python test judges it.
const { opened, closed, press } = require('./bar.cjs');
const { chromium } = require('playwright');

const { scan, everyView } = require('./contrast.cjs');

(async () => {
  const [url] = process.argv.slice(2);
  const browser = await chromium.launch();
  const errors = [];
  // The source opens on its first view; the VOWL diagram is chosen so its sheet is on the page.
  const ready = async page => {
    await page.waitForSelector('.view[data-view="picture"]', { state: 'attached' });
    await page.waitForFunction(() => document.querySelector('.banner h1')?.textContent);
    await press(page, 'view', '.view[data-view="picture"]');
    await page.waitForSelector('#diagram .dg-node');
  };
  const open = async scheme => {
    const context = await browser.newContext({ viewport: { width: 1400, height: 900 }, colorScheme: scheme });
    const page = await context.newPage();
    page.on('pageerror', e => errors.push(String(e)));
    await page.goto(url);
    await ready(page);
    return { context, page };
  };
  const colours = page => page.evaluate(() => {
    const at = s => { const e = document.querySelector(s); return e ? getComputedStyle(e).backgroundColor : null; };
    return { body: at('body'), ink: getComputedStyle(document.body).color, sheet: at('.perspective-diagram'), zoom: at('.diagram-zoom button'),
             scheme: getComputedStyle(document.documentElement).colorScheme, theme: document.documentElement.dataset.theme || '' };
  });
  const out = {};

  // Dark, as the device asks.
  {
    const { context, page } = await open('dark');
    out.dark = { colours: await colours(page), views: await everyView(page) };
    // Planted: one heading drawn in a grey too dark for its ground; the scan must name it.
    await opened(page, 'about');
    await page.evaluate(() => document.querySelector('.about h2').style.setProperty('color', '#3a3540', 'important'));
    out.dark.planted = (await page.evaluate(scan)).failures;
    await page.evaluate(() => document.querySelector('.about h2').style.removeProperty('color'));
    await closed(page, 'about');
    // High contrast in dark.
    await page.click('.actions-toggle');
    await page.click('.actions-menu .toggle:not(.reset):not([data-theme])');
    await page.keyboard.press('Escape');
    out.dark.highContrast = { colours: await colours(page), views: await everyView(page) };
    await page.click('.actions-toggle');
    await page.click('.actions-menu .toggle:not(.reset):not([data-theme])');
    await page.keyboard.press('Escape');
    // The choice: Light by keyboard, kept across a reload, then the device again.
    await page.click('.actions-toggle');
    out.choices = await page.$$eval('.actions-menu [data-theme]', b => b.map(x => [x.textContent, x.getAttribute('aria-pressed')]));
    out.group = await page.$$eval('.actions-menu .themes', g => g.map(x => [x.getAttribute('role'), x.getAttribute('aria-label')]));
    if (!out.choices.length) { out.errors = errors; console.log(JSON.stringify(out)); await browser.close(); return; }
    await page.focus('.actions-menu [data-theme="light"]');
    await page.keyboard.press('Enter');
    out.light = { colours: await colours(page), menuOpen: !(await page.$eval('#actions-menu', m => m.hidden)) };
    await page.reload();
    await ready(page);
    out.light.reloaded = await colours(page);
    out.light.kept = await page.evaluate(() => localStorage.getItem('prontoview.theme.v1'));
    out.light.views = await everyView(page);
    await page.click('.actions-toggle');
    await page.click('.actions-menu [data-theme="device"]');
    out.device = { colours: await colours(page), kept: await page.evaluate(() => localStorage.getItem('prontoview.theme.v1')) };
    // A stored value the page never wrote is ignored, and the device's theme stands.
    await page.evaluate(() => localStorage.setItem('prontoview.theme.v1', 'url(javascript:alert(1))'));
    await page.reload();
    await ready(page);
    out.device.tampered = await colours(page);
    await context.close();
  }

  // Light, as the device asks, and Dark chosen in spite of it.
  {
    const { context, page } = await open('light');
    out.lightDevice = await colours(page);
    await page.click('.actions-toggle');
    await page.click('.actions-menu [data-theme="dark"]');
    await page.keyboard.press('Escape');
    out.darkChosen = { colours: await colours(page), views: await everyView(page) };
    await context.close();
  }
  out.errors = errors;
  console.log(JSON.stringify(out));
  await browser.close();
})();
