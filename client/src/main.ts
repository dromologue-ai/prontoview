// ProntoView's page: search, the tree, the focus view with its text twin, and the detail panel with Pronto's edit forms.

import { api, change, edit, useSource, Frame, FrameLink, Brief, Part, Row, Statement, Triple, Detail, Focus, Group, Member, Inputs, Operation, Range, SessionInfo, SourceInfo } from './api';
import { el, clear, short, plural, announce } from './dom';
import { RingNode, RingView } from './ring';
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
type View = 'picture' | 'table' | 'map' | 'text';
const VIEWS: [View, string][] = [['picture', 'Picture'], ['table', 'Table'], ['map', 'Map'], ['text', 'Text']];
const viewButtons = new Map<View, HTMLButtonElement>(VIEWS.map(([view, name]) =>
  [view, el('button', { type: 'button', class: 'view', 'aria-pressed': 'false', 'data-view': view }, name)]));
const viewSwitch = el('div', { class: 'views', role: 'group', 'aria-label': 'View' }, ...viewButtons.values());
const contrastToggle = el('button', { type: 'button', class: 'toggle', 'aria-pressed': 'false' }, 'High contrast');
const resetButton = el('button', { type: 'button', class: 'toggle reset' }, 'Reset layout');
const newButton = el('button', { type: 'button', class: 'action', hidden: true }, 'New ontology or vocabulary');
const home = el('a', { class: 'home', hidden: true }, '');
const siteHeader = el('header', { class: 'site-header' });
const actions = el('div', { class: 'actions' }, newButton);
const banner = el('section', { class: 'workbench banner', 'aria-label': 'About this source' });
const bannerTitle = el('h1', {}, '');
const mapPane = el('div', { id: 'map', class: 'map' });
const mapTwin = el('div', { id: 'map-twin', class: 'twin', role: 'region', 'aria-label': 'Map as text' });
const mapCrumbs = el('nav', { class: 'crumbs map-crumbs', 'aria-label': 'Map levels' });
const tableFilter = el('input', { id: 'table-filter', type: 'search', placeholder: 'Filter the terms', autocomplete: 'off' });
const tableBody = el('tbody', {});
const tableCount = el('p', { class: 'note', role: 'status' });
const tableMore = el('button', { type: 'button', class: 'toggle', hidden: true }, 'Show more');
const tableAdd = el('div', { class: 'table-add' });
const tablePane = el('div', { id: 'table', class: 'table-pane', role: 'region', 'aria-label': 'Terms as a table' },
  el('label', { for: 'table-filter', class: 'visually-hidden' }, 'Filter the terms'), tableFilter, tableAdd, tableCount,
  el('table', { class: 'terms' }, el('caption', { class: 'visually-hidden' }, 'Terms, their definitions and synonyms'),
    el('thead', {}, el('tr', {}, el('th', { scope: 'col' }, 'Term'), el('th', { scope: 'col' }, 'Definition'), el('th', { scope: 'col' }, 'Synonyms'))),
    tableBody), tableMore);

main.append(
  siteHeader,
  banner,
  el('div', { class: 'bar' },
    el('label', { for: 'source', class: 'visually-hidden' }, 'Source'), sourcePicker,
    el('div', { class: 'search' }, el('label', { for: 'search', class: 'visually-hidden' }, 'Search'), searchBox, results),
    viewSwitch, resetButton, contrastToggle, status),
  el('div', { class: 'layout' },
    el('nav', { class: 'tree-pane', 'aria-label': 'Hierarchy' }, el('h2', {}, 'Hierarchy'), tree),
    el('main', { class: 'focus-pane' }, crumbs, picture, twin, mapCrumbs, mapPane, mapTwin, tablePane),
    detail),
  el('div', { id: 'announce', class: 'visually-hidden', 'aria-live': 'polite' }));

const ring = new RingView(picture);
const mapPath: Tile[] = [];
const map = new MapView(mapPane, mapTwin, tile => { mapPath.push(tile); void showMap(); },
                        tile => { setMap(false); void focusOn(tile.iri); });
