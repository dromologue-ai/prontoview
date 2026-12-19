// The page's theme (change 069, spec 005 P-10). The stylesheet follows the device's light or dark setting by itself; a
// person who wants the other may choose Light or Dark in the actions menu, and the choice is kept in this browser alone,
// never on the server or beside a source. Device forgets the choice and hands the theme back to the machine. A kept
// value the page did not write is ignored.

import { el } from './dom';

export type Theme = 'device' | 'light' | 'dark';
const KEPT = 'prontoview.theme.v1';
const NAMES: [Theme, string][] = [['device', 'Device'], ['light', 'Light'], ['dark', 'Dark']];

export function keptTheme(): Theme {
  try {
    const kept = localStorage.getItem(KEPT);
    return kept === 'light' || kept === 'dark' ? kept : 'device';
  } catch { return 'device'; }
}

// Whether the page is dark now, as chosen or as the device asks. The picture and the map are drawn on a canvas, which
// the stylesheet cannot reach, so they ask this and draw again when the theme changes.
export function isDark(): boolean {
  const chosen = document.documentElement.dataset.theme;
  if (chosen === 'light' || chosen === 'dark') return chosen === 'dark';
  return typeof matchMedia === 'function' && matchMedia('(prefers-color-scheme: dark)').matches;
}

export const THEME_CHANGED = 'prontoview:theme';
function told() { document.dispatchEvent(new Event(THEME_CHANGED)); }

export function applyTheme(theme: Theme) {
  if (theme === 'device') delete document.documentElement.dataset.theme;
  else document.documentElement.dataset.theme = theme;
  told();
}

function keep(theme: Theme) {
  try {
    if (theme === 'device') localStorage.removeItem(KEPT);
    else localStorage.setItem(KEPT, theme);
  } catch { /* storage refused: the choice lasts for this visit */ }
}

// Three buttons in a labelled group, the chosen one pressed. Each is a native button, so the keyboard reaches it.
export function themeChoice(): HTMLElement {
  const buttons = NAMES.map(([theme, name]) =>
    el('button', { type: 'button', class: 'toggle', 'data-theme': theme, 'aria-pressed': 'false' }, name));
  const show = (theme: Theme) => buttons.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.theme === theme)));
  for (const button of buttons) {
    button.addEventListener('click', () => {
      const theme = button.dataset.theme as Theme;
      applyTheme(theme); keep(theme); show(theme);
    });
  }
  show(keptTheme());
  return el('div', { class: 'themes', role: 'group', 'aria-label': 'Theme' },
    el('span', { class: 'themes-label', 'aria-hidden': 'true' }, 'Theme'), ...buttons);
}

applyTheme(keptTheme());
if (typeof matchMedia === 'function') matchMedia('(prefers-color-scheme: dark)').addEventListener('change', told);
