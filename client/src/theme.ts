// The page's theme (change 069, spec 005 P-10). The stylesheet follows the device's light or dark setting by itself; a
// person who wants the other may choose Light or Dark in the actions menu, and the choice is kept in this browser alone,
// never on the server or beside a source. Device forgets the choice and hands the theme back to the machine. A kept
// value the page did not write is ignored.
// A host may give the page its own colours (change 103, spec 011 V-69 to V-71), in one scheme. They stand in place of the
// device's theme; a person who chooses the other theme, or high contrast, has ProntoView's own colours for it.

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

interface Look { scheme: 'light' | 'dark'; tokens: Record<string, string> }
let look: Look | null = null, plain = false, theme: Theme = 'device';
const worn = new Set<string>();

// Take what the host says of its look. Only a colour is ever taken as one, whatever the answer holds.
export function takeLook(told: unknown) {
  const { scheme, tokens } = (told || {}) as Partial<Look>;
  if (scheme !== 'light' && scheme !== 'dark') return;
  const colours = Object.entries(tokens || {}).filter(([name, value]) => /^[a-z0-9-]+$/.test(name) && /^#[0-9a-f]{6}([0-9a-f]{2})?$/.test(String(value)));
  const next = { scheme, tokens: Object.fromEntries(colours) };
  if (JSON.stringify(next) === JSON.stringify(look)) return;
  look = next;
  applyTheme(theme);
}
// High contrast is ProntoView's own, so a host's colours are put aside while it is on.
export function highContrast(on: boolean) { plain = on; applyTheme(theme); }

// A colour of the host's look as the canvases take it, or null where its look is not worn.
export function lookColour(name: string): [number, number, number] | null {
  const value = worn.has(name) && look ? look.tokens[name] : '';
  return value ? [1, 3, 5].map(i => parseInt(value.slice(i, i + 2), 16) / 255) as [number, number, number] : null;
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

const choices: HTMLButtonElement[] = [];
export function applyTheme(next: Theme) {
  theme = next;
  const page = document.documentElement, scheme = theme === 'device' ? look?.scheme : theme;
  if (scheme) page.dataset.theme = scheme; else delete page.dataset.theme;
  for (const name of worn) page.style.removeProperty(`--${name}`);
  worn.clear();
  if (look && scheme === look.scheme && !plain) for (const [name, value] of Object.entries(look.tokens)) { page.style.setProperty(`--${name}`, value); worn.add(name); }
  // With a host's look, what is followed until a person chooses is the site, and no longer the device.
  for (const button of choices) if (button.dataset.theme === 'device') button.textContent = look ? 'Site' : 'Device';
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
  choices.push(...buttons);
  applyTheme(theme);
  return el('div', { class: 'themes', role: 'group', 'aria-label': 'Theme' },
    el('span', { class: 'themes-label', 'aria-hidden': 'true' }, 'Theme'), ...buttons);
}

theme = keptTheme();
const written = document.querySelector<HTMLMetaElement>('meta[name="prontoview-look"]')?.content;
if (written) { try { takeLook(JSON.parse(written)); } catch { /* not a look: the page keeps its own colours */ } }
applyTheme(theme);
if (typeof matchMedia === 'function') matchMedia('(prefers-color-scheme: dark)').addEventListener('change', told);
