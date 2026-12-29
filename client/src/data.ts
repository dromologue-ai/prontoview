// The data reading (change 082): a source shown as data to someone who is not looking at its ontology. It opens on the
// facets, each with its classes and the questions about them; a class is a table with columns; an item has a page; and an
// answer takes the place of the list it was chosen from. Every name, order and grouping is the publisher's own, read from
// the source; nothing here names a subject. All of it is text, lists and tables, so it is its own text equivalent.

import { api, DataTable, DataValue, Detail, Facets, Gathering, ItemPage, LinkedItem, Mapping, Member, QuestionBrief } from './api';
import { announce, clear, el, plural } from './dom';
import { drawn, questionList } from './readings';
import type { Address } from './address';

/** What the page lends this reading: its address, and the parts of a term's detail it already knows how to draw. */
export interface DataContext {
  keep(push: boolean): void;
  files(term: Detail): HTMLElement | null;
  edit(term: Detail): HTMLElement | null;
  add(ofClass: Member): HTMLElement | null;
  annotations(term: Detail, again: () => void): Node[];
  conformance(term: Detail): HTMLElement | null;
}

const CLASS_TYPES = ['http://www.w3.org/2002/07/owl#Class', 'http://www.w3.org/2000/01/rdf-schema#Class'];
const XSD = 'http://www.w3.org/2001/XMLSchema#';
const QUESTIONS_SHOWN = 4;
const count = (n: number) => n.toLocaleString('en-GB');
type Classed = Member & { items: number };

export class DataReading {
  readonly pane = el('main', { id: 'data-pane', class: 'data-pane', tabindex: '-1', hidden: true });
  private at: Address = {};
  private asked = 0;
  private facets: Facets = { facets: [], start: [] };
  private questions: QuestionBrief[] = [];
  private others: Classed[] = [];
  private untyped = 0;
  private notice = '';
  constructor(private readonly context: DataContext) {}

  /** What the source holds, read when it opens and again after a change to an item. */
  load(facets: Facets, questions: QuestionBrief[], mapping: Mapping | null) {
    this.facets = facets; this.questions = questions; this.untyped = mapping?.untyped || 0;
    const placed = new Set(facets.facets.flatMap(f => f.classes.map(c => c.iri)));
    this.others = facets.others || (mapping?.classes || []).filter(c => !placed.has(c.iri)).map(c => ({ iri: c.iri, label: c.label, items: c.count }));
  }
  reset() { this.asked++; this.at = {}; clear(this.pane); this.pane.removeAttribute('aria-busy'); }
  address(): Address { return this.at; }
  say(notice: string) { this.notice = notice; }

