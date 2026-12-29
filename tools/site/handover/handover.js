// Served at the address the site had before change 092, where a browser still keeps what a visitor made there. The page at
// the site's second address that brings work across (moving/, R-22) opens this one out of sight and is given the drafts
// and the reader's own settings.
// They are given to a page of that one address and to no other, inside the browser. Nothing here is changed or deleted.
(() => {
  const NEW = 'https://prontoview.dromologue.ai';
  if (window.parent === window) return;
  const kept = {};
  try {
    for (const key of Object.keys(localStorage)) {
      // A key to somebody's account belongs to the address it was given to, so it stays here: the person signs in again.
      if (/^prontoview\./.test(key) && !['prontoview.account', 'prontoview.account.asked'].includes(key)) kept[key] = localStorage.getItem(key);
    }
  } catch { return; }
  const give = drafts => window.parent.postMessage({ prontoview: 'handover', drafts, kept }, NEW);
  const request = indexedDB.open('prontoview', 1);
  request.onupgradeneeded = () => request.result.createObjectStore('drafts', { keyPath: 'id' });
  request.onsuccess = () => {
    const all = request.result.transaction('drafts').objectStore('drafts').getAll();
    all.onsuccess = () => give(all.result);
  };
})();
