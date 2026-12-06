// ProntoView's page: search, the tree, the focus view with its text twin, and the detail panel with Pronto's edit forms.

import { api, change, edit, useSource, Brief, Part, Statement, Triple, Detail, Focus, Group, Member, Inputs, Operation, Range, SessionInfo } from './api';
import { el, clear, short, plural, announce } from './dom';
import { RingNode, RingView, spread } from './ring';
import { MapView, Tile } from './map';

interface Drill { side: 'left' | 'right'; group: Group; direction: 'in' | 'out'; start: number; end: number; depth: number;
                  label: string; parent?: Drill }

const state: { session?: SessionInfo; focus?: Focus; drill?: Drill; history: { iri: string; label: string }[]; operations: Operation[]; editable: boolean;
               token: string; notice: string } = { history: [], operations: [], editable: false, token: '', notice: '' };

const main = document.getElementById('app')!;
const searchBox = el('input', { id: 'search', type: 'search', role: 'combobox', 'aria-expanded': 'false', 'aria-controls': 'results',
                                'aria-autocomplete': 'list', placeholder: 'Search labels, synonyms and identifiers', autocomplete: 'off' });
const results = el('ul', { id: 'results', role: 'listbox', 'aria-label': 'Search results', hidden: true });
const sourcePicker = el('select', { id: 'source', 'aria-label': 'Source' });
const status = el('p', { class: 'status' });
const crumbs = el('nav', { class: 'crumbs', 'aria-label': 'History' });
const tree = el('ul', { id: 'tree', role: 'tree', 'aria-label': 'Hierarchy' });
const picture = el('div', { id: 'picture', class: 'picture' });
const twin = el('div', { id: 'twin', class: 'twin', role: 'region', 'aria-label': 'Focus view as text' });
const detail = el('aside', { id: 'detail', class: 'detail', 'aria-label': 'Detail', tabindex: '-1' });
const viewToggle = el('button', { type: 'button', class: 'toggle', 'aria-pressed': 'false' }, 'Show as text');
const contrastToggle = el('button', { type: 'button', class: 'toggle', 'aria-pressed': 'false' }, 'High contrast');
const mapToggle = el('button', { type: 'button', class: 'toggle', 'aria-pressed': 'false' }, 'Map');
const mapPane = el('div', { id: 'map', class: 'map' });
const mapTwin = el('div', { id: 'map-twin', class: 'twin', role: 'region', 'aria-label': 'Map as text' });
const mapCrumbs = el('nav', { class: 'crumbs map-crumbs', 'aria-label': 'Map levels' });

main.append(
  el('header', { class: 'bar' },
    el('h1', {}, 'ProntoView'), sourcePicker,
    el('div', { class: 'search' }, el('label', { for: 'search', class: 'visually-hidden' }, 'Search'), searchBox, results),
    mapToggle, viewToggle, contrastToggle, status),
  el('div', { class: 'layout' },
    el('nav', { class: 'tree-pane', 'aria-label': 'Hierarchy' }, el('h2', {}, 'Hierarchy'), tree),
    el('main', { class: 'focus-pane' }, crumbs, picture, twin, mapCrumbs, mapPane, mapTwin),
    detail),
  el('div', { id: 'announce', class: 'visually-hidden', 'aria-live': 'polite' }));

const ring = new RingView(picture);
const mapPath: Tile[] = [];
const map = new MapView(mapPane, mapTwin, tile => { mapPath.push(tile); void showMap(); },
                        tile => { setMap(false); void focusOn(tile.iri); });
(window as unknown as { prontoviewMap: MapView }).prontoviewMap = map;

function setMap(on: boolean) {
  mapToggle.setAttribute('aria-pressed', String(on));
  document.body.classList.toggle('map-view', on);
  if (on) void showMap(); else ring.draw();
}
mapToggle.addEventListener('click', () => setMap(mapToggle.getAttribute('aria-pressed') !== 'true'));