  /** Open an address of this reading: the facets when it names nothing. `move` says a person asked, so the browser's
   *  history gains an entry and the new heading takes the focus. */
  async open(wanted: Address, move = true) {
    const mine = ++this.asked, stale = () => mine !== this.asked;
    const view = wanted.question ? 'question' : wanted.view === 'questions' ? 'questions' : wanted.view === 'table' && wanted.class ? 'table'
      : wanted.focus ? 'item' : 'facets';
    this.pane.setAttribute('aria-busy', 'true');
    let shown: Node[], next: Address, focus = true;
    try {
      if (view === 'question') {
        next = { view: 'questions', question: wanted.question };
        const told = await api.question(wanted.question!);
        const back = el('button', { type: 'button', class: 'secondary answer-back' }, 'All questions');
        back.addEventListener('click', () => void this.open({ view: 'questions' }));
        shown = [this.crumbs([['Questions', { view: 'questions' }]], told.words), el('p', {}, back), drawn(told, iri => void this.item(iri), 'h2')];
      } else if (view === 'questions') {
        next = { view: 'questions' };
        shown = [this.crumbs([], 'Questions'), el('h2', {}, 'Questions'), questionList(this.questions, '', iri => void this.open({ question: iri }))];
      } else if (view === 'table') {
        next = { view: 'table', class: wanted.class, q: wanted.q, sort: wanted.sort, where: wanted.where };
        // An address that names a column the table no longer has opens the whole class.
        const told = await api.items(wanted.class!, wanted.q, 0, wanted.sort, wanted.where)
          .catch(error => { if (!wanted.sort && !wanted.where) throw error; next.sort = next.where = undefined; return api.items(wanted.class!, wanted.q); });
        shown = this.table(told, next);
      } else if (view === 'item') {
        const told = await api.itemPage(wanted.focus!);
        if (stale()) return;
        // A class is not an item: its page is the table of its items.
        if (told.types.some(t => CLASS_TYPES.includes(t))) { await this.open({ view: 'table', class: wanted.focus }, move); return; }
        next = { view: 'item', focus: wanted.focus };
        shown = this.page(told, told.page);
      } else {
        next = {};
        shown = this.first();
        focus = false;
      }
    } catch (error) {
      next = { ...wanted };
      shown = [this.crumbs([], 'Not found'), el('h2', {}, 'This cannot be shown'), el('p', { class: 'warning', role: 'alert' }, String((error as Error).message || error))];
    }
    if (stale()) return;
    this.at = next;
    clear(this.pane);
    if (this.notice) { this.pane.append(el('p', { class: 'notice', role: 'status' }, this.notice)); this.notice = ''; }
    this.pane.append(...shown);
    this.pane.removeAttribute('aria-busy');
    this.context.keep(move);
    const heading = this.pane.querySelector<HTMLElement>('h2');
    if (move || view === 'question') {
      window.scrollTo(0, 0);
      const to = focus ? heading : this.pane.querySelector<HTMLElement>('.part-index, h2');
      if (to) { to.tabIndex = -1; to.focus({ preventScroll: true }); }
    }
    announce(focus ? heading?.textContent || '' : 'Every part of this source');
  }
  item(iri: string, move = true) { return this.open({ view: 'item', focus: iri }, move); }

  private name(thing: Member, open: () => void): HTMLButtonElement {
    const button = el('button', { type: 'button', class: 'link' }, thing.label);
    button.addEventListener('click', open);
    return button;
  }
  private itemName(thing: Member): HTMLButtonElement { return this.name(thing, () => void this.item(thing.iri)); }
  private className(thing: Member): HTMLButtonElement { return this.name(thing, () => void this.open({ view: 'table', class: thing.iri })); }

  private crumbs(steps: [string, Address][], here: string): HTMLElement {
    const list = el('ol', {}, ...([['Overview', {}], ...steps] as [string, Address][]).map(([label, to]) => {
      const step = el('button', { type: 'button', class: 'crumb' }, label);
      step.addEventListener('click', () => void this.open(to));
      return el('li', {}, step);
    }), el('li', { 'aria-current': 'page' }, here));
    return el('nav', { class: 'data-crumbs', 'aria-label': 'Where you are' }, list);
  }

  // The first page: every facet named at once, then each with what it means, its classes and the questions about them.
  private first(): Node[] {
    const about = (iris: Set<string>) => this.questions.filter(q => q.about.some(a => iris.has(a.iri)));
    const parts: { label: string; definition: string | null; classes: Classed[]; questions: QuestionBrief[]; facet: boolean }[] =
      this.facets.facets.map(f => ({ label: f.label, definition: f.definition, classes: f.classes, facet: true, questions: about(new Set([f.iri, ...f.classes.map(c => c.iri)])) }));
    const asked = new Set(parts.flatMap(p => p.questions)), rest = this.questions.filter(q => !asked.has(q));
    if (this.others.length || rest.length)
      parts.push({ label: parts.length ? 'Everything else' : 'What this holds', definition: null, classes: this.others, questions: rest, facet: false });
    const index = el('ul', {}), sections = el('div', { class: 'parts' });
    for (const part of parts) {
      const heading = el('h2', { tabindex: -1 }, part.label);
      const jump = el('button', { type: 'button', class: 'part-name' }, part.label);
      jump.addEventListener('click', () => { heading.scrollIntoView({ block: 'start' }); heading.focus({ preventScroll: true }); });
      index.append(el('li', {}, jump));
      const held = part.classes.filter(c => c.items), empty = part.classes.filter(c => !c.items);
      const entry = (q: QuestionBrief) => el('li', {}, this.name({ iri: q.iri, label: q.words }, () => void this.open({ question: q.iri })));
      const more = part.questions.slice(QUESTIONS_SHOWN);
      sections.append(el('section', { class: part.facet ? 'part facet-part' : 'part' }, heading, part.definition ? el('p', { class: 'note' }, part.definition) : null,
        held.length ? el('ul', { class: 'part-classes' }, ...held.map(c => el('li', {}, this.className(c), ` ${count(c.items)}`))) : null,
        empty.length ? el('details', {}, el('summary', {}, held.length ? `${count(empty.length)} more with nothing in ${empty.length === 1 ? 'it' : 'them'} yet` : 'Nothing here yet'),
          el('ul', { class: 'part-classes' }, ...empty.map(c => el('li', {}, this.className(c), ' 0')))) : null,
        part.questions.length ? el('h3', {}, 'Questions') : null,
        part.questions.length ? el('ul', { class: 'part-questions' }, ...part.questions.slice(0, QUESTIONS_SHOWN).map(entry)) : null,
        more.length ? el('details', {}, el('summary', {}, `${plural(more.length, 'more question')}`), el('ul', { class: 'part-questions' }, ...more.map(entry))) : null));
    }
    const out: Node[] = [];
    if (parts.length) out.push(el('nav', { class: 'part-index', 'aria-label': 'Parts of this source' }, index));
    if (this.facets.start.length) out.push(el('p', { class: 'data-start' }, 'Start here: ', ...this.facets.start.flatMap((s, i) => [i ? ', ' : '', this.itemName(s)])));
    out.push(sections);
    if (this.untyped) out.push(el('p', { class: 'note' }, `${plural(this.untyped, 'item')} of no class: find ${this.untyped === 1 ? 'it' : 'them'} by search.`));
    return out;
  }

