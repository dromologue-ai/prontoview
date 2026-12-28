// Editing a graph as things, their properties and their relationships (spec 017 GF-06 and GF-07), in words and not in
// addresses: the forms under a thing's details when its file, or a draft of it, can be changed. A property, a
// relationship, a class or another thing is chosen by the name it has here, or given by its full address. Each form makes
// one change, a set of whole statements to add and to remove, sent as every other change to the file is and undone alike.
// Every string from the source is put on the page with textContent or as an attribute value, never as markup.

import { api, Detail, Member, Offered, Part, Removal, SourceInfo, Statement, Triple } from './api';
import { el, plural } from './dom';

export interface GraphContext {
  send: (add: Triple[], remove: Triple[], note: string, focusAfter?: string) => Promise<void>;
  undo: () => Promise<void>;
  source: () => SourceInfo | undefined;
  /** What the addresses of new terms start with, where the thing in view does not say. */
  namespace: () => Promise<string>;
}

const RDF = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#', RDFS = 'http://www.w3.org/2000/01/rdf-schema#', XSD = 'http://www.w3.org/2001/XMLSchema#';
const TYPE = RDF + 'type', LANG_STRING = RDF + 'langString', STRING = XSD + 'string';
const NAMES = ['http://www.w3.org/2004/02/skos/core#prefLabel', RDFS + 'label', 'http://purl.org/dc/elements/1.1/title', 'http://purl.org/dc/terms/title',
  'http://xmlns.com/foaf/0.1/name', 'https://schema.org/name', 'http://schema.org/name'];
/** The kinds of value the forms offer: the word for each, its datatype, and what one must look like. */
const KINDS: { id: string; words: string; datatype: string; like?: RegExp; example?: string }[] = [
  { id: 'text', words: 'text', datatype: STRING },
  { id: 'whole', words: 'a whole number', datatype: XSD + 'integer', like: /^[+-]?\d+$/, example: '12' },
  { id: 'number', words: 'a number', datatype: XSD + 'decimal', like: /^[+-]?(\d+(\.\d*)?|\.\d+)$/, example: '1.5' },
  { id: 'date', words: 'a date', datatype: XSD + 'date', like: /^-?\d{4,}-\d\d-\d\d(Z|[+-]\d\d:\d\d)?$/, example: '2026-12-31' },
  { id: 'datetime', words: 'a date and time', datatype: XSD + 'dateTime', like: /^-?\d{4,}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|[+-]\d\d:\d\d)?$/, example: '2026-12-31T09:30:00Z' },
  { id: 'boolean', words: 'true or false', datatype: XSD + 'boolean', like: /^(true|false)$/, example: 'true' },
  { id: 'web', words: 'a web address, as a value', datatype: XSD + 'anyURI', like: /^[a-z][a-z0-9+.-]*:\S+$/i, example: 'https://example.org/' }];
