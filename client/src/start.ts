// The editor's start page (V-57, change 089): make an ontology, open a file by choosing or dropping it, carry on with one
// kept in this browser, or take an example. The page shows it where its host asks for one (the prontoview-start meta).
import type { SourceInfo } from './api';
import { el, plural } from './dom';

export interface StartActions {
  create: () => HTMLElement[]; choose: () => void; show: (source: string) => void; copy: (source: string) => void; lasting: boolean;
  saved: (mine: HTMLElement | null) => HTMLElement[]; saves: boolean;
}
const KIND: Record<string, string> = { ontology: 'Ontology', vocabulary: 'Vocabulary', taxonomy: 'Taxonomy', data: 'Data' };

export function startPage(sources: SourceInfo[], actions: StartActions, creating = false): HTMLElement[] {
  const form = el('section', { class: 'start-create', 'aria-label': 'Create new', hidden: true });
  const create = el('button', { type: 'button', class: 'action', 'data-start': 'create', 'aria-expanded': 'false' }, 'Create new');
  const open = el('button', { type: 'button', class: 'secondary', 'data-start': 'open' }, 'Open a file');
  const toggle = (on: boolean) => {
    form.hidden = !on;
    create.setAttribute('aria-expanded', String(on));
    form.replaceChildren(...(on ? [el('h2', {}, 'What are you making?'), ...actions.create()] : []));
    if (on) form.querySelector<HTMLElement>('.card')?.focus();
  };
  create.addEventListener('click', () => toggle(!!form.hidden));
  open.addEventListener('click', actions.choose);
  const row = (source: SourceInfo, ...buttons: HTMLElement[]) => el('li', { 'data-source': source.name },
    el('div', {}, el('strong', {}, source.title || source.name),
      el('span', { class: 'note' }, `${KIND[source.kind || 'ontology'] || 'Ontology'}, ${plural(source.terms, 'term')}`)), el('div', { class: 'start-row-buttons' }, ...buttons));
  const button = (words: string, name: string, act: () => void, what: string) => {
    const made = el('button', { type: 'button', class: 'secondary', 'aria-label': `${words}: ${name}`, 'data-start': what }, words);
    made.addEventListener('click', act);
    return made;
  };
  const mine = sources.filter(s => s.draft).reverse(), examples = sources.filter(s => !s.draft);
  if (creating) toggle(true);
  const work = mine.length ? el('section', { class: 'start-mine', 'aria-label': 'Your work' }, el('h2', {}, actions.saves ? 'Your work in this browser' : 'Your work'),
    el('ul', { class: 'start-list' }, ...mine.map(s => row(s, button('Carry on', s.title || s.name, () => actions.show(s.name), 'mine'))))) : null;
  return [
    el('h1', { tabindex: '-1' }, 'Create, open or carry on'),
    el('div', { class: 'start-drop' }, el('div', { class: 'start-buttons' }, create, open),
      el('p', {}, 'Or drop a file anywhere on this page: an ontology or a graph in Turtle, TriG, RDF/XML (.owl), JSON-LD, N-Triples or N-Quads.')),
    el('p', { class: 'start-said', role: 'alert' }),
    form,
    ...actions.saved(work), ...(work ? [work] : []),
    ...(examples.length ? [el('section', { class: 'start-examples', 'aria-label': 'Examples' }, el('h2', {}, 'Examples'),
      el('ul', { class: 'start-list' }, ...examples.map(s => row(s, button('View', s.title || s.name, () => actions.show(s.name), 'example'),
        button('Edit a copy', s.title || s.name, () => actions.copy(s.name), 'copy')))))] : []),
    el('p', { class: 'note' }, actions.lasting
      ? actions.saves ? 'What you make is kept in this browser. If you sign in and save it, a copy is stored in your account until you delete it. You can download it at any time.'
        : 'What you make is kept in this browser and sent nowhere. Download it to keep it safe or to use it elsewhere.'
      : 'This browser does not keep what you make: download it before you close the page.')];
}