async function showMap() {
  const level = mapPath[mapPath.length - 1];
  const shown = await api.map(level?.iri);
  map.show(shown.items);
  clear(mapCrumbs);
  const top = el('button', { type: 'button', class: 'crumb' }, 'Whole source');
  top.addEventListener('click', () => { mapPath.length = 0; void showMap(); });
  mapCrumbs.append(top);
  mapPath.forEach((tile, index) => {
    const crumb = el('button', { type: 'button', class: 'crumb' }, tile.label);
    crumb.addEventListener('click', () => { mapPath.length = index + 1; void showMap(); });
    mapCrumbs.append(crumb);
  });
  if (level) {
    const focus = el('button', { type: 'button', class: 'crumb focus-here' }, `Focus on ${level.label}`);
    focus.addEventListener('click', () => { setMap(false); void focusOn(level.iri); });
    mapCrumbs.append(focus);
  }
  const hidden = shown.total - shown.shown;
  const outside = shown.outside.reduce((sum, o) => sum + o.count, 0);
  announce(`Map: ${plural(shown.shown, 'cluster')}${hidden > 0 ? `, ${hidden.toLocaleString('en-GB')} smaller ones not drawn` : ''}` +
           `${outside ? `, ${outside.toLocaleString('en-GB')} terms outside any hierarchy` : ''}`);
}

viewToggle.addEventListener('click', () => {
  const text = viewToggle.getAttribute('aria-pressed') !== 'true';
  viewToggle.setAttribute('aria-pressed', String(text));
  viewToggle.textContent = text ? 'Show as picture' : 'Show as text';
  document.body.classList.toggle('text-view', text);
  if (!text) ring.draw();
});
contrastToggle.addEventListener('click', () => {
  const on = contrastToggle.getAttribute('aria-pressed') !== 'true';
  contrastToggle.setAttribute('aria-pressed', String(on));
  document.body.classList.toggle('high-contrast', on);
});

// Search: a combobox whose list is navigated with the arrow keys.
let searchTimer = 0, active = -1;
searchBox.addEventListener('input', () => {
  window.clearTimeout(searchTimer);
  searchTimer = window.setTimeout(async () => {
    const query = searchBox.value.trim();
    if (!query) { hideResults(); return; }
    const found = await api.search(query);
    if (searchBox.value.trim() !== query) return;
    clear(results); active = -1;
    found.results.forEach((item, index) => {
      const option = el('li', { role: 'option', id: `result-${index}`, 'aria-selected': 'false' },
        el('span', { class: 'result-label' }, item.label), el('span', { class: 'result-kind' }, item.kind ? short(item.kind) : ''));
      option.addEventListener('mousedown', event => { event.preventDefault(); choose(item); });
      results.append(option);
    });
    results.hidden = found.results.length === 0;
    searchBox.setAttribute('aria-expanded', String(!results.hidden));
    announce(found.results.length ? plural(found.results.length, 'result') : 'No results');
    (results as HTMLElement & { items?: Brief[] }).items = found.results;
  }, 120);
});
searchBox.addEventListener('keydown', event => {
  const items = (results as HTMLElement & { items?: Brief[] }).items || [];
  if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
    event.preventDefault();
    if (!items.length) return;
    active = (active + (event.key === 'ArrowDown' ? 1 : items.length - 1)) % items.length;
    [...results.children].forEach((child, index) => child.setAttribute('aria-selected', String(index === active)));
    searchBox.setAttribute('aria-activedescendant', `result-${active}`);
  } else if (event.key === 'Enter' && items.length) {
    event.preventDefault(); choose(items[Math.max(active, 0)]);
  } else if (event.key === 'Escape') hideResults();
});
function hideResults() { results.hidden = true; searchBox.setAttribute('aria-expanded', 'false'); searchBox.removeAttribute('aria-activedescendant'); }
function choose(item: Brief) { hideResults(); searchBox.value = ''; void focusOn(item.iri); }

