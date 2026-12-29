// What an address says about how a reader arrived (spec 005 V-65, spec 011 V-66 to V-68, change 100): the items a page
// named together, the page to go back to, and whether the view is shown small, inside a page of the host's own. Everything
// here comes from an address anybody can write, so it is checked before it is used and is only ever shown as text.

import type { Layer } from './api';

export const MOST_NAMED = 12;    // the most items marked together, as src/prontoview/diagram.py has it
const LONGEST_LABEL = 80, LONGEST_RETURN = 2000;

/** An item an address names: its label and layer, or `missing` where the source holds no such item. */
export interface Named { iri: string; label: string; layer?: Layer; missing?: boolean }

/** The items an address names, in order and once each, and how many more it named than are marked. */
export function named(items: string | undefined): { iris: string[]; more: number } {
  const all = [...new Set((items || '').split(/\s+/).filter(Boolean))];
  return { iris: all.slice(0, MOST_NAMED), more: Math.max(0, all.length - MOST_NAMED) };
}

/** Where a return link leads, as a whole address of this site, or null where it may not be followed. It must be relative.
 * It is resolved by the browser's own rules, and refused if it could be read as another site's: by a scheme, by two slashes
 * or a backslash at its start or once `..` is worked out, or by a slash, a backslash or a control character written in code
 * (%2F, %5C, %09), however many times over, which a server might undo and send the reader elsewhere. */
export function returnLink(href: string | undefined, here = location.href): string | null {
  if (!href || href.length > LONGEST_RETURN) return null;
  if (/[\u0000-\u0020\u007f-\u00a0\u2028\u2029\ufeff\\<>"'`]/.test(href)) return null;
  if (/^[^/?#]*:/.test(href) || href.startsWith('//')) return null;
  const path = href.split(/[?#]/)[0];
  if (/%(25)*(2f|5c|7f|[01][0-9a-f])/i.test(path)) return null;
  let to: URL, from: URL;
  try { from = new URL(here); to = new URL(href, from); } catch { return null; }
  if (!/^https?:$/.test(to.protocol) || to.origin !== from.origin || to.username || to.password || to.pathname.startsWith('//')) return null;
  return to.href;
}

/** The words of a return link: one short line of plain text, without the marks that can turn text round or hide it. */
export function returnLabel(label: string | undefined): string {
  const words = (label || '').replace(/[\p{Cc}\p{Zl}\p{Zp}\u00ad\u061c\u200b\u200e\u200f\u202a-\u202e\u2060\u2066-\u2069\ufeff]+/gu, ' ').replace(/\s+/g, ' ').trim();
  const letters = [...words];
  return letters.length > LONGEST_LABEL ? `${letters.slice(0, LONGEST_LABEL - 1).join('')}\u2026` : words;
}

export const framed = () => window !== window.parent;

/** Whether this page may be shown where it is. A server says who may frame a page in a header, which the browser keeps. A
 * published site is plain files, with nobody to send one, so where its publisher asked for a limit its page looks for
 * itself: with `none` it is shown in no frame, and with `same-origin` only if every page around it is of its own origin. */
export function mayBeShown(): boolean {
  const limit = document.querySelector<HTMLMetaElement>('meta[name="prontoview-framing"]')?.content;
  if (!framed() || !limit) return true;
  if (limit !== 'same-origin') return false;
  try {
    // Reading anything of a page of another origin throws, so a page that can be read and says the same origin is ours.
    for (let at: Window = window; at !== at.parent;) { at = at.parent; if (at.location.origin !== location.origin) return false; }
  } catch { return false; }
  return location.origin !== 'null';
}