(window as unknown as { prontoviewMap: MapView }).prontoviewMap = map;

// One view at a time: the picture, the table of terms, the map of the whole source, or the picture as text.
let view: View = 'picture';
function setView(next: View) {
  view = next;
  for (const [name, button] of viewButtons) button.setAttribute('aria-pressed', String(name === next));
  for (const [name] of VIEWS) document.body.classList.toggle(`${name}-view`, name === next);
  resetButton.hidden = next !== 'picture';
  if (next === 'map') void showMap();
  else if (next === 'table') void showTable(true);
  else if (next === 'picture') ring.draw();
}
for (const [name, button] of viewButtons) button.addEventListener('click', () => setView(name));
resetButton.addEventListener('click', () => { ring.reset(); announce('Layout reset'); });
function setMap(on: boolean) { setView(on ? 'map' : 'picture'); }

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
  const asText = document.body.classList.contains('map-text');
  const textual = el('button', { type: 'button', class: 'crumb map-as-text', 'aria-pressed': String(asText) }, asText ? 'Show the map as a picture' : 'Show the map as text');
  textual.addEventListener('click', () => { document.body.classList.toggle('map-text'); void showMap(); });
  if (level) {
    const focus = el('button', { type: 'button', class: 'crumb focus-here' }, `Focus on ${level.label}`);
    focus.addEventListener('click', () => { setMap(false); void focusOn(level.iri); });
    mapCrumbs.append(focus);
  }
  mapCrumbs.append(textual);
  const hidden = shown.total - shown.shown;
  const outside = shown.outside.reduce((sum, o) => sum + o.count, 0);
  announce(`Map: ${plural(shown.shown, 'cluster')}${hidden > 0 ? `, ${hidden.toLocaleString('en-GB')} smaller ones not drawn` : ''}` +
           `${outside ? `, ${outside.toLocaleString('en-GB')} terms outside any hierarchy` : ''}`);
}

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
  const nodes: RingNode[] = [{ key: 'focus', label: shown.focus.label, detail: shown.focus.iri, side: 'centre', kind: 'focus',
                               activate: () => detail.focus() }];
  shown.parents.slice(0, 10).forEach((p, i) =>
    nodes.push({ key: 'up' + i, label: p.label, detail: p.iri, side: 'up', kind: 'term', activate: () => void focusOn(p.iri) }));
  const kids = shown.children.items;
  kids.forEach((c, i) =>
    nodes.push({ key: 'down' + i, label: c.label, detail: c.iri, side: 'down', kind: 'term', activate: () => void focusOn(c.iri) }));
  const hidden = shown.children.total - kids.length;
  if (hidden > 0)
    nodes.push({ key: 'down-more', label: `${hidden.toLocaleString('en-GB')} more ${hidden === 1 ? 'child' : 'children'}`,
                 detail: 'Open them in the hierarchy', side: 'down', kind: 'more', activate: () => revealInTree(shown.focus.iri) });
  for (const [side, direction, groups] of [['right', 'out', shown.out], ['left', 'in', shown.in]] as const) {
    const drill = state.drill?.side === side ? state.drill : undefined;
    // Hierarchy relations are already shown as parents and children.
    const entries = drill ? drillEntries(drill) : groups.filter(g => !g.hierarchy).map(g => groupEntry(g, side, direction));
    entries.forEach(entry => nodes.push({ ...entry, side }));
  }
  ring.show(nodes);
  renderTwin(nodes);
  renderCrumbs();
}

type Entry = Omit<RingNode, 'side'>;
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