// The tree: lazy, a page at a time, navigated with the arrow keys.
function treeItem(item: Brief & { other_parents?: number }, level: number): HTMLLIElement {
  const label = el('span', { class: 'tree-label' }, item.label);
  const count = item.children ? el('span', { class: 'tree-count' }, ` ${item.children.toLocaleString('en-GB')}`) : null;
  const also = item.other_parents ? el('span', { class: 'tree-also', title: 'Also under other parents' }, ` (+${item.other_parents})`) : null;
  const node = el('li', { role: 'treeitem', tabindex: '-1', 'aria-level': level, 'data-iri': item.iri,
                          ...(item.children ? { 'aria-expanded': 'false' } : {}) }, label, count, also);
  node.addEventListener('click', event => { event.stopPropagation(); void focusOn(item.iri); if (item.children) void toggle(node, item, level); });
  return node;
}
async function toggle(node: HTMLLIElement, item: Brief, level: number, offset = 0) {
  if (node.getAttribute('aria-expanded') === 'true' && offset === 0) {
    node.setAttribute('aria-expanded', 'false'); node.querySelector(':scope > ul')?.remove(); return;
  }
  node.setAttribute('aria-expanded', 'true');
  let group = node.querySelector(':scope > ul') as HTMLUListElement | null;
  if (!group) { group = el('ul', { role: 'group' }); node.append(group); }
  const page = await api.children(item.iri, offset);
  group.querySelector(':scope > .tree-more')?.remove();
  for (const child of page.items) group.append(treeItem(child, level + 1));
  const shown = offset + page.items.length;
  if (shown < page.total) {
    const more = el('li', { role: 'treeitem', tabindex: '-1', class: 'tree-more', 'aria-level': level + 1 },
                    `Show more (${(page.total - shown).toLocaleString('en-GB')} left)`);
    more.addEventListener('click', event => { event.stopPropagation(); void toggle(node, item, level, shown); });
    group.append(more);
  }
}
tree.addEventListener('keydown', event => {
  const items = [...tree.querySelectorAll<HTMLElement>('[role="treeitem"]')];
  const current = document.activeElement as HTMLElement;
  const index = items.indexOf(current);
  const move = (to: number) => { const next = items[Math.max(0, Math.min(items.length - 1, to))]; next?.focus(); };
  if (event.key === 'ArrowDown') move(index + 1);
  else if (event.key === 'ArrowUp') move(index - 1);
  else if (event.key === 'ArrowRight' && current.getAttribute('aria-expanded') === 'false') current.click();
  else if (event.key === 'ArrowLeft' && current.getAttribute('aria-expanded') === 'true') current.click();
  else if (event.key === 'Enter' || event.key === ' ') current.click();
  else return;
  event.preventDefault();
});
async function loadTree() {
  clear(tree);
  const tops = await api.roots();
  tops.items.forEach((item, i) => { const node = treeItem(item, 1); if (i === 0) node.tabIndex = 0; tree.append(node); });
  if (!tops.items.length) tree.append(el('li', { role: 'none', class: 'empty' }, 'This source has no hierarchy.'));
}

// The focus view and its text twin, built from one list of nodes.
async function focusOn(iri: string, remember = true) {
  try {
    const [shown, term] = await Promise.all([api.focus(iri), api.term(iri)]);
    state.focus = shown; state.drill = undefined;
    if (remember && state.history[state.history.length - 1]?.iri !== iri) state.history.push({ iri, label: shown.focus.label });
    render();
    showDetail(term);
    announce(`Focus: ${shown.focus.label}`);
  } catch (error) {
    status.textContent = (error as Error).message;
  }
}