  // The items of a class, with the columns its publisher orders.
  private table(first: DataTable, at: Address): Node[] {
    const of = first.class;
    const filter = el('input', { type: 'search', id: 'data-filter', placeholder: 'Filter by words', autocomplete: 'off', 'aria-label': `Filter ${of.label} by words` });
    filter.value = at.q || '';
    const choices = el('div', { class: 'data-choices' }), status = el('p', { class: 'note', role: 'status' });
    const head = el('tr', {}), body = el('tbody', {});
    const more = el('button', { type: 'button', class: 'toggle', hidden: true }, 'Show more');
    const table = el('table', { class: 'data-table' }, el('caption', { class: 'visually-hidden' }, of.label), el('thead', {}, head), body);
    let told = first, turn = 0;
    const rows = (page: DataTable) => page.rows.map(row => el('tr', {},
      el('th', { scope: 'row' }, this.itemName(row), row.deprecated ? el('span', { class: 'warning' }, ' (deprecated)') : null),
      ...row.cells.map(cell => el('td', {}, ...this.values(cell.values), cell.more ? el('span', { class: 'note' }, ` and ${count(cell.more)} more`) : null))));
    const again = async () => {
      const mine = ++turn, asked = this.asked;
      table.setAttribute('aria-busy', 'true');
      try {
        const next = await api.items(of.iri, at.q, 0, at.sort, at.where);
        if (mine !== turn || asked !== this.asked) return;
        told = next; draw(); this.at = { ...at }; this.context.keep(false);
      } catch (error) { if (mine === turn) status.textContent = String((error as Error).message || error); }
      finally { if (mine === turn) table.removeAttribute('aria-busy'); }
    };
    const draw = () => {
      // Drawing again replaces the button or list just used, so the focus is put back on its successor.
      const held = (document.activeElement as HTMLElement | null)?.dataset.at;
      const by = (at.sort || '').replace(/^-/, '') || 'label', backwards = !!at.sort?.startsWith('-');
      clear(head);
      for (const column of [{ key: 'label', label: 'Name', description: null }, ...told.columns]) {
        const on = by === column.key;
        const sort = el('button', { type: 'button', class: 'sort', 'data-at': `sort ${column.key}`, ...(column.description ? { title: column.description } : {}) }, column.label,
          el('span', { 'aria-hidden': 'true' }, on ? (backwards ? ' \u25BE' : ' \u25B4') : ''));
        sort.addEventListener('click', () => { at.sort = on && !backwards ? `-${column.key}` : column.key === 'label' ? undefined : column.key; void again(); });
        head.append(el('th', { scope: 'col', ...(on ? { 'aria-sort': backwards ? 'descending' : 'ascending' } : {}) }, sort));
      }
      clear(choices);
      for (const f of told.filters) {
        const pick = el('select', { 'data-at': `filter ${f.key}` }, el('option', { value: '' }, 'Any'),
          ...f.choices.map(c => el('option', { value: c.iri }, `${c.label} (${count(c.count)})`)));
        pick.value = f.chosen || '';
        pick.addEventListener('change', () => {
          const pairs = (at.where || '').split(' ').filter(Boolean), kept: string[] = [];
          for (let i = 0; i < pairs.length; i += 2) if (pairs[i] !== f.key) kept.push(pairs[i], pairs[i + 1]);
          at.where = [...kept, ...(pick.value ? [f.key, pick.value] : [])].join(' ') || undefined;
          void again();
        });
        choices.append(el('label', {}, `${f.label} `, pick, f.more ? el('span', { class: 'note' }, ` the ${count(f.choices.length)} most used`) : null));
      }
      body.replaceChildren(...rows(told));
      count_();
      if (held) [...head.querySelectorAll<HTMLElement>('[data-at]'), ...choices.querySelectorAll<HTMLElement>('[data-at]')].find(n => n.dataset.at === held)?.focus();
    };
    const count_ = () => {
      const shown = body.children.length;
      status.textContent = !told.of ? 'Nothing here yet.' : !told.total ? 'Nothing matches.'
        : `${told.total < told.of ? `${count(told.total)} of ${plural(told.of, 'item')}` : plural(told.of, 'item')}${shown < told.total ? `, the first ${count(shown)} shown` : ''}`;
      more.hidden = shown >= told.total;
    };
    more.addEventListener('click', async () => {
      const mine = turn, asked = this.asked;
      more.disabled = true;
      try {
        const next = await api.items(of.iri, at.q, body.children.length, at.sort, at.where);
        if (mine === turn && asked === this.asked) { body.append(...rows(next)); count_(); }
      } catch (error) { status.textContent = String((error as Error).message || error); }
      more.disabled = false;
    });
    let timer = 0;
    filter.addEventListener('input', () => { window.clearTimeout(timer); timer = window.setTimeout(() => { at.q = filter.value.trim() || undefined; void again(); }, 200); });
    draw();
    const asked = this.questions.filter(q => q.about.some(a => a.iri === of.iri));
    const facet = this.facets.facets.find(f => f.classes.some(c => c.iri === of.iri));
    return [this.crumbs([], of.label), facet ? el('p', { class: 'eyebrow' }, facet.label) : '', el('h2', {}, of.label), of.definition ? el('p', { class: 'definition' }, of.definition) : '',
      el('div', { class: 'data-tools' }, filter, choices), status,
      el('div', { class: 'data-scroll', role: 'region', 'aria-label': `${of.label}, as a table`, tabindex: 0 }, table), more,
      this.asks(asked), this.context.add(of) || ''].filter(n => n !== '').map(n => typeof n === 'string' ? document.createTextNode(n) : n);
  }
  private asks(questions: { iri: string; words: string }[]): Node {
    if (!questions.length) return document.createTextNode('');
    return el('section', {}, el('h3', {}, 'Questions'), el('ul', { class: 'part-questions' },
      ...questions.map(q => el('li', {}, this.name({ iri: q.iri, label: q.words }, () => void this.open({ question: q.iri }))))));
  }