// The table of terms: every named term in label order with its definition and synonyms, a page at a time. It is the
// first view of a vocabulary, which is a list of terms rather than a web of relations, and is offered for any source.
let tableShown = 0, tableTimer = 0;
async function showTable(fresh: boolean) {
  if (fresh) { clear(tableBody); tableShown = 0; }
  const query = tableFilter.value.trim();
  const page = await api.table(query, tableShown);
  if (tableFilter.value.trim() !== query) return;
  for (const row of page.rows) tableBody.append(tableRow(row));
  tableShown += page.rows.length;
  tableMore.hidden = tableShown >= page.total;
  tableCount.textContent = page.total ? `${plural(page.total, 'term')}${query ? ' match' : ''}, ${tableShown.toLocaleString('en-GB')} shown`
                                      : (query ? 'No term matches.' : 'This source has no terms yet.');
  clear(tableAdd);
  if (fileEditable()) tableAdd.append(termForm());
}
function tableRow(row: Row): HTMLTableRowElement {
  const open = el('button', { type: 'button', class: 'link', title: row.iri }, row.label);
  open.addEventListener('click', () => { setView('picture'); void focusOn(row.iri); });
  return el('tr', {}, el('th', { scope: 'row' }, open, row.deprecated ? el('span', { class: 'warning' }, ' (deprecated)') : null),
            el('td', {}, row.definition || ''), el('td', {}, row.synonyms.join(', ')));
}
tableFilter.addEventListener('input', () => { window.clearTimeout(tableTimer); tableTimer = window.setTimeout(() => void showTable(true), 150); });
tableMore.addEventListener('click', () => void showTable(false));