function render() {
  const shown = state.focus!;
  const nodes: RingNode[] = [{ key: 'focus', label: shown.focus.label, detail: shown.focus.iri, x: 0, y: 0, side: 'centre', kind: 'focus',
                               activate: () => detail.focus() }];
  const parents = shown.parents.slice(0, 10);
  parents.forEach((p, i) => { const [x, y] = spread(parents.length, i, 'up');
    nodes.push({ key: 'up' + i, label: p.label, detail: p.iri, x, y, side: 'up', kind: 'term', activate: () => void focusOn(p.iri) }); });
  const kids = shown.children.items;
  const downCount = kids.length + (shown.children.total > kids.length ? 1 : 0);
  kids.forEach((c, i) => { const [x, y] = spread(downCount, i, 'down');
    nodes.push({ key: 'down' + i, label: c.label, detail: c.iri, x, y, side: 'down', kind: 'term', activate: () => void focusOn(c.iri) }); });
  if (shown.children.total > kids.length) {
    const [x, y] = spread(downCount, kids.length, 'down');
    nodes.push({ key: 'down-more', label: `${(shown.children.total - kids.length).toLocaleString('en-GB')} more ${shown.children.total - kids.length === 1 ? 'child' : 'children'}`,
                 detail: 'Open them in the hierarchy', x, y, side: 'down', kind: 'more', activate: () => revealInTree(shown.focus.iri) });
  }
  for (const [side, direction, groups] of [['right', 'out', shown.out], ['left', 'in', shown.in]] as const) {
    const drill = state.drill?.side === side ? state.drill : undefined;
    // Hierarchy relations are already shown as parents above and children below.
    const entries = drill ? drillEntries(drill) : groups.filter(g => !g.hierarchy).map(g => groupEntry(g, side, direction));
    entries.forEach((entry, i) => { const [x, y] = spread(entries.length, i, side); nodes.push({ ...entry, x, y, side }); });
  }
  ring.show(nodes);
  renderTwin(nodes);
  renderCrumbs();
}

type Entry = Omit<RingNode, 'x' | 'y' | 'side'>;
function groupEntry(group: Group, side: 'left' | 'right', direction: 'in' | 'out'): Entry {
  if (group.members && group.members.length === 1) {
    const only = group.members[0];
    return { key: `${side}-${group.predicate}`, label: `${group.label}: ${only.label}`, detail: only.iri, kind: 'term',
             activate: () => void focusOn(only.iri) };
  }
  return { key: `${side}-${group.predicate}`, label: `${group.label} (${group.count.toLocaleString('en-GB')})`,
           detail: group.predicate, kind: 'group',
           activate: () => { state.drill = { side, group, direction, start: 0, end: group.count, depth: 0, label: group.label }; void expand(); } };
}

const drillCache = new Map<Drill, Entry[]>();
function drillEntries(drill: Drill): Entry[] { return drillCache.get(drill) || []; }

async function expand() {
  const drill = state.drill!, focus = state.focus!.focus.iri;
  const back: Entry = { key: 'back', label: drill.parent ? `Back to ${drill.parent.label}` : 'Back to all relations', detail: '', kind: 'more',
                        activate: () => { state.drill = drill.parent; if (state.drill) void expand(); else render(); } };
  let entries: Entry[];
  if (drill.depth === 0 && drill.group.members) {
    entries = drill.group.members.map(member => memberEntry(member));
  } else {
    const ranges: { groups?: Range[]; members?: Member[]; more?: number } = drill.depth === 0 && drill.group.groups
      ? { groups: drill.group.groups }
      : await api.groups(focus, drill.group.predicate, drill.direction, drill.start, drill.end, drill.depth);
    entries = ranges.groups
      ? ranges.groups.map(range => ({ key: `range-${range.start}`, label: `${range.label} (${range.count.toLocaleString('en-GB')})`,
                                      detail: `${drill.group.label}, ${range.count} terms`, kind: 'group' as const,
                                      activate: () => { state.drill = { ...drill, start: range.start, end: range.end, depth: drill.depth + 1,
                                                                        label: range.label, parent: drill }; void expand(); } }))
      : (ranges.members || []).map(member => memberEntry(member));
    if (ranges.more) entries.push({ key: 'more', label: `${ranges.more.toLocaleString('en-GB')} more not listed`, detail: '', kind: 'more',
                                    activate: () => { state.drill = { ...drill, start: drill.start + 200, parent: drill }; void expand(); } });
  }
  drillCache.set(drill, [back, ...entries]);
  render();
  announce(`${drill.label}: ${plural(entries.length, 'entry')}`);
}
function memberEntry(member: Member): Entry {
  return { key: member.iri, label: member.label, detail: member.iri, kind: 'term', activate: () => void focusOn(member.iri) };
}