  private values(values: DataValue[]): (Node | string)[] {
    return values.flatMap((v, i) => [i ? ', ' : '', this.value(v)]).filter(x => x !== '');
  }
  private value(v: DataValue): Node {
    if ('iri' in v) return this.itemName(v);
    if (!('value' in v)) return el('span', { class: 'note' }, 'something with no name');
    if (v.datatype === XSD + 'boolean') return document.createTextNode(v.value === 'true' || v.value === '1' ? 'yes' : 'no');
    if (v.datatype === XSD + 'date' && /^\d{4}-\d\d-\d\d$/.test(v.value)) {
      const day = new Date(`${v.value}T00:00:00Z`);
      if (!Number.isNaN(day.getTime()))
        return el('time', { datetime: v.value }, day.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' }));
    }
    if (v.datatype === XSD + 'anyURI' && /^https?:\/\//i.test(v.value))
      return el('a', { href: v.value, rel: 'noopener noreferrer nofollow', target: '_blank' }, v.value);
    return el('span', { lang: v.language || false }, v.value);
  }

  // An item's page: its own facts, then what is linked to it, then the identifier and statements, folded.
  private page(term: Detail, told: ItemPage): Node[] {
    const out: (Node | null)[] = [];
    const of = told.classes[0];
    out.push(this.crumbs(of ? [[of.label, { view: 'table', class: of.iri }]] : [], told.label));
    if (told.classes.length) out.push(el('p', { class: 'eyebrow' }, ...told.classes.flatMap((c, i) => [i ? ', ' : '', this.className(c)])));
    out.push(el('h2', {}, told.label));
    if (term.note) out.push(el('p', { class: 'source-note', role: 'note' }, `Note: ${term.note}`));
    if (term.deprecated) out.push(el('p', { class: 'warning' }, 'Deprecated'));
    if (told.definition) out.push(el('p', { class: 'definition' }, told.definition));
    if (told.facts.length) out.push(el('dl', { class: 'facts' }, ...told.facts.flatMap(f => [el('dt', f.description ? { title: f.description } : {}, f.label),
      el('dd', {}, ...this.values(f.values), f.more ? el('span', { class: 'note' }, ` and ${count(f.more)} more, in the statements below`) : null)])));
    for (const section of told.linked) {
      const within = section.gatherings.map(g => this.gathering(told.iri, g, section.label ? 'h4' : 'h3'));
      out.push(section.label ? el('section', { class: 'linked-group' }, el('h3', {}, section.label), ...within) : el('div', { class: 'linked-group' }, ...within));
    }
    if (!told.facts.length && !told.linked.length) out.push(el('p', { class: 'note' }, 'This source says nothing more about it.'));
    out.push(this.context.files(term), this.asks(term.questions || []), this.context.edit(term));
    const web = /^https?:\/\//i.test(told.iri) && !term.statements.length;
    const statements = el('table', {}, el('caption', {}, 'Statements'), el('thead', {}, el('tr', {}, el('th', { scope: 'col' }, 'Property'), el('th', { scope: 'col' }, 'Value'))),
      el('tbody', {}, ...term.statements.map(s => el('tr', {}, el('th', { scope: 'row', title: s.predicate }, s.predicate_label),
        el('td', {}, s.iri ? this.itemName({ iri: s.iri, label: s.label || s.iri }) : el('span', { lang: s.language || false }, s.value ?? s.blank ?? ''))))));
    out.push(el('details', { class: 'raw' }, el('summary', {}, 'Identifier and statements'),
      el('p', { class: 'iri' }, web ? el('a', { href: told.iri, rel: 'noopener noreferrer nofollow', target: '_blank' }, told.iri) : told.iri),
      this.context.conformance(term), term.statements.length ? statements : null, ...this.context.annotations(term, () => void this.item(told.iri, false))));
    return out.filter((n): n is Node => !!n);
  }
  private gathering(iri: string, g: Gathering, level: 'h3' | 'h4'): HTMLElement {
    const mixed = new Set(g.items.map(i => i.kind)).size > 1;
    const entry = (i: LinkedItem) => el('li', {}, this.itemName(i), mixed && i.kind ? el('span', { class: 'note' }, ` ${i.kind}`) : null);
    const list = el('ul', { class: 'linked-items' }, ...g.items.map(entry));
    const box = el('section', { class: 'gathering', 'data-key': g.key }, el(level, g.description ? { title: g.description } : {}, g.label, el('span', { class: 'tally' }, ` ${count(g.total)}`)), list);
    if (g.items.length < g.total) {
      const more = el('button', { type: 'button', class: 'toggle' }, `Show more (${count(g.total - g.items.length)} left)`);
      more.addEventListener('click', async () => {
        more.disabled = true;
        try {
          const next = await api.linkedMore(iri, g.key, list.children.length);
          list.append(...next.items.map(entry));
          const left = next.total - list.children.length;
          if (left > 0 && next.items.length) { more.textContent = `Show more (${count(left)} left)`; more.disabled = false; } else more.remove();
        } catch (error) { more.replaceWith(el('p', { class: 'warning' }, String((error as Error).message || error))); }
      });
      box.append(more);
    }
    return box;
  }
}
