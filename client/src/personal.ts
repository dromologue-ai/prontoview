// A person's own marks on a source (change 053): a colour, tags and a note on any term, and how they like the source
// laid out, kept apart from the source so the ontology stays exactly as its authors wrote it. With a local server the
// marks are kept in a JSON file beside the source (clinic.ttl has clinic.prontoview.json); on a read-only or published
// view, and for a draft, they are kept in this browser in the same form, and can be downloaded as that same file.
// Every mark is shown as text: a colour is always said in words beside its swatch, and a note is never markup.

import { el, clear, short, announce } from './dom';

export interface Marks { label?: string; colour?: string; tags?: string[]; note?: string }
export type Pins = Record<string, [number, number]>;
export interface Layout { view?: string; perspective?: string; pinned?: Record<string, Pins> }
export interface Personal { file: string | null; writable: boolean; reason: string; elements: Record<string, Marks>; layout: Layout;
  absent: string[]; tags: { tag: string; count: number }[] }

const KEPT = 'prontoview.personal.v1:';
const COLOUR = /^#[0-9a-f]{6}$/;
const MAX_TAGS = 20, MAX_TAG = 40, MAX_NOTE = 4000;

function blank(): Personal { return { file: null, writable: false, reason: '', elements: {}, layout: {}, absent: [], tags: [] }; }

// The same checks the server makes, so a mark kept in the browser is one a file could hold.
export function cleanMarks(given: Marks): Marks {
  const colour = (given.colour || '').trim().toLowerCase();
  if (colour && !COLOUR.test(colour)) throw new Error('A colour is written as # and six hexadecimal digits, such as #2a6f97');
  const tags: string[] = [];
  for (const raw of given.tags || []) {
    const tag = raw.normalize('NFC').split(/\s+/).filter(Boolean).join(' ');
    if (/\p{Cc}/u.test(tag)) throw new Error('A tag may not hold control characters');
    if (tag.length > MAX_TAG) throw new Error(`A tag may be at most ${MAX_TAG} characters`);
    if (tag && !tags.some(t => t.toLowerCase() === tag.toLowerCase())) tags.push(tag);
  }
  if (tags.length > MAX_TAGS) throw new Error(`A term may carry at most ${MAX_TAGS} tags`);
  const note = (given.note || '').normalize('NFC').trim();
  if (note.length > MAX_NOTE) throw new Error(`A note may be at most ${MAX_NOTE} characters`);
  const out: Marks = {};
  if (given.label) out.label = given.label.slice(0, 200);
  if (colour) out.colour = colour;
  if (tags.length) out.tags = tags;
  if (note) out.note = note;
  return out;
}

function tagsOf(elements: Record<string, Marks>): { tag: string; count: number }[] {
  const counts = new Map<string, number>();
  for (const marks of Object.values(elements)) for (const tag of marks.tags || []) counts.set(tag, (counts.get(tag) || 0) + 1);
  return [...counts].map(([tag, count]) => ({ tag, count })).sort((a, b) => a.tag.localeCompare(b.tag, 'en-GB', { sensitivity: 'base' }));
}
const hasMarks = (m?: Marks) => !!m && !!(m.colour || m.tags?.length || m.note);

// Where the marks of the open source are kept, and the calls that read and keep them.
export class PersonalStore {
  source = '';
  data: Personal = blank();
  where: 'file' | 'browser' = 'browser';
  private token = '';
  private layoutTimer = 0;
  onChange: () => void = () => undefined;

  async open(source: string, token: string, server: boolean) {
    this.source = source; this.token = token; this.data = blank(); this.where = 'browser';
    let reason = '';
    if (server) {
      try {
        const response = await fetch(`api/personal?${new URLSearchParams({ source })}`, { credentials: 'same-origin' });
        const told = await response.json();
        if (response.ok && told.writable) { this.data = told as Personal; this.where = 'file'; return; }
        reason = told.reason || told.error || '';
      } catch { /* a page with no server keeps the marks in the browser */ }
    }
    this.data = this.fromBrowser();
    this.data.reason = reason;
  }

  private fromBrowser(): Personal {
    const kept = blank();
    try {
      const told = JSON.parse(localStorage.getItem(KEPT + this.source) || 'null');
      if (told && told.prontoview === 'personal' && typeof told.elements === 'object') {
        for (const [iri, marks] of Object.entries(told.elements as Record<string, Marks>)) {
          try { const clean = cleanMarks(marks); if (hasMarks(clean)) kept.elements[iri] = clean; } catch { /* one damaged mark drops only itself */ }
        }
        if (told.layout && typeof told.layout === 'object') kept.layout = told.layout;
      }
    } catch { /* nothing kept yet */ }
    kept.writable = true;
    kept.tags = tagsOf(kept.elements);
    return kept;
  }