const SIDES: [RingNode['side'], string][] = [['centre', 'Focus'], ['up', 'Parents'], ['down', 'Children'],
                                              ['right', 'Outgoing relations'], ['left', 'Incoming relations']];
function renderTwin(nodes: RingNode[]) {
  clear(twin);
  for (const [side, title] of SIDES) {
    const own = nodes.filter(n => n.side === side);
    if (!own.length) continue;
    const list = el('ul', {});
    for (const node of own) {
      const button = el('button', { type: 'button', class: `twin-${node.kind}`, 'data-key': node.key }, node.label);
      button.addEventListener('click', node.activate);
      list.append(el('li', {}, button));
    }
    twin.append(el('section', {}, el('h3', {}, title), list));
  }
}

function renderCrumbs() {
  clear(crumbs);
  const recent = state.history.slice(-6);
  recent.forEach((entry, index) => {
    const last = index === recent.length - 1;
    const link = el('button', { type: 'button', class: 'crumb', ...(last ? { 'aria-current': 'page' } : {}) }, entry.label);
    link.addEventListener('click', () => void focusOn(entry.iri, false));
    crumbs.append(link);
  });
}

function revealInTree(iri: string) {
  const node = tree.querySelector<HTMLLIElement>(`[data-iri="${CSS.escape(iri)}"]`);
  if (node) { node.focus(); if (node.getAttribute('aria-expanded') === 'false') node.click(); }
  else announce('Open this term from the hierarchy or search to list all its children.');
}

