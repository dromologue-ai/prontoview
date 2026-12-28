// The front page's Open a file and drop zone (R-19, change 089). A file chosen or dropped here is left in this browser for
// the editor, which opens it: nothing is sent anywhere. Without this script the same buttons are links to the editor.
(() => {
  const EDITOR = 'editor/';
  const zone = document.querySelector('[data-drop]'), link = document.querySelector('[data-open]'), said = document.querySelector('[data-said]');
  if (!zone || !link || !window.indexedDB) return;
  const leave = file => new Promise((resolve, reject) => {
    const request = indexedDB.open('prontoview-handover', 1);
    request.onupgradeneeded = () => request.result.createObjectStore('files');
    request.onerror = request.onblocked = () => reject(request.error);
    request.onsuccess = () => {
      const work = request.result.transaction('files', 'readwrite');
      work.objectStore('files').put(file, 'file');
      work.oncomplete = () => { request.result.close(); resolve(); };
      work.onerror = work.onabort = () => reject(work.error);
    };
  });
  const open = async file => {
    if (!file) return;
    said.textContent = `Opening ${file.name}`;
    try { await leave(file); location.href = `${EDITOR}#open`; }
    catch { said.textContent = 'This browser would not pass the file on. Open the editor and choose the file there.'; }
  };
  const picker = document.createElement('input');
  picker.type = 'file';
  picker.hidden = true;
  picker.setAttribute('aria-label', 'Choose a file to open');
  picker.addEventListener('change', () => { const file = picker.files[0]; picker.value = ''; void open(file); });
  link.after(picker);
  link.addEventListener('click', event => { event.preventDefault(); picker.click(); });
  zone.hidden = false;
  const carries = event => event.dataTransfer && event.dataTransfer.types.includes('Files');
  addEventListener('dragover', event => { if (carries(event)) { event.preventDefault(); zone.classList.add('over'); } });
  addEventListener('dragleave', event => { if (!event.relatedTarget) zone.classList.remove('over'); });
  addEventListener('drop', event => {
    zone.classList.remove('over');
    if (!carries(event)) return;
    event.preventDefault();
    void open(event.dataTransfer.files[0]);
  });
})();
