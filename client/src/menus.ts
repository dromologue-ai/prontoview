// The menus of the bar (change 093): a button that opens a panel over the page, one at a time. A panel closes by its button,
// by Escape, which returns to the button, or by a press anywhere else, so nothing it holds takes room from the view.
import { el } from './dom';

export interface Menu { holder: HTMLElement; button: HTMLButtonElement; panel: HTMLElement; open: (open: boolean, refocus?: boolean) => void }
const menus: Menu[] = [];

/** `name` says which menu it is, in the page (`data-menu`); `focus` moves to the panel's first control when it opens. */
export function menu(name: string, button: HTMLButtonElement, panel: HTMLElement, focus = false): Menu {
  button.dataset.menu = name;
  button.setAttribute('aria-expanded', 'false');
  button.setAttribute('aria-controls', panel.id);
  panel.hidden = true;
  const made: Menu = { holder: el('div', { class: `drop drop-${name}` }, button, panel), button, panel, open: (open, refocus = false) => {
    if (open) for (const other of menus) if (other !== made) other.open(false);
    panel.hidden = !open;
    button.setAttribute('aria-expanded', String(open));
    if (open && focus) panel.querySelector<HTMLButtonElement>('button:not([hidden])')?.focus();
    else if (!open && refocus) button.focus();
  } };
  button.addEventListener('click', () => made.open(!!panel.hidden));
  menus.push(made);
  return made;
}
document.addEventListener('keydown', event => {
  const open = menus.find(m => !m.panel.hidden);
  if (event.key === 'Escape' && open) { event.preventDefault(); open.open(false, true); }
});
// A control that its own press took off the page, such as an accepted proposal, was still inside the panel.
document.addEventListener('click', event => {
  const target = event.target;
  if (target instanceof Node && target.isConnected) for (const m of menus) if (!m.panel.hidden && !m.holder.contains(target)) m.open(false);
});