// Adding a term to a file of the person's own: a concept to a vocabulary, a class to an ontology.
const SKOS = 'http://www.w3.org/2004/02/skos/core#', RDFS = 'http://www.w3.org/2000/01/rdf-schema#';
function termForm(): HTMLElement {
  const vocabulary = currentSource()?.kind === 'vocabulary';
  const form = el('form', { class: 'operation', 'aria-label': vocabulary ? 'Add a term to the vocabulary' : 'Add a class to the ontology' },
    el('label', {}, 'Name', el('input', { name: 'label', type: 'text', required: true })),
    el('label', {}, 'Definition', el('textarea', { name: 'definition', rows: 2 })),
    el('label', {}, 'Synonyms, one per line', el('textarea', { name: 'synonyms', rows: 2 })),
    el('label', {}, vocabulary ? 'Broader term (IRI, optional)' : 'Subclass of (IRI, optional)', el('input', { name: 'parent', type: 'url' })),
    el('label', {}, 'Identifier (IRI; made from the name when left empty)', el('input', { name: 'iri', type: 'url' })),
    el('button', { type: 'submit' }, vocabulary ? 'Add the term' : 'Add the class'));
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const data = new FormData(form);
    const name = String(data.get('label') ?? '').trim();
    if (!name) return;
    const base = await namespace();
    const iri = String(data.get('iri') ?? '').trim() || base + name.replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-|-$/g, '').toLowerCase();
    const say = (predicate: string, object: Part): Triple => ({ subject: { iri }, predicate: { iri: predicate }, object });
    const statements: Triple[] = [
      say('http://www.w3.org/1999/02/22-rdf-syntax-ns#type', { iri: vocabulary ? SKOS + 'Concept' : 'http://www.w3.org/2002/07/owl#Class' }),
      say(vocabulary ? SKOS + 'prefLabel' : RDFS + 'label', { value: name, language: 'en' })];
    const definition = String(data.get('definition') ?? '').trim();
    if (definition) statements.push(say(vocabulary ? SKOS + 'definition' : RDFS + 'comment', { value: definition, language: 'en' }));
    for (const synonym of String(data.get('synonyms') ?? '').split('\n').map(t => t.trim()).filter(Boolean))
      statements.push(say(SKOS + 'altLabel', { value: synonym, language: 'en' }));
    const parent = String(data.get('parent') ?? '').trim();
    if (parent) statements.push(say(vocabulary ? SKOS + 'broader' : RDFS + 'subClassOf', { iri: parent }));
    const scheme = vocabulary ? schemeOf() : '';
    if (scheme) statements.push(say(SKOS + 'inScheme', { iri: scheme }));
    await sendChange(statements, [], `Add ${name}`, iri);
    if (view === 'table') void showTable(true);
  });
  return el('details', { class: 'add-term' }, el('summary', {}, vocabulary ? 'Add a term' : 'Add a class'), form);
}
// The namespace new terms take: the header's, which every new file has, or the one most terms in the source share.
let header = '';
async function namespace(): Promise<string> {
  if (header) return /[#/]$/.test(header) ? header : header + '#';
  const overview = await api.overview() as unknown as { namespaces?: [string, number][] };
  return overview.namespaces?.[0]?.[0] || 'https://example.org/terms#';
}
function schemeOf(): string { return currentSource()?.kind === 'vocabulary' ? header : ''; }

// Making a new ontology or vocabulary file, when ProntoView was started with --workspace.
function newFileForm(): HTMLElement {
  const form = el('form', { class: 'operation', 'aria-label': 'Make a new ontology or vocabulary' },
    el('label', {}, 'Kind', el('select', { name: 'kind' }, el('option', { value: 'ontology' }, 'Ontology: classes and how they relate'),
                                                     el('option', { value: 'vocabulary' }, 'Vocabulary: a list of terms with definitions and synonyms'))),
    el('label', {}, 'Title', el('input', { name: 'title', type: 'text', required: true })),
    el('label', {}, 'File name (letters, digits, - and _)', el('input', { name: 'name', type: 'text', required: true, pattern: '[A-Za-z0-9][A-Za-z0-9_\\-]{0,63}' })),
    el('label', {}, 'Namespace: the IRI every term starts with, ending in # or /',
       el('input', { name: 'namespace', type: 'url', required: true, value: 'https://example.org/' })),
    el('label', {}, 'Description (optional)', el('textarea', { name: 'description', rows: 2 })),
    el('button', { type: 'submit' }, 'Make it'));
  const message = el('p', { class: 'message', role: 'status' });
  form.append(message);
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const data = new FormData(form);
    const answer = await change(state.token, 'new', Object.fromEntries([...data.entries()].map(([k, v]) => [k, String(v)])));
    if (!answer.accepted) { message.textContent = `Not made: ${answer.refusal}`; announce(message.textContent); return; }
    state.session = await api.session();
    fillPicker();
    sourcePicker.value = answer.source!;
    announce(`Made ${answer.source}`);
    await openSource(answer.source!);
  });
  return form;
}
newButton.addEventListener('click', () => {
  clear(detail);
  detail.append(el('h2', {}, 'New ontology or vocabulary'), el('p', { class: 'note' },
    'An ontology names classes of things and how they relate; a vocabulary lists terms with their definitions and synonyms. ' +
    'Either is saved as a Turtle file in your workspace, and every change can be undone.'), newFileForm());
  detail.focus();
});

function currentSource(): SourceInfo | undefined {
  const name = sourcePicker.value || state.session?.sources[0]?.name;
  return state.session?.sources.find(s => s.name === name);
}

function fillPicker() {
  clear(sourcePicker);
  for (const [kind, title] of [['ontology', 'Ontologies'], ['vocabulary', 'Vocabularies']] as const) {
    const own = state.session!.sources.filter(s => (s.kind || 'ontology') === kind);
    if (own.length) sourcePicker.append(el('optgroup', { label: title },
      ...own.map(s => el('option', { value: s.name }, s.title || s.name))));
  }
}

function showBanner(source?: SourceInfo) {
  clear(banner);
  const kind = !source ? 'ProntoView' : source.kind === 'vocabulary' ? 'Vocabulary' : source.kind === 'taxonomy' ? 'Taxonomy' : 'Ontology';
  bannerTitle.textContent = source ? source.title || source.name : 'Nothing is open yet';
  banner.append(el('p', { class: 'eyebrow' }, kind, source?.file_editable ? ' · editable file' : '', source?.editable ? ' · edited through Pronto' : '',
                   source?.draft ? ' · draft in this browser' : ''),
                el('div', { class: 'title-row' }, bannerTitle, actions));
  if (source?.description) banner.append(el('p', { class: 'lead' }, source.description));
  banner.append(el('p', { class: 'where' }, home));
}

