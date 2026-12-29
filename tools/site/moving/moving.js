// The site moved to prontoview.ai (R-22, change 099), and a browser keeps what a visitor made under the address it was
// made at. The two addresses are different sites to a browser, so neither may read the other's store out of sight: the
// person presses a button, and the page at the old address gives what it holds to a page it opens at the new one.
// It passes from one window to the other inside the browser and is sent nowhere. Nothing at the old address is changed
// but a mark that says it was done, and nothing already at the new address is written over.
//
// The one page has two parts. At the old address it stands in for the editor and the examples: a visitor with no work
// there goes straight on to the same place at the new address. At the new address it receives.
(() => {
  const OLD = 'https://prontoview.dromologue.ai', NEW = 'https://prontoview.ai', OLDEST = 'https://dromologue.ai';
  const DONE = 'prontoview.moved', GONE = 'prontoview.moved-on';
  // A key to somebody's account belongs to the address it was given to, so it stays there: the person signs in again.
  const STAYS = ['prontoview.account', 'prontoview.account.asked', DONE, GONE];
  // What counts as work: drafts, those of an early release, and a person's own marks. A colour theme alone does not.
  const WORK = /^prontoview\.(drafts\.v1$|personal\.v1:)/;
  if (window.parent !== window) return;
  const said = document.querySelector('[data-said]');

  const element = (name, words, more = {}) => Object.assign(document.createElement(name), { textContent: words }, more);
  const say = (...parts) => said.replaceChildren(...parts);
  const link = (words, href) => { const p = element('p', ''); p.append(element('a', words, { href })); return p; };

  const store = work => new Promise((resolve, reject) => {
    const request = indexedDB.open('prontoview', 1);
    request.onupgradeneeded = () => request.result.createObjectStore('drafts', { keyPath: 'id' });
    request.onerror = request.onblocked = () => reject(request.error);
    request.onsuccess = () => {
      const transaction = request.result.transaction('drafts', 'readwrite'), told = work(transaction.objectStore('drafts'));
      transaction.oncomplete = () => { request.result.close(); resolve(told); };
      transaction.onabort = () => { request.result.close(); reject(transaction.error); };
    };
  });

  // ---- at the old address
  const held = async () => {
    const kept = {};
    for (const key of Object.keys(localStorage)) if (key.startsWith('prontoview.') && !STAYS.includes(key)) kept[key] = localStorage.getItem(key);
    const found = [];
    await store(table => { table.getAll().onsuccess = event => found.push(...event.target.result); });
    return { drafts: found, kept };
  };

  // What was made at the address before this one, dromologue.ai/prontoview/, and never brought here. The two are parts of
  // one site, so its handover page answers out of sight.
  const oldest = () => new Promise(resolve => {
    const frame = element('iframe', '', { hidden: true, title: 'What this browser kept at the first address', src: `${OLDEST}/prontoview/handover/` });
    const nothing = setTimeout(() => { frame.remove(); resolve({ drafts: [], kept: {} }); }, 4000);
    addEventListener('message', event => {
      if (event.origin !== OLDEST || event.source !== frame.contentWindow || event.data?.prontoview !== 'handover') return;
      clearTimeout(nothing); frame.remove(); resolve(event.data);
    });
    document.body.append(frame);
  });

  const give = async () => {
    const place = /^\/(editor|viewer)\//.exec(location.pathname);
    // The answer to a sign-in begun at the old address is of no use at the new one.
    const search = new URLSearchParams(location.search).has('state') ? '' : location.search;
    const to = `/${place ? place[1] : 'editor'}/${place ? search + location.hash : ''}`;
    if (place && localStorage.getItem(GONE)) { location.replace(NEW + to); return; }
    const mine = await held();
    const first = localStorage.getItem(DONE) ? { drafts: [], kept: {} } : await oldest();
    const have = new Set(mine.drafts.map(draft => draft.id));
    const drafts = [...mine.drafts, ...first.drafts.filter(draft => !have.has(draft.id))], kept = { ...first.kept, ...mine.kept };
    for (const key of STAYS) delete kept[key];
    if (!drafts.length && !Object.keys(kept).some(key => WORK.test(key))) {
      if (place) location.replace(NEW + to);
      else say(element('p', 'This browser keeps no work from the old address.'), link('Go to the editor', `${NEW}/editor/`));
      return;
    }

    let opened = null;
    const button = element('button', 'Bring my work to prontoview.ai', { type: 'button' });
    const outcome = element('p', '');
    button.addEventListener('click', () => {
      opened = window.open(`${NEW}/moving/`, '_blank');
      outcome.textContent = opened ? 'Opening prontoview.ai in a new tab.' : 'Your browser did not open the new tab. Allow this page to open one, then press the button again.';
    });
    addEventListener('message', event => {
      if (event.origin !== NEW || !opened || event.source !== opened) return;
      if (event.data?.prontoview === 'ready') opened.postMessage({ prontoview: 'moving', drafts, kept, to }, NEW);
      if (event.data?.prontoview === 'kept') {
        localStorage.setItem(GONE, 'yes');
        say(element('p', 'Done. Your work is at prontoview.ai, in the tab that opened. You can close this one.'), link('Open prontoview.ai here', NEW + to));
      }
      if (event.data?.prontoview === 'refused') outcome.textContent = 'This browser had no room to keep it at the new address. Your work is still here.';
    });
    const list = element('ul', '');
    for (const draft of drafts) list.append(element('li', String(draft.title || 'Untitled')));
    say(element('p', drafts.length ? 'This browser keeps work you made at the old address:' : 'This browser keeps marks you made at the old address.'), ...(drafts.length ? [list] : []),
      element('p', 'A browser keeps work by address, so it has to be brought across once. It is copied inside this browser and sent nowhere. If you had signed in, sign in again there.'),
      button, outcome, link('Go to prontoview.ai without it', NEW + to));
  };

  // ---- at the new address
  const take = () => {
    if (!window.opener) {
      say(element('p', 'Work you made at the old address can be brought here.'), link('See what this browser keeps there', `${OLD}/moving/`), link('Go to the editor', `${NEW}/editor/`));
      return;
    }
    const from = window.opener;
    say(element('p', 'Bringing your work here.'));
    addEventListener('message', async event => {
      if (event.origin !== OLD || event.source !== from || event.data?.prontoview !== 'moving') return;
      try {
        await store(table => {
          for (const draft of event.data.drafts) {
            const there = table.getKey(draft.id);
            there.onsuccess = () => { if (there.result === undefined) table.put(draft); };
          }
        });
        for (const [key, value] of Object.entries(event.data.kept)) {
          if (key.startsWith('prontoview.') && !STAYS.includes(key) && localStorage.getItem(key) === null) localStorage.setItem(key, value);
        }
        localStorage.setItem(DONE, 'yes');
      } catch {
        from.postMessage({ prontoview: 'refused' }, OLD);
        say(element('p', 'This browser had no room to keep all of it here. Your work is still at the old address.'), link('Go to the editor', `${NEW}/editor/`));
        return;
      }
      from.postMessage({ prontoview: 'kept' }, OLD);
      window.opener = null;
      location.replace(NEW + (/^\/(editor|viewer)\/([?#]|$)/.test(event.data.to) ? event.data.to : '/editor/'));
    });
    from.postMessage({ prontoview: 'ready' }, OLD);
  };

  if (location.origin === NEW) take();
  else if (location.origin === OLD) give().catch(() => location.replace(`${NEW}/editor/`)); // a browser that keeps nothing holds no work
})();
