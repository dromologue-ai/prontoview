// Counts visits to the pages of ProntoView's own site (R-18, change 086), under the same Google Analytics property, the
// same rules as dromologue.ai. The choice is asked and kept at this address, since a browser keeps it by address. The viewer
// never loads this file, and it does nothing at any other address: a copy of the site or a build on a person's own
// machine counts nobody.
(() => {
  if (location.hostname !== 'prontoview.dromologue.ai') return;
  const ID = 'G-E6VCG1C7ZC', KEY = 'dromologue_consent';
  // Where the law asks for consent first: the EU, the EEA, the United Kingdom and Switzerland.
  const ASK = ['AT', 'BE', 'BG', 'HR', 'CY', 'CZ', 'DK', 'EE', 'FI', 'FR', 'DE', 'GR', 'HU', 'IE', 'IT', 'LV', 'LT', 'LU', 'MT',
    'NL', 'PL', 'PT', 'RO', 'SK', 'SI', 'ES', 'SE', 'IS', 'LI', 'NO', 'GB', 'CH'];
  const read = () => { try { return localStorage.getItem(KEY); } catch { return null; } };
  const keep = choice => { try { if (choice) localStorage.setItem(KEY, choice); else localStorage.removeItem(KEY); } catch { /* asked again next time */ } };

  window.dataLayer = window.dataLayer || [];
  function gtag() { window.dataLayer.push(arguments); }
  const allow = granted => gtag('consent', 'update', { analytics_storage: granted ? 'granted' : 'denied' });
  gtag('consent', 'default', { analytics_storage: 'granted', ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied' });
  gtag('consent', 'default', { analytics_storage: 'denied', ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied',
    wait_for_update: 500, region: ASK });
  if (read()) allow(read() === 'granted');
  gtag('js', new Date());
  gtag('config', ID);
  const tag = document.createElement('script');
  tag.async = true;
  tag.src = `https://www.googletagmanager.com/gtag/js?id=${ID}`;
  document.head.append(tag);

  // The question, asked until it is answered. Accepting and declining take one click each.
  const banner = document.createElement('section');
  banner.className = 'consent';
  banner.setAttribute('aria-label', 'Cookie choice');
  const words = document.createElement('p');
  const terms = document.createElement('a');
  terms.href = 'https://dromologue.ai/terms/';
  terms.textContent = 'Terms of Use';
  words.append('We use Google Analytics to understand how this site is used. The viewer and what you open in it are never counted. ', terms, '.');
  const button = (label, choice) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = label;
    b.addEventListener('click', () => { keep(choice); allow(choice === 'granted'); banner.hidden = true; });
    return b;
  };
  banner.append(words, button('Accept analytics', 'granted'), button('Decline', 'denied'));
  banner.hidden = !!read();
  document.body.append(banner);

  const again = document.querySelector('[data-cookie-choice]');
  if (again) {
    again.hidden = false;
    again.addEventListener('click', () => { keep(null); allow(false); banner.hidden = false; banner.querySelector('button').focus(); });
  }
  // Which way in a visitor chose from this site: the page's own name for the link, never anything the visitor typed.
  for (const link of document.querySelectorAll('a[data-start]')) {
    link.addEventListener('click', () => gtag('event', 'prontoview_start', { choice: link.dataset.start }));
  }
})();