// The masthead, as the host describes its own site: the brand and product, the site's sections and the pages of the
// section the viewer sits in. Without a host it names ProntoView. Only relative or http(s) addresses become links.
function safe(href: string | undefined): string | null {
  return href && (/^https?:\/\//i.test(href) || !/^[a-z][a-z0-9+.-]*:/i.test(href)) ? href : null;
}
function link(item: FrameLink, cls = ''): HTMLElement {
  const href = safe(item.href);
  const made = el('a', { class: cls, ...(href ? { href } : {}), ...(item.current ? { 'aria-current': 'page' } : {}) }, item.label);
  return made;
}
function renderFrame(frame: Frame | null | undefined) {
  clear(siteHeader);
  const given = frame || { brand: 'ProntoView' };
  const href = safe(given.href);
  const brand = el(href ? 'a' : 'span', { class: 'brand', ...(href ? { href } : {}) },
    el('span', { class: 'mark', 'aria-hidden': 'true' }), el('span', { class: 'brand-word' }, given.brand || 'ProntoView'),
    given.product ? el('span', { class: 'brand-product' }, given.product) : null);
  const mast = el('div', { class: 'mast' }, brand);
  if (given.nav?.length) mast.append(el('nav', { class: 'site-nav', 'aria-label': 'Site' }, ...given.nav.map(item => link(item))));
  siteHeader.append(mast);
  if (given.section?.length)
    siteHeader.append(el('nav', { class: 'section-nav', 'aria-label': 'Section' },
      el('div', { class: 'section-links' }, ...given.section.map(item => link(item)))));
}

// Start: the session, the source picker, the tree and the first view.
async function start() {
  state.token = document.querySelector<HTMLMetaElement>('meta[name="prontoview-token"]')?.content || '';
  state.session = await api.session();
  renderFrame(state.session.frame);
  // The host names its own site; only a relative address or an http(s) one becomes a link.
  const back = state.session.home, href = safe(back?.href);
  if (back && href) { home.href = href; home.textContent = back.label; home.hidden = false; }
  showBanner();
  newButton.hidden = !state.session.workspace;
  fillPicker();
  sourcePicker.addEventListener('change', () => void openSource(sourcePicker.value));
  if (!state.session.sources.length) {
    status.textContent = 'No source is open.';
    if (state.session.workspace) newButton.click();
    return;
  }
  await openSource(state.session.sources[0].name);
}
async function openSource(name: string) {
  useSource(name);
  const source = state.session!.sources.find(s => s.name === name)!;
  status.textContent = `${plural(source.triples, 'statement')} · contract ${state.session!.contract.version}`;
  showBanner(source);
  const [overview, operations] = await Promise.all([api.overview(), api.operations(), loadTree()]);
  state.operations = operations.operations; state.editable = operations.editable;
  state.history = []; mapPath.length = 0;
  header = (overview as unknown as { header?: string | null }).header || '';
  const first = overview.roots.items[0]?.iri;
  if (source.kind === 'vocabulary') {
    setView('table');
    const top = first || (await api.table('', 0)).rows[0]?.iri;
    if (top) await focusOn(top); else emptySource();
    return;
  }
  setView(view === 'table' || view === 'map' || view === 'text' ? view : 'picture');
  const start = first || (await api.table('', 0)).rows[0]?.iri;
  if (start) await focusOn(start); else emptySource();
}
function emptySource() {
  ring.show([]); clear(twin); clear(crumbs); clear(detail);
  detail.append(el('h2', {}, 'No terms yet'), el('p', { class: 'note' },
    fileEditable() ? 'Add the first term here; it is written to the file at once and can be undone.' : 'This source holds no terms.'));
  if (fileEditable()) detail.append(termForm());
}

void start().catch(error => { status.textContent = (error as Error).message; });
