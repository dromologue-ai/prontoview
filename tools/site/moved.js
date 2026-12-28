// The site moved to an address of its own (R-21, change 092), and a browser keeps what a visitor made under the address it
// was made at. On the first visit here, the editor asks the old address's handover page for the drafts and settings kept
// there and keeps a copy here, inside the browser; nothing is sent anywhere. What is already here is never written over.
// It is done once, and tried again on the next visit if the old address did not answer or the browser had no room.
(() => {
  const OLD = 'https://dromologue.ai', DONE = 'prontoview.moved';
  if (location.origin !== 'https://prontoview.dromologue.ai') return;
  // Coming back from signing in, the page has that to finish first; the next visit does this.
  if (new URLSearchParams(location.search).has('state')) return;
  try { if (localStorage.getItem(DONE)) return; } catch { return; }

  const keep = drafts => new Promise((resolve, reject) => {
    const request = indexedDB.open('prontoview', 1);
    request.onupgradeneeded = () => request.result.createObjectStore('drafts', { keyPath: 'id' });
    request.onerror = request.onblocked = () => reject(request.error);
    request.onsuccess = () => {
      let brought = 0;
      const work = request.result.transaction('drafts', 'readwrite'), table = work.objectStore('drafts');
      for (const draft of drafts) {
        const there = table.getKey(draft.id);
        there.onsuccess = () => { if (there.result === undefined) { table.put(draft); brought += 1; } };
      }
      work.oncomplete = () => { request.result.close(); resolve(brought); };
      work.onabort = () => { request.result.close(); reject(work.error); };
    };
  });

  const frame = document.createElement('iframe');
  frame.hidden = true;
  frame.title = 'What this browser kept at the old address';
  frame.src = `${OLD}/prontoview/handover/`;
  addEventListener('message', async event => {
    if (event.origin !== OLD || event.source !== frame.contentWindow || event.data?.prontoview !== 'handover') return;
    frame.remove();
    try {
      let brought = await keep(event.data.drafts);
      for (const [key, value] of Object.entries(event.data.kept)) {
        if (localStorage.getItem(key) !== null) continue;
        localStorage.setItem(key, value);
        brought += 1;
      }
      localStorage.setItem(DONE, 'yes');
      if (brought) location.reload();
    } catch { /* this browser would not keep them: they are still at the old address, and the next visit tries again */ }
  });
  document.body.append(frame);
})();