  // The marks as the file beside the source would hold them, for keeping in the browser or downloading.
  asFile(): Record<string, unknown> {
    return { prontoview: 'personal', version: 1, source: this.source, elements: this.data.elements, layout: this.data.layout };
  }

  private keepInBrowser() {
    try { localStorage.setItem(KEPT + this.source, JSON.stringify(this.asFile())); }
    catch { throw new Error('This browser would not keep the annotations'); }
  }

  private async post(body: Record<string, unknown>): Promise<Record<string, unknown>> {
    const response = await fetch('api/personal', { method: 'POST', credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json', 'X-ProntoView-Token': this.token }, body: JSON.stringify({ source: this.source, ...body }) });
    const told = await response.json();
    if (!response.ok || !told.accepted) throw new Error(told.error || told.refusal || `The server answered ${response.status}`);
    return told;
  }

  marks(iri: string): Marks | undefined { return this.data.elements[iri]; }

  async mark(iri: string, given: Marks): Promise<Marks> {
    const clean = cleanMarks(given);
    if (this.where === 'file') {
      const told = await this.post({ iri, marks: clean });
      const kept = told.marks as Marks;
      if (hasMarks(kept)) this.data.elements[iri] = kept; else delete this.data.elements[iri];
    } else {
      if (hasMarks(clean)) this.data.elements[iri] = clean; else delete this.data.elements[iri];
      this.keepInBrowser();
    }
    this.data.tags = tagsOf(this.data.elements);
    this.onChange();
    return this.data.elements[iri] || {};
  }

  async forget(iri: string) {
    if (this.where === 'file') await this.post({ forget: iri });
    delete this.data.elements[iri];
    if (this.where === 'browser') this.keepInBrowser();
    this.data.absent = this.data.absent.filter(a => a !== iri);
    this.data.tags = tagsOf(this.data.elements);
    this.onChange();
  }

  pins(focus: string): Pins { return this.data.layout.pinned?.[focus] || {}; }

  // Kept a moment after the last move, so dragging a term writes the file once, not at every step.
  pin(focus: string, pins: Pins) {
    const pinned = { ...(this.data.layout.pinned || {}) };
    if (Object.keys(pins).length) pinned[focus] = pins; else delete pinned[focus];
    this.data.layout = { ...this.data.layout, pinned };
    if (!Object.keys(pinned).length) delete this.data.layout.pinned;
    this.keepLayout();
  }

  preferView(view: string) {
    if (this.data.layout.view === view) return;
    this.data.layout = { ...this.data.layout, view };
    this.keepLayout();
  }
  preferPerspective(perspective: string) {
    if (this.data.layout.perspective === perspective) return;
    this.data.layout = { ...this.data.layout, perspective };
    this.keepLayout();
  }

  private keepLayout() {
    window.clearTimeout(this.layoutTimer);
    this.layoutTimer = window.setTimeout(() => {
      if (this.where === 'file') void this.post({ layout: this.data.layout }).catch(error => announce(String(error.message || error)));
      else { try { this.keepInBrowser(); } catch (error) { announce(String((error as Error).message || error)); } }
    }, 500);
  }

  // Where the marks are kept, said in words.
  whereKept(): string {
    if (this.where === 'file') return `Your annotations are kept in ${this.data.file}, beside the source and never in it.`;
    return `Your annotations are kept in this browser only${this.data.reason ? ` (${this.data.reason.replace(/\.$/, '')})` : ''}. Download them to keep them as a file beside the source.`;
  }
}

// What a term's marks say, in words: the colour by its value, the tags by name, the note as text.
export function marksLine(marks: Marks | undefined): HTMLElement | null {
  if (!hasMarks(marks)) return null;
  const parts: Node[] = [];
  const add = (node: Node) => { if (parts.length) parts.push(document.createTextNode(' ')); parts.push(node); };
  if (marks!.colour) {
    const swatch = el('span', { class: 'swatch', 'aria-hidden': 'true' });
    swatch.style.background = marks!.colour;
    parts.push(swatch);
    parts.push(el('span', {}, `Your colour ${marks!.colour}.`));
  }
  if (marks!.tags?.length) add(el('span', {}, `Your tags: ${marks!.tags.join(', ')}.`));
  if (marks!.note) add(el('span', { class: 'mark-note' }, `Your note: ${marks!.note}`));
  return el('div', { class: 'marks', role: 'note', 'aria-label': 'Your annotations' }, ...parts);
}

// The words a term's marks add to its entry in a text twin, so nothing depends on seeing the colour.
export function marksWords(marks: Marks | undefined): string {
  if (!hasMarks(marks) || !(marks!.colour || marks!.tags?.length)) return '';
  const said = [marks!.colour ? `your colour ${marks!.colour}` : '', marks!.tags?.length ? `your tags: ${marks!.tags.join(', ')}` : ''];
  return ` (${said.filter(Boolean).join('; ')})`;
}

// The form in the detail panel that sets a term's colour, tags and note.
export function marksForm(store: PersonalStore, iri: string, label: string, after: () => void): HTMLElement {
  const marks = store.marks(iri) || {};
  const useColour = el('input', { type: 'checkbox', name: 'use-colour' }) as HTMLInputElement;
  useColour.checked = !!marks.colour;
  const colour = el('input', { type: 'color', name: 'colour', value: marks.colour || '#2a6f97', 'aria-label': 'Your colour' }) as HTMLInputElement;
  colour.addEventListener('input', () => { useColour.checked = true; });
  const tags = el('input', { type: 'text', name: 'tags', value: (marks.tags || []).join(', '), autocomplete: 'off',
                             'aria-describedby': 'tags-hint' }) as HTMLInputElement;
  const note = el('textarea', { name: 'note', rows: 3, maxlength: MAX_NOTE }) as HTMLTextAreaElement;
  note.value = marks.note || '';
  const said = el('p', { class: 'note', role: 'status' }, store.whereKept());
  const form = el('form', { class: 'operation personal-form', 'aria-label': 'Your colour, tags and note' },
    el('label', {}, useColour, ' Use a colour '), colour,
    el('label', {}, 'Tags ', tags), el('p', { id: 'tags-hint', class: 'note' }, 'Separate tags with commas.'),
    el('label', {}, 'Note ', note),
    el('button', { type: 'submit' }, 'Keep my annotations'), said);
  form.addEventListener('submit', async event => {
    event.preventDefault();
    try {
      await store.mark(iri, { label, colour: useColour.checked ? colour.value : '', tags: tags.value.split(','), note: note.value });
      said.textContent = store.whereKept();
      announce('Your annotations are kept');
      after();
    } catch (error) { said.textContent = String((error as Error).message || error); }
  });
  const box = el('details', { class: 'personalise' }, el('summary', {}, 'Your colour, tags and note'), form);
  if (!store.data.writable) { form.querySelectorAll('input, textarea, button').forEach(n => n.setAttribute('disabled', '')); said.textContent = store.data.reason; }
  return box;
}

// The tags used in the source, each opening the terms that carry it, and the marks on terms no longer in the source.
export function tagsPanel(store: PersonalStore, open: (iri: string) => void, host: HTMLElement) {
  clear(host);
  const { tags, elements, absent } = store.data;
  if (!tags.length && !absent.length) { host.hidden = true; return; }
  host.hidden = false;
  host.append(el('h2', {}, 'Your tags'));
  const shown = el('ul', { class: 'tagged' });
  const list = el('ul', { class: 'your-tags' }, ...tags.map(({ tag, count }) => {
    const button = el('button', { type: 'button', class: 'tag', 'aria-pressed': 'false' }, `${tag} (${count})`);
    button.addEventListener('click', () => {
      const on = button.getAttribute('aria-pressed') !== 'true';
      list.querySelectorAll('button.tag').forEach(b => b.setAttribute('aria-pressed', 'false'));
      button.setAttribute('aria-pressed', String(on));
      clear(shown);
      if (!on) return;
      for (const [iri, marks] of Object.entries(elements).filter(([, m]) => (m.tags || []).includes(tag))) {
        const go = el('button', { type: 'button', class: 'link', title: iri }, marks.label || short(iri));
        if (absent.includes(iri)) go.setAttribute('disabled', ''); else go.addEventListener('click', () => open(iri));
        shown.append(el('li', {}, go));
      }
    });
    return el('li', {}, button);
  }));
  host.append(list, shown);
  if (absent.length) {
    host.append(el('h3', {}, 'Annotations on terms no longer in the source'));
    host.append(el('ul', { class: 'absent' }, ...absent.map(iri => {
      const forget = el('button', { type: 'button', class: 'remove' }, 'Forget');
      forget.setAttribute('aria-label', `Forget your annotations on ${elements[iri]?.label || short(iri)}`);
      forget.addEventListener('click', () => void store.forget(iri).then(() => tagsPanel(store, open, host)));
      return el('li', {}, `${elements[iri]?.label || short(iri)} `, forget);
    })));
  }
}

// The marks as a file, the same one the local server keeps beside the source.
export function download(store: PersonalStore) {
  const name = (store.data.file || `${store.source.replace(/\.[^.]+$/, '').replace(/[^\p{L}\p{N}._-]+/gu, '-') || 'source'}.prontoview.json`);
  const blob = new Blob([JSON.stringify(store.asFile(), null, 1) + '\n'], { type: 'application/json' });
  const link = el('a', { href: URL.createObjectURL(blob), download: name });
  document.body.append(link); link.click(); link.remove();
  window.setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