const ADDRESS = /^[a-z][a-z0-9+.-]*:[^\s<>"{}|\\^`]*$/i;
/** An address a person typed in full, rather than a name with a colon in it. */
const isAddress = (text: string) => ADDRESS.test(text) && (/^[a-z][a-z0-9+.-]*:\/\//i.test(text) || /^(urn|mailto|tag|did|doi|tel):/i.test(text)) || /^_:\w+$/.test(text);
const pause = 150;

let serial = 0;
class Refused extends Error {}

/** A box to type a name in, with the names there are to choose from below it. Two things of one name are told apart by
 * their addresses. */
class Chooser {
  readonly input: HTMLInputElement;
  readonly holder: HTMLElement;
  readonly hint: HTMLElement;
  private readonly list: HTMLElement;
  private known = new Map<string, Member>();
  constructor(words: string, name: string, private readonly what: string, private readonly find: (text: string) => Promise<Member[]>, required = true, said = '') {
    const id = `graph-${name}-${++serial}`;
    this.list = el('datalist', { id: `${id}-list` });
    this.hint = el('span', { class: 'hint', id: `${id}-hint` }, said);
    this.input = el('input', { id, name, type: 'text', list: `${id}-list`, autocomplete: 'off', required, 'aria-describedby': `${id}-hint` });
    this.holder = el('div', { class: 'field' }, el('label', { for: id }, words), this.input, this.list, this.hint);
    let timer = 0;
    const ask = () => { window.clearTimeout(timer); timer = window.setTimeout(() => void this.offer(), pause); };
    this.input.addEventListener('input', ask);
    this.input.addEventListener('focus', ask);
  }
  private async offer(): Promise<Member[]> {
    const found = await this.find(this.input.value.trim()).catch(() => [] as Member[]);
    const shared = new Set(found.map(m => m.label).filter((label, i, all) => all.indexOf(label) !== i));
    this.known = new Map(found.map(m => [shared.has(m.label) ? `${m.label} (${m.iri})` : m.label, m]));
    this.list.replaceChildren(...[...this.known.keys()].map(words => el('option', { value: words })));
    return found;
  }
  /** What was chosen, by its name or its address; nothing when no name here is that one. */
  async chosen(): Promise<Member | null> {
    const text = this.input.value.trim();
    if (!text) return null;
    if (isAddress(text)) return { iri: text, label: text.replace(/^.*[#/]/, '') || text };
    if (!this.known.has(text)) await this.offer();
    const exact = this.known.get(text) || [...this.known.entries()].find(([words]) => words.toLowerCase() === text.toLowerCase())?.[1];
    if (!exact && [...this.known.values()].filter(m => m.label.toLowerCase() === text.toLowerCase()).length > 1)
      throw new Refused(`More than one ${this.what} is called ${text}: choose one from the list, which gives its address`);
    return exact || null;
  }
}

function camel(name: string, lower: boolean): string {
  const words = name.normalize('NFKD').replace(/\p{M}/gu, '').split(/[^\p{L}\p{N}]+/u).filter(Boolean);
  const joined = words.map((w, i) => (lower && !i ? w[0].toLowerCase() : w[0].toUpperCase()) + w.slice(1)).join('');
  return joined || 'term';
}
const spaceOf = (iri: string) => iri.replace(/[^#/]*$/, '');

/** The part of a statement that is its value, as a change names it. */
export function partOf(statement: Statement): Part {
  if (statement.iri || statement.blank) return { iri: (statement.iri || statement.blank)! };
  const value = statement.value ?? '';
  if (statement.language) return { value, language: statement.language };
  return statement.datatype && statement.datatype !== STRING && statement.datatype !== LANG_STRING ? { value, datatype: statement.datatype } : { value };
}
/** A statement the page shows, whole, as a change names it: in its named graph where it has one. */
export function tripleOf(subject: string, statement: Statement): Triple {
  return { subject: { iri: subject }, predicate: { iri: statement.predicate }, object: partOf(statement), ...(statement.graph ? { graph: { iri: statement.graph } } : {}) };
}

/** A form whose problems are said in it, beside what caused them, and which sends one change at a time. */
function graphForm(name: string, submit: string, make: () => Promise<void>, ...parts: (HTMLElement | null)[]): HTMLFormElement {
  const problem = el('p', { class: 'warning', role: 'alert', hidden: true }), button = el('button', { type: 'submit' }, submit);
  const form = el('form', { class: 'operation graph-form', 'aria-label': name }, ...parts.filter((p): p is HTMLElement => !!p), problem, button);
  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (button.disabled) return;
    problem.hidden = true; button.disabled = true;
    try { await make(); }
    catch (error) { problem.textContent = (error as Error).message; problem.hidden = false; }
    button.disabled = false;
  });
  return form;
}

/** The kind of a value, the value and its language: together, a literal. */
class ValueBox {
  readonly kind: HTMLSelectElement;
  readonly value: HTMLTextAreaElement;
  readonly language: HTMLInputElement;
  readonly parts: HTMLElement[];
  constructor(now?: Statement) {
    const id = `graph-value-${++serial}`;
    const datatype = now?.language ? STRING : now?.datatype === LANG_STRING ? STRING : now?.datatype || STRING;
    this.kind = el('select', { id: `${id}-kind`, name: 'kind' }, ...KINDS.map(k => el('option', { value: k.id }, k.words)));
    const known = KINDS.find(k => k.datatype === datatype);
    if (!known) this.kind.append(el('option', { value: datatype }, `as it is now (${datatype.replace(/^.*[#/]/, '')})`));
    this.kind.value = known?.id ?? datatype;
    this.value = el('textarea', { id, name: 'value', rows: 2, required: true });
    this.value.value = now?.value ?? '';
    this.language = el('input', { id: `${id}-language`, name: 'language', type: 'text', size: 6, autocomplete: 'off' });
    this.language.value = now?.language || '';
    const spoken = el('div', { class: 'field' }, el('label', { for: `${id}-language` }, 'Language of the text, such as en (optional)'), this.language);
    this.parts = [el('div', { class: 'field' }, el('label', { for: `${id}-kind` }, 'The value is'), this.kind),
                  el('div', { class: 'field' }, el('label', { for: id }, 'Value'), this.value), spoken];
    const show = () => { spoken.hidden = this.kind.value !== 'text'; };
    this.kind.addEventListener('change', show); show();
  }
  set datatype(datatype: string | null) {
    const known = KINDS.find(k => k.datatype === datatype);
    if (known) { this.kind.value = known.id; this.kind.dispatchEvent(new Event('change')); }
  }
  part(): Part {
    const kind = KINDS.find(k => k.id === this.kind.value), language = this.language.value.trim();
    const value = kind?.id === 'text' ? this.value.value : this.value.value.trim();
    if (!value.trim()) throw new Refused('Give the value');
    if (kind?.like && !kind.like.test(value)) throw new Refused(`This is not ${kind.words}, such as ${kind.example}`);
    if (kind?.id === 'text') {
      if (language && !/^[a-z]{1,8}(-[a-z0-9]{1,8})*$/i.test(language)) throw new Refused('Give the language by its code, such as en or fr');
      return language ? { value, language } : { value };
    }
    return { value, datatype: kind ? kind.datatype : this.kind.value };
  }
}

/** Which named graph a new statement goes in, offered only for a file that can hold more than one. */
class GraphBox {
  readonly holder: HTMLElement | null;
  private readonly select?: HTMLSelectElement;
  private readonly fresh?: HTMLInputElement;
  constructor(source: SourceInfo | undefined, own: string | undefined) {
    if (!source?.graphed) { this.holder = null; return; }
    const id = `graph-in-${++serial}`;
    const graphs = [...new Set([...(source.graphs || []), ...(own ? [own] : [])])];
    this.select = el('select', { id, name: 'graph' }, el('option', { value: '' }, 'the default graph, which has no name'),
      ...graphs.map(g => el('option', { value: g }, g)), el('option', { value: 'new' }, 'a new named graph'));
    this.select.value = own || '';
    this.fresh = el('input', { id: `${id}-new`, type: 'text', name: 'new-graph', autocomplete: 'off' });
    const naming = el('div', { class: 'field', hidden: true }, el('label', { for: `${id}-new` }, 'Address of the new graph'), this.fresh);
    this.select.addEventListener('change', () => { naming.hidden = this.select!.value !== 'new'; });
    this.holder = el('div', { class: 'graph-in' }, el('label', { for: id }, 'In the graph'), this.select, naming);
  }
  put(statements: Triple[]): Triple[] {
    let graph = this.select?.value || '';
    if (graph === 'new') {
      graph = this.fresh!.value.trim();
      if (!isAddress(graph)) throw new Refused('Give the new graph a full address, such as https://example.org/my-graph');
    }
    return graph ? statements.map(s => ({ ...s, graph: { iri: graph } })) : statements;
  }
}

/** What to show once a thing has gone: something that led to it, else something it led to, else whatever comes first. */
function neighbour(term: Detail, found: Removal): string {
  const address = (part: Part) => ('iri' in part ? part.iri : 'blank' in part ? `_:${(part as { blank: string }).blank}` : '');
  const others = [...found.remove.slice(found.about, found.about + found.leading).map(s => address(s.subject)),
                  ...term.statements.filter(s => s.predicate !== TYPE && s.iri && !s.iri.startsWith('_:')).map(s => s.iri!)];
  return others.find(iri => iri && iri !== term.iri) || '';
}
const cut = (text: string) => (text.length > 60 ? `${text.slice(0, 59)}\u2026` : text);

export class GraphEditor {
  private readonly offered: Promise<Offered>;
  constructor(private readonly context: GraphContext) {
    this.offered = api.offered().catch(() => ({ properties: [], classes: [] }));
  }

  private property(words: string, leads: 'thing' | 'value', after?: (datatype: string | null) => void): { box: Chooser; read: (near: string) => Promise<Member> } {
    const box = new Chooser(words, 'property', leads === 'thing' ? 'relationship' : 'property', async text => {
      const all = (await this.offered).properties.filter(p => p.leads_to === null || p.leads_to === leads), at = text.toLowerCase();
      return all.filter(p => p.label.toLowerCase().includes(at)).slice(0, 200);
    }, true, 'Choose one used here, or type a new name or a full address.');
    if (after) box.input.addEventListener('change', async () => {
      const chosen = await box.chosen().catch(() => null);
      if (chosen) after((await this.offered).properties.find(p => p.iri === chosen.iri)?.datatype ?? null);
    });
    return { box, read: async near => {
      const text = box.input.value.trim();
      // One used here for the other kind of value is still the one meant, not a new one of the same name.
      const chosen = await box.chosen() || (await this.offered).properties.find(p => p.label.toLowerCase() === text.toLowerCase());
      if (chosen) return chosen;
      if (!text) throw new Refused(leads === 'thing' ? 'Say what the relationship is' : 'Say which property it is');
      return { iri: await this.space((await this.offered).properties.map(p => p.iri), near) + camel(text, true), label: text };
    } };
  }
  // What the address of a new property or class starts with: what most of those here that are not a common vocabulary's do.
  private async space(like: string[], near: string): Promise<string> {
    const counts = new Map<string, number>();
    for (const iri of like) if (!/^https?:\/\/(www\.w3\.org|purl\.org|xmlns\.com|schema\.org)\//.test(iri)) counts.set(spaceOf(iri), (counts.get(spaceOf(iri)) || 0) + 1);
    const most = [...counts.entries()].sort((a, b) => b[1] - a[1])[0]?.[0];
    return most || (near.startsWith('_:') ? '' : spaceOf(near)) || this.context.namespace();
  }
  private thing(words: string, required = true): Chooser {
    return new Chooser(words, 'thing', 'thing', async text => (text ? (await api.search(text, 'data')).results : (await api.table('', 0, '', 'data')).rows.slice(0, 12)),
                       required, 'Type part of its name and choose it, or give a full address.');
  }
  private async other(box: Chooser): Promise<Member> {
    const found = await box.chosen();
    if (!found) throw new Refused(`Nothing here is called ${box.input.value.trim()}. Add it first, or give its full address`);
    return found;
  }

  /** The buttons at the end of a statement's row: change it, or take it away. */
  row(term: Detail, statement: Statement, row: HTMLElement): HTMLElement {
    const said = `${statement.predicate_label}: ${cut(statement.label || statement.value || statement.iri || 'a list')}`;
    const link = !!(statement.iri || statement.blank), own = tripleOf(term.iri, statement);
    const remove = el('button', { type: 'button', class: 'remove', 'aria-label': `Remove ${said}` }, 'Remove');
    remove.addEventListener('click', async () => {
      remove.disabled = true;
      await this.context.send([], await this.going(term.iri, statement, own), `Remove ${said}`);
      remove.disabled = false;
    });
    const cell = el('td', { class: 'row-actions' });
    if (!statement.blank) {
      const edit = el('button', { type: 'button', class: 'change', 'aria-label': `Change ${said}`, 'aria-expanded': 'false' }, 'Change');
      let open: HTMLElement | null = null;
      edit.addEventListener('click', () => {
        edit.setAttribute('aria-expanded', String(!open));
        if (open) { open.remove(); open = null; return; }
        open = el('tr', { class: 'row-change' }, el('td', { colspan: 3 }, this.changing(term, statement, own, said, link)));
        row.after(open);
        open.querySelector<HTMLElement>('input, textarea')?.focus();
      });
      cell.append(edit, ' ');
    }
    cell.append(remove);
    return cell;
  }
  // A thing with no name that only this relationship leads to goes with it, or it would be left with nothing to say whose it is.
  private async going(iri: string, statement: Statement, own: Triple): Promise<Triple[]> {
    const to = statement.iri || statement.blank || '';
    return to.startsWith('_:') ? (await api.removal(iri, statement.predicate, to)).remove : [own];
  }
  private changing(term: Detail, statement: Statement, own: Triple, said: string, link: boolean): HTMLElement {
    if (!link) {
      const value = new ValueBox(statement);
      return graphForm(`Change ${said}`, 'Save the change', () => this.swap(own, value.part(), async () => [own], `Change ${statement.predicate_label}`), ...value.parts);
    }
    const box = statement.predicate === TYPE ? this.classBox('The class it belongs to', true) : this.thing('What it leads to');
    box.input.value = statement.iri!.startsWith('_:') ? statement.iri! : statement.label || statement.iri!;
    box.input.addEventListener('focus', () => box.input.select(), { once: true });
    return graphForm(`Change ${said}`, 'Save the change', async () => {
      const to = statement.predicate === TYPE ? await this.classOf(box, term.iri) : await this.other(box);
      await this.swap(own, { iri: to.iri }, () => this.going(term.iri, statement, own), `Change ${statement.predicate_label}`);
    }, box.holder);
  }
  private async swap(own: Triple, object: Part, going: () => Promise<Triple[]>, note: string) {
    if (JSON.stringify(object) === JSON.stringify(own.object)) throw new Refused('It is the same as before');
    await this.context.send([{ ...own, object }], await going(), note);
  }
  private classBox(words: string, required: boolean): Chooser {
    return new Chooser(words, 'class', 'class', async text => (await this.offered).classes.filter(c => c.label.toLowerCase().includes(text.toLowerCase())).slice(0, 200),
                       required, 'Choose one, or type a new name or a full address.');
  }
  private async classOf(box: Chooser, near: string): Promise<Member> {
    const chosen = await box.chosen(), text = box.input.value.trim();
    return chosen || { iri: await this.space((await this.offered).classes.map(c => c.iri), near) + camel(text, false), label: text };
  }

  /** The forms that change the graph round a thing: give it a property, relate it, add another thing, or remove it. */
  forms(term: Detail): HTMLElement[] {
    const source = this.context.source(), own = (term.statements.find(s => s.predicate === TYPE) || term.statements[0])?.graph;
    const section = (cls: string, title: string, form: () => HTMLElement) => {
      const details = el('details', { class: cls }, el('summary', {}, title));
      // A form is made when it is first opened, so a page of details asks for nothing it does not show.
      details.addEventListener('toggle', () => { if (details.open && !details.querySelector('form')) { details.append(form()); details.querySelector<HTMLElement>('input, textarea, select')?.focus(); } });
      return details;
    };
    const undo = el('button', { type: 'button', class: 'secondary' }, 'Undo the last change');
    undo.addEventListener('click', () => void this.context.undo());
    return [el('h3', {}, source?.draft ? 'Change this draft' : 'Change this graph'),
      el('p', { class: 'note' }, source?.draft ? 'Changes are kept in this browser at once, with a history you can undo.'
        : source?.github ? 'Changes are kept in your copy, with a history you can undo, until you submit them to the owner. Only the statements you change are sent.'
        : source?.database ? 'Changes are kept in your copy, with a history you can undo, until you save them to the database, from the first button of the bar. Only the statements you change are sent.'
        : 'Changes are written to the file at once, with a history you can undo. Everything else in the file is left as it was.'),
      section('add-property', 'Add a property', () => this.addProperty(term, source, own)),
      section('add-relationship', 'Relate it to another thing', () => this.relate(term, source, own)),
      section('add-thing', 'Add another thing', () => this.addThing(term, source, own)),
      this.removing(term), undo];
  }
  private addProperty(term: Detail, source: SourceInfo | undefined, own: string | undefined): HTMLElement {
    const value = new ValueBox(), graph = new GraphBox(source, own);
    const property = this.property('Property, such as \u201cdate of birth\u201d', 'value', datatype => { value.datatype = datatype; });
    return graphForm('Add a property', 'Add the property', async () => {
      const p = await property.read(term.iri);
      await this.context.send(graph.put([{ subject: { iri: term.iri }, predicate: { iri: p.iri }, object: value.part() }]), [], `Add ${p.label}`);
    }, property.box.holder, ...value.parts, graph.holder);
  }
  private relate(term: Detail, source: SourceInfo | undefined, own: string | undefined): HTMLElement {
    const property = this.property('Relationship, such as \u201cworks for\u201d', 'thing'), to = this.thing('The thing it leads to'), graph = new GraphBox(source, own);
    return graphForm('Relate it to another thing', 'Add the relationship', async () => {
      const other = await this.other(to), p = await property.read(term.iri);
      await this.context.send(graph.put([{ subject: { iri: term.iri }, predicate: { iri: p.iri }, object: { iri: other.iri } }]), [], `Add ${p.label} to ${cut(other.label)}`);
    }, property.box.holder, to.holder, graph.holder);
  }
  /** For a graph with nothing in it: the form that adds the first thing, open. */
  first(): HTMLElement[] {
    const undo = el('button', { type: 'button', class: 'secondary' }, 'Undo the last change');
    undo.addEventListener('click', () => void this.context.undo());
    return [this.addThing(null, this.context.source(), undefined), undo];
  }
  // `term` is the thing in view, which the new one may be related to. Where that is the graph's own description of itself,
  // the new thing takes neither its address nor its way of naming.
  private addThing(term: Detail | null, source: SourceInfo | undefined, own: string | undefined): HTMLElement {
    const beside = term && term.iri !== source?.dataset ? term : null, words = term ? 'Add another thing' : 'Add the first thing';
    const id = `graph-new-${++serial}`, graph = new GraphBox(source, own);
    const name = el('input', { id, name: 'name', type: 'text', required: true, autocomplete: 'off' });
    const of = this.classBox('Its class (optional)', false);
    const address = el('input', { id: `${id}-iri`, name: 'iri', type: 'text', autocomplete: 'off', 'aria-describedby': `${id}-hint` });
    const joined = this.property(`How ${cut(term?.label || '')} relates to it (optional)`, 'thing');
    joined.box.input.required = false;
    return graphForm(words, 'Add the thing', async () => {
      const label = name.value.trim(), typed = address.value.trim();
      if (!label) throw new Refused('Give it a name');
      if (typed && !isAddress(typed)) throw new Refused('Give its full address, such as https://example.org/things/my-thing, or leave it empty');
      const base = !beside || beside.iri.startsWith('_:') ? await this.context.namespace() : spaceOf(beside.iri);
      const iri = typed || base + (label.normalize('NFKD').replace(/\p{M}/gu, '').replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-|-$/g, '').toLowerCase() || 'thing');
      if ((await api.removal(iri)).about) throw new Refused(`There is already something at ${iri}. Give the new one an address of its own`);
      const cls = of.input.value.trim() ? await this.classOf(of, iri) : null;
      const via = term && joined.box.input.value.trim() ? await joined.read(term.iri) : null;
      // It is named as the thing beside it is, by the same property, so a graph keeps to one way of naming.
      const like = beside?.statements.find(s => NAMES.includes(s.predicate) && s.value !== undefined);
      const named = like?.predicate || (beside ? (await this.offered).properties.find(p => NAMES.includes(p.iri))?.iri : '') || RDFS + 'label';
      const say = (predicate: string, object: Part): Triple => ({ subject: { iri }, predicate: { iri: predicate }, object });
      await this.context.send(graph.put([...(cls ? [say(TYPE, { iri: cls.iri })] : []), say(named, like?.language ? { value: label, language: like.language } : { value: label }),
        ...(term && via ? [{ subject: { iri: term.iri }, predicate: { iri: via.iri }, object: { iri } }] : [])]), [], `Add ${cut(label)}`, iri);
    }, el('div', { class: 'field' }, el('label', { for: id }, 'Name'), name), of.holder, term ? joined.box.holder : null,
       el('div', { class: 'field' }, el('label', { for: `${id}-iri` }, 'Address (optional)'), address,
          el('span', { class: 'hint', id: `${id}-hint` }, 'Made from the name when left empty.')), graph.holder);
  }
  // Removing a thing says first what goes with it, and is a second press.
  private removing(term: Detail): HTMLElement {
    const details = el('details', { class: 'remove-thing' }, el('summary', {}, 'Remove this thing'));
    const say = (found: Removal) => {
      const parts = [plural(found.about, 'statement') + ' about it'];
      if (found.leading) parts.push(`${plural(found.leading, 'relationship')} that ${found.leading === 1 ? 'leads' : 'lead'} to it`);
      if (found.within) parts.push(`${plural(found.within, 'statement')} about things with no name that only it leads to`);
      const words = parts.length > 1 ? `${parts.slice(0, -1).join(', ')} and ${parts[parts.length - 1]}` : parts[0];
      return `This removes ${words}.${found.listed ? ` It stays in ${plural(found.listed, 'list')} that ${found.listed === 1 ? 'names' : 'name'} it.` : ''}`;
    };
    details.addEventListener('toggle', async () => {
      if (!details.open) { details.querySelectorAll(':scope > :not(summary)').forEach(n => n.remove()); return; }
      const told = el('p', { role: 'status' }, 'Looking at what would go\u2026');
      details.append(told);
      try {
        const found = await api.removal(term.iri);
        if (!details.open) return;
        told.textContent = say(found);
        const go = el('button', { type: 'button', class: 'remove' }, `Remove ${cut(term.label)}`);
        go.addEventListener('click', async () => { go.disabled = true; await this.context.send([], found.remove, `Remove ${cut(term.label)}`, neighbour(term, found)); go.disabled = false; });
        details.append(go);
      } catch (error) { told.textContent = (error as Error).message; }
    });
    return details;
  }
}