// The detail panel, with the edit form for a Pronto record when the source can be edited.
function showDetail(term: Detail) {
  clear(detail);
  detail.append(el('h2', {}, term.label), el('p', { class: 'iri' }, term.iri));
  if (term.deprecated) detail.append(el('p', { class: 'warning' }, 'Deprecated'));
  if (term.definition) detail.append(el('p', { class: 'definition' }, term.definition));
  const table = el('table', {}, el('caption', {}, 'Statements'),
    el('thead', {}, el('tr', {}, el('th', { scope: 'col' }, 'Property'), el('th', { scope: 'col' }, 'Value'))));
  const body = el('tbody', {});
  for (const statement of term.statements) {
    let value: Node;
    if (statement.iri) {
      const target = statement.iri;
      value = el('button', { type: 'button', class: 'link', title: target }, statement.label || short(target));
      value.addEventListener('click', () => void focusOn(target));
    } else value = el('span', { lang: statement.language || '' }, statement.value ?? statement.blank ?? '');
    const row = el('tr', {}, el('th', { scope: 'row', title: statement.predicate }, statement.predicate_label), el('td', {}, value));
    if (fileEditable() && !term.iri.startsWith('_:') && !statement.blank) {
      const remove = el('button', { type: 'button', class: 'remove', 'aria-label': `Remove ${statement.predicate_label}: ${statement.label || statement.value || statement.iri}` }, 'Remove');
      remove.addEventListener('click', () => void sendChange([], [triple(term.iri, statement)], `Remove ${statement.predicate_label}`));
      row.append(el('td', {}, remove));
    }
    body.append(row);
  }
  table.append(body);
  detail.append(table);
  if (term.shapes.length) detail.append(el('h3', {}, 'Shapes'), el('ul', {}, ...term.shapes.map(s => el('li', { title: s }, short(s)))));
  if (term.provenance.length) detail.append(el('h3', {}, 'Provenance'),
    el('ul', {}, ...term.provenance.map(p => el('li', {}, `${p.predicate_label}: ${p.value ?? p.label ?? p.iri ?? ''}`))));
  // Which operations edit this record comes from the contract: each operation names the classes it edits.
  const types = new Set(term.types);
  const forms = state.operations.filter(op => op.kind !== 'framework' && (op.classes || []).some(c => types.has(c)));
  if (forms.length) {
    detail.append(el('h3', {}, 'Change this record'));
    if (!state.editable) detail.append(el('p', { class: 'note' }, 'This source is read-only here. Start ProntoView with --pronto and --authoring to edit it through Pronto.'));
    else void api.record(term.iri).then(record => {
      if (!record.found || !record.operations || !record.revision) {
        detail.append(el('p', { class: 'note' }, 'Pronto has no record an operation edits at this address.'));
        return;
      }
      const revision = record.revision;
      const offered = forms.filter(op => record.operations![op.name]);
      for (const op of offered.filter(o => !o.name.startsWith('remove')))
        detail.append(operationForm(op, record.operations![op.name], revision));
      for (const op of offered.filter(o => o.name.startsWith('remove')))
        detail.append(el('details', {}, el('summary', {}, op.name.replace(/-/g, ' ')), operationForm(op, record.operations![op.name], revision)));
    }).catch(error => detail.append(el('p', { class: 'warning' }, String(error.message || error))));
  }
  if (fileEditable() && !term.iri.startsWith('_:')) detail.append(...fileForms(term));
  if (state.notice) { detail.prepend(el('p', { class: 'notice', role: 'status' }, state.notice)); state.notice = ''; }
}

// Editing a file of the person's own: whole statements added and removed, each change kept and undoable.
const XSD_STRING = 'http://www.w3.org/2001/XMLSchema#string', LANG_STRING = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#langString';
const COMMON = ['http://www.w3.org/2000/01/rdf-schema#label', 'http://www.w3.org/2000/01/rdf-schema#comment',
  'http://www.w3.org/1999/02/22-rdf-syntax-ns#type', 'http://www.w3.org/2000/01/rdf-schema#subClassOf',
  'http://www.w3.org/2004/02/skos/core#prefLabel', 'http://www.w3.org/2004/02/skos/core#definition', 'http://www.w3.org/2004/02/skos/core#broader'];
const CLASS_TYPES = ['http://www.w3.org/2002/07/owl#Class', 'http://www.w3.org/2000/01/rdf-schema#Class'];

function fileEditable(): boolean {
  const name = sourcePicker.value || state.session?.sources[0]?.name;
  return !!state.session?.sources.find(s => s.name === name)?.file_editable;
}

function triple(subject: string, statement: Statement): Triple {
  let object: Part;
  if (statement.iri) object = { iri: statement.iri };
  else if (statement.language) object = { value: statement.value ?? '', language: statement.language };
  else if (statement.datatype && statement.datatype !== XSD_STRING && statement.datatype !== LANG_STRING) object = { value: statement.value ?? '', datatype: statement.datatype };
  else object = { value: statement.value ?? '' };
  return { subject: { iri: subject }, predicate: { iri: statement.predicate }, object };
}

async function sendChange(add: Triple[], remove: Triple[], note: string, focusAfter?: string) {
  const { revision } = await api.changes();
  const answer = await change(state.token, 'change', { base_revision: revision, add, remove, note });
  await afterChange(answer, note, focusAfter);
}

