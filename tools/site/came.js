// The way to work made at the site's old addresses (R-22, change 099), on the editor's start page, until it was brought.
(() => {
  if (location.origin !== 'https://prontoview.ai') return;
  try { if (localStorage.getItem('prontoview.moved')) return; } catch { return; }
  const pane = document.getElementById('app') || document.body;
  const show = () => {
    const start = document.querySelector('.start-pane');
    if (!start || !start.firstChild || start.querySelector('[data-came]')) return;
    const words = document.createElement('p'), link = document.createElement('a');
    words.className = 'note'; words.dataset.came = '';
    link.href = 'https://prontoview.dromologue.ai/moving/'; link.textContent = 'Bring that work here';
    words.append('Did you work at prontoview.dromologue.ai or dromologue.ai/prontoview before? ', link, '.');
    start.append(words);
  };
  new MutationObserver(show).observe(pane, { childList: true, subtree: true });
  show();
})();