async function afterChange(answer: { accepted: boolean; refusal?: string; number?: number }, note: string, focusAfter?: string) {
  const text = answer.accepted ? `Saved: ${note}. Undo is in the panel.` : `Not saved: ${answer.refusal}`;
  announce(text);
  if (!answer.accepted) { detail.prepend(el('p', { class: 'warning', role: 'alert' }, text)); return; }
  state.notice = text;
  state.session = await api.session();
  await loadTree();
  const target = focusAfter || state.focus?.focus.iri;
  if (target) await focusOn(target, false);
}

function fileForms(term: { iri: string; types: string[] }): HTMLElement[] {
  const predicates = el('datalist', { id: 'known-predicates' }, ...COMMON.map(p => el('option', { value: p })));
  const add = el('form', { class: 'operation', 'aria-label': 'Add a statement' },
    el('label', {}, 'Property (IRI)', el('input', { name: 'predicate', type: 'url', list: 'known-predicates', required: true, value: COMMON[0] })),
    el('label', {}, 'Value is', el('select', { name: 'kind' }, el('option', { value: 'text' }, 'text'), el('option', { value: 'iri' }, 'a link to an IRI'))),
    el('label', {}, 'Value', el('input', { name: 'value', type: 'text', required: true })),
    el('label', {}, 'Language of the text (optional)', el('input', { name: 'language', type: 'text', value: 'en', size: 6 })),
    el('button', { type: 'submit' }, 'Add the statement'));
  add.addEventListener('submit', event => {
    event.preventDefault();
    const data = new FormData(add);
    const value = String(data.get('value') ?? '').trim(), language = String(data.get('language') ?? '').trim();
    const object: Part = data.get('kind') === 'iri' ? { iri: value } : language ? { value, language } : { value };
    void sendChange([{ subject: { iri: term.iri }, predicate: { iri: String(data.get('predicate')).trim() }, object }], [], 'Add a statement');
  });
  const isClass = term.types.some(t => CLASS_TYPES.includes(t));
  const base = term.iri.replace(/[^#/]*$/, '');
  const create = el('form', { class: 'operation', 'aria-label': 'Add a new term' },
    el('label', {}, 'New term (IRI)', el('input', { name: 'iri', type: 'url', required: true, value: base })),
    el('label', {}, 'Label', el('input', { name: 'label', type: 'text', required: true })),
    el('label', {}, 'Type (IRI)', el('input', { name: 'type', type: 'url', value: term.types[0] && isClass ? term.types[0] : (term.types[0] || CLASS_TYPES[0]) })),
    el('label', {}, isClass ? 'Subclass of (IRI, optional)' : 'Broader term (IRI, optional)', el('input', { name: 'parent', type: 'url', value: isClass ? term.iri : '' })),
    el('button', { type: 'submit' }, 'Add the term'));
  create.addEventListener('submit', event => {
    event.preventDefault();
    const data = new FormData(create);
    const iri = String(data.get('iri')).trim(), type = String(data.get('type') ?? '').trim(), parent = String(data.get('parent') ?? '').trim();
    const statements: Triple[] = [{ subject: { iri }, predicate: { iri: COMMON[0] }, object: { value: String(data.get('label')).trim(), language: 'en' } }];
    if (type) statements.push({ subject: { iri }, predicate: { iri: COMMON[2] }, object: { iri: type } });
    if (parent) statements.push({ subject: { iri }, predicate: { iri: isClass ? COMMON[3] : COMMON[6] }, object: { iri: parent } });
    void sendChange(statements, [], `Add ${String(data.get('label')).trim()}`, iri);
  });
  const undo = el('button', { type: 'button' }, 'Undo the last change');
  undo.addEventListener('click', async () => {
    const { revision } = await api.changes();
    await afterChange(await change(state.token, 'undo', { base_revision: revision }), 'Undo the last change');
  });
  return [el('h3', {}, 'Change this file'), el('p', { class: 'note' },
    'Changes are written to the file at once and kept in a history; the file is saved in a normal form, so comments are not kept.'),
    predicates, el('details', {}, el('summary', {}, 'Add a statement'), add), el('details', {}, el('summary', {}, 'Add a new term'), create), undo];
}

// One operation's form, filled from the inputs Pronto gives for the record, so saving changes only what the person
// changes. ProntoView keeps no copy of Pronto's field rules; where Pronto says the form cannot keep the record as it
// stands, it says why.
function operationForm(op: Operation, inputs: Inputs, revision: string): HTMLElement {
  const form = el('form', { class: 'operation', 'aria-label': op.name });
  const fields = Object.entries(op.input.properties);
  // Inputs Pronto gives no value for, such as a new practice's first test, are kept apart so the record's own come first.
  const others = el('details', { class: 'other-inputs' }, el('summary', {}, 'Other inputs, empty for this record'));
  for (const [name, schema] of fields) {
    const given = name in inputs.values || name in inputs.repeated;
    const holder = given ? form : others;
    let input: HTMLInputElement | HTMLTextAreaElement;
    if (schema.type === 'array') {
      input = el('textarea', { name, rows: 2, 'aria-describedby': `${op.name}-${name}-hint` });
      input.value = (inputs.repeated[name] || []).join('\n');
    } else {
      input = el('input', { name, type: 'text' });
      input.value = inputs.values[name] ?? '';
    }
    holder.append(el('label', {}, name.replace(/_/g, ' '), input));
    if (schema.type === 'array') holder.append(el('span', { class: 'hint', id: `${op.name}-${name}-hint` }, 'One per line'));
  }
  if (others.children.length > 1) form.append(others);
  if (inputs.refusal) form.prepend(el('p', { class: 'note' }, `Pronto cannot save this record as it stands: ${inputs.refusal}`));
  const message = el('p', { class: 'message', role: 'status' });
  form.append(el('button', { type: 'submit' }, op.name.replace(/-/g, ' ')), message);
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const data = new FormData(form);
    const values: Record<string, string> = {}, repeated: Record<string, string[]> = {};
    for (const [name, schema] of fields) {
      const raw = String(data.get(name) ?? '');
      if (schema.type === 'array') { const list = raw.split('\n').map(s => s.trim()).filter(Boolean); if (list.length) repeated[name] = list; }
      else if (raw.trim()) values[name] = raw.trim();
    }
    message.textContent = 'Sending to Pronto…';
    const answer = await edit(state.token, { operation: op.name, values, repeated, new: inputs.new, base_revision: revision });
    message.textContent = answer.accepted ? `Pronto accepted ${op.name.replace(/-/g, ' ')} as revision ${answer.revision?.slice(0, 12)}.`
                                          : `Pronto refused it: ${answer.refusal}`;
    announce(message.textContent);
    if (answer.accepted && state.focus) { state.notice = message.textContent; void focusOn(state.focus.focus.iri, false); }
  });
  return form;
}

// Start: the session, the source picker, the tree and the overview.
async function start() {
  state.token = document.querySelector<HTMLMetaElement>('meta[name="prontoview-token"]')?.content || '';
  state.session = await api.session();
  for (const source of state.session.sources)
    sourcePicker.append(el('option', { value: source.name }, `${source.name} (${plural(source.triples, 'statement')})`));
  sourcePicker.addEventListener('change', () => void openSource(sourcePicker.value));
  await openSource(state.session.sources[0].name);
}
async function openSource(name: string) {
  useSource(name);
  const source = state.session!.sources.find(s => s.name === name)!;
  status.textContent = `Contract ${state.session!.contract.version} · ${plural(source.terms, 'term')}`;
  const [overview, operations] = await Promise.all([api.overview(), api.operations(), loadTree()]);
  state.operations = operations.operations; state.editable = operations.editable;
  state.history = []; mapPath.length = 0;
  if (document.body.classList.contains('map-view')) void showMap();
  const first = overview.roots.items[0]?.iri;
  if (first) await focusOn(first);
}

void start().catch(error => { status.textContent = (error as Error).message; });
