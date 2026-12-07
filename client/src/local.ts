// Drafts: vocabularies, taxonomies and ontologies a person makes or opens in the page itself, kept in this browser.
// A draft answers the same questions as a source on the server (overview, search, table, tree, focus, term, map,
// changes) in the same shapes, so every view and every form works on it alike, on the hosted site as well as locally.
// Nothing about a draft is sent anywhere: it lives in the browser's local storage until the person downloads it as Turtle.
// Drafts are meant to be small (thousands of statements, not millions), so each answer is worked out afresh.

import N3Parser from 'n3/src/N3Parser';
import N3Writer from 'n3/src/N3Writer';
import F from 'n3/src/N3DataFactory';
import type { Node, RuleStatement } from './rules';
import type { Brief, Detail, Focus, Group, Member, Range, Row, SourceInfo, Statement, Triple, Part, ShapeBrief } from './api';

export type Kind = 'ontology' | 'vocabulary' | 'taxonomy';
interface Change { number: number; at: string; note: string; before: RuleStatement[] }
interface Draft { id: string; title: string; kind: Kind; namespace: string; description: string; statements: RuleStatement[];
                  revision: number; history: Change[] }

const RDF = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#', RDFS = 'http://www.w3.org/2000/01/rdf-schema#';
const OWL = 'http://www.w3.org/2002/07/owl#', SKOS = 'http://www.w3.org/2004/02/skos/core#', SH = 'http://www.w3.org/ns/shacl#';
const DCT = 'http://purl.org/dc/terms/', XSD = 'http://www.w3.org/2001/XMLSchema#', PROV = 'http://www.w3.org/ns/prov#';
const PRONTO = 'https://dromologue.ai/ns/pronto#';
const TYPE = RDF + 'type';
// As the server's index reads them (src/prontoview/index.py): labels, synonyms and definitions in order of preference.
const LABELS = [SKOS + 'prefLabel', RDFS + 'label', 'http://purl.org/dc/elements/1.1/title', DCT + 'title'];
const SYNONYMS = [SKOS + 'altLabel', SKOS + 'hiddenLabel', 'http://www.geneontology.org/formats/oboInOwl#hasExactSynonym',
  'http://www.geneontology.org/formats/oboInOwl#hasRelatedSynonym', SKOS + 'notation'];
const DEFINITIONS = [SKOS + 'definition', 'http://purl.obolibrary.org/obo/IAO_0000115', PRONTO + 'definition', RDFS + 'comment',
  DCT + 'description', PRONTO + 'questionText'];
const HIERARCHY: [string, boolean][] = [[RDFS + 'subClassOf', true], [RDFS + 'subPropertyOf', true], [SKOS + 'broader', true],
  [SKOS + 'narrower', false], [PRONTO + 'containsPractice', false], [PRONTO + 'hasTest', false]];
const PROVENANCE = [PROV, DCT + 'source', DCT + 'created', DCT + 'creator', DCT + 'modified', OWL + 'versionInfo'];
const HEADERS = [OWL + 'Ontology', SKOS + 'ConceptScheme'];
const PREFIXES: Record<string, string> = { rdf: RDF, rdfs: RDFS, owl: OWL, skos: SKOS, sh: SH, xsd: XSD, dcterms: DCT };
const GROUP_LIMIT = 10, DEPTH_LIMIT = 3, PAGE = 200, HISTORY = 50;
const STORE = 'prontoview.drafts.v1';

export const DRAFT = 'draft:';
export function isDraft(source: string): boolean { return source.startsWith(DRAFT); }

function namespaceOf(iri: string): string {
  for (const mark of ['#', '/', ':']) { const cut = iri.lastIndexOf(mark); if (cut > 0 && cut < iri.length - 1) return iri.slice(0, cut + 1); }
  return iri;
}
function local(iri: string): string { return iri.slice(namespaceOf(iri).length) || iri; }
function naturalKey(label: string): string { return label.toLocaleLowerCase('en-GB').replace(/\d+/g, d => d.padStart(12, '0')); }
const keyOf = (n: Node) => n.iri ?? n.blank ?? '';
const same = (a: Node, b: Node) => a.iri === b.iri && a.blank === b.blank && a.value === b.value && (a.language || null) === (b.language || null)
  && ((a.value === undefined) || (a.datatype || XSD + 'string') === (b.datatype || XSD + 'string'));
const sameStatement = (a: RuleStatement, b: RuleStatement) => a.p === b.p && same(a.s, b.s) && same(a.o, b.o);

// The drafts in this browser. Reading never fails: storage that is missing or unreadable is an empty list.
function load(): Draft[] {
  try { const kept = JSON.parse(localStorage.getItem(STORE) || '[]'); return Array.isArray(kept) ? kept : []; } catch { return []; }
}
function save(drafts: Draft[]) {
  try { localStorage.setItem(STORE, JSON.stringify(drafts)); }
  catch { throw new Error('This browser has no room left to keep the draft. Download it as Turtle to keep it.'); }
}
function find(source: string): Draft {
  const draft = load().find(d => DRAFT + d.id === source);
  if (!draft) throw new Error('That draft is no longer kept in this browser');
  return draft;
}
function update(draft: Draft) { save(load().map(d => (d.id === draft.id ? draft : d))); cache.delete(draft.id); }

// One term's place in the draft, worked out once per revision.
interface Term { iri: string; label: string; labelled: boolean; kind: string | null; definition: string | null; synonyms: string[];
                 deprecated: boolean; parents: Set<string>; children: Set<string>; out: number; inn: number }
class Graph {
  terms = new Map<string, Term>();
  bySubject = new Map<string, RuleStatement[]>();
  byObject = new Map<string, RuleStatement[]>();
  constructor(readonly statements: RuleStatement[]) {
    const term = (iri: string) => {
      let found = this.terms.get(iri);
      if (!found) {
        found = { iri, label: local(iri), labelled: false, kind: null, definition: null, synonyms: [], deprecated: false, parents: new Set(),
                  children: new Set(), out: 0, inn: 0 };
        this.terms.set(iri, found);
      }
      return found;
    };
    const rank = new Map<string, number>(), definitionRank = new Map<string, number>();
    const hierarchy = new Map(HIERARCHY);
    for (const st of statements) {
      const s = keyOf(st.s);
      if (!this.bySubject.has(s)) this.bySubject.set(s, []);
      this.bySubject.get(s)!.push(st);
      if (st.o.iri || st.o.blank) {
        const o = keyOf(st.o);
        if (!this.byObject.has(o)) this.byObject.set(o, []);
        this.byObject.get(o)!.push(st);
      }
      term(st.p);
      if (!st.s.iri) continue;
      const subject = term(st.s.iri);
      subject.out++;
      if (st.o.iri) {
        const object = term(st.o.iri);
        object.inn++;
        if (st.p === TYPE && !subject.kind) subject.kind = st.o.iri;
        const childIsSubject = hierarchy.get(st.p);
        if (childIsSubject !== undefined && st.o.iri !== st.s.iri) {
          const [child, parent] = childIsSubject ? [subject, object] : [object, subject];
          child.parents.add(parent.iri); parent.children.add(child.iri);
        }
      } else if (st.o.value !== undefined) {
        const english = !st.o.language || st.o.language.startsWith('en');
        const at = LABELS.indexOf(st.p);
        if (at >= 0 && (!subject.labelled || at * 2 + (english ? 0 : 1) < (rank.get(subject.iri) ?? 99))) {
          subject.label = st.o.value; subject.labelled = true; rank.set(subject.iri, at * 2 + (english ? 0 : 1));
        }
        if (SYNONYMS.includes(st.p)) subject.synonyms.push(st.o.value);
        const d = DEFINITIONS.indexOf(st.p);
        if (d >= 0 && d < (definitionRank.get(subject.iri) ?? 99)) { subject.definition = st.o.value; definitionRank.set(subject.iri, d); }
        if (st.p === OWL + 'deprecated' && st.o.value === 'true') subject.deprecated = true;
      }
    }
  }
  sorted(iris: Iterable<string>): Term[] {
    return [...iris].map(i => this.terms.get(i)!).filter(Boolean)
      .sort((a, b) => naturalKey(a.label).localeCompare(naturalKey(b.label)) || a.iri.localeCompare(b.iri));
  }
  brief(t: Term): Brief { return { iri: t.iri, label: t.label, kind: t.kind, namespace: namespaceOf(t.iri), children: t.children.size, deprecated: t.deprecated }; }
  get(iri: string): Term { const t = this.terms.get(iri); if (!t) throw new Error('There is no such term in this draft'); return t; }
  size(iri: string, seen = new Set<string>()): number {
    if (seen.has(iri)) return 0;
    seen.add(iri);
    let total = 1;
    for (const child of this.get(iri).children) total += this.size(child, seen);
    return total;
  }
}
const cache = new Map<string, { revision: number; graph: Graph }>();
function graphOf(draft: Draft): Graph {
  const kept = cache.get(draft.id);
  if (kept && kept.revision === draft.revision) return kept.graph;
  const graph = new Graph(draft.statements);
  cache.set(draft.id, { revision: draft.revision, graph });
  return graph;
}

function header(graph: Graph): string | null {
  for (const st of graph.statements) if (st.p === TYPE && st.s.iri && HEADERS.includes(st.o.iri || '')) return st.s.iri;
  return null;
}

// Reading and writing Turtle with N3.js.
function node(term: N3Term): Node {
  if (term.termType === 'NamedNode') return { iri: term.value };
  if (term.termType === 'BlankNode') return { blank: `_:${term.value}` };
  return { value: term.value, language: term.language || null, datatype: term.datatype?.value || null };
}
export function parse(text: string, base = 'https://example.org/'): RuleStatement[] {
  const quads = new N3Parser({ baseIRI: base }).parse(text);
  return quads.map(q => ({ s: node(q.subject), p: q.predicate.value, o: node(q.object) }));
}
function term(n: Node) {
  if (n.iri) return F.namedNode(n.iri);
  if (n.blank) return F.blankNode(n.blank.replace(/^_:/, ''));
  return F.literal(n.value ?? '', n.language || (n.datatype && n.datatype !== XSD + 'string' ? F.namedNode(n.datatype) : undefined));
}
export function turtle(source: string): Promise<{ name: string; text: string }> {
  const draft = find(source);
  const writer = new N3Writer({ prefixes: { '': draft.namespace, ...PREFIXES } });
  for (const st of draft.statements) writer.addQuad(F.quad(term(st.s), F.namedNode(st.p), term(st.o)));
  return new Promise((resolve, reject) => writer.end((error, text) => (error ? reject(error) : resolve({ name: draft.id, text }))));
}

// The drafts as sources, for the source picker.
export function sources(): SourceInfo[] {
  return load().map(d => {
    const graph = graphOf(d);
    return { name: DRAFT + d.id, pronto: false, editable: false, file_editable: true, draft: true, triples: d.statements.length,
             terms: [...graph.terms.values()].filter(t => t.out > 0).length, title: d.title, description: d.description || null, kind: d.kind };
  });
}

const IRI = /^[a-z][a-z0-9+.-]*:[^\s<>"{}|\\^`]*$/i;
function id(title: string): string {
  const stem = title.normalize('NFKD').replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-|-$/g, '').toLowerCase().slice(0, 48) || 'draft';
  const taken = new Set(load().map(d => d.id));
  let made = stem;
  for (let n = 2; taken.has(made); n++) made = `${stem}-${n}`;
  return made;
}

// A new, empty draft: the header that names it, and nothing else.
export function create(body: Record<string, unknown>): { accepted: boolean; refusal?: string; source?: string } {
  const title = String(body.title ?? '').split(/\s+/).join(' ').trim(), kind = String(body.kind ?? '') as Kind;
  const namespace = String(body.namespace ?? '').trim(), description = String(body.description ?? '').split(/\s+/).join(' ').trim();
  if (!title) return { accepted: false, refusal: 'Give it a title' };
  if (!['ontology', 'vocabulary', 'taxonomy'].includes(kind)) return { accepted: false, refusal: 'Choose a vocabulary, a taxonomy or an ontology' };
  if (!IRI.test(namespace) || !/[#/]$/.test(namespace)) return { accepted: false, refusal: 'Give the namespace as a full IRI ending in # or /, such as https://example.org/my-terms#' };
  const self = { iri: namespace.replace(/[#/]$/, '') };
  const statements: RuleStatement[] = [
    { s: self, p: TYPE, o: { iri: kind === 'ontology' ? OWL + 'Ontology' : SKOS + 'ConceptScheme' } },
    { s: self, p: DCT + 'title', o: { value: title, language: 'en' } }];
  if (description) statements.push({ s: self, p: DCT + 'description', o: { value: description, language: 'en' } });
  const draft: Draft = { id: id(title), title, kind, namespace, description, statements, revision: 1, history: [] };
  save([...load(), draft]);
  return { accepted: true, source: DRAFT + draft.id };
}

// A file the person opens from their own computer becomes a draft. Its kind is read from it as the server reads one.
export function open(name: string, text: string): { accepted: boolean; refusal?: string; source?: string } {
  let statements: RuleStatement[];
  try { statements = parse(text, `file:///${encodeURIComponent(name)}`); }
  catch (error) { return { accepted: false, refusal: `It could not be read as Turtle: ${(error as Error).message}` }; }
  if (!statements.length) return { accepted: false, refusal: 'The file holds no statements' };
  const graph = new Graph(statements);
  const top = header(graph);
  const titled = top ? graph.terms.get(top) : undefined;
  const kinds = new Map<string, number>();
  for (const t of graph.terms.values()) if (t.kind) kinds.set(t.kind, (kinds.get(t.kind) || 0) + 1);
  const classes = (kinds.get(OWL + 'Class') || 0) + (kinds.get(RDFS + 'Class') || 0);
  const concepts = kinds.get(SKOS + 'Concept') || 0;
  const broader = statements.filter(st => st.p === SKOS + 'broader' || st.p === SKOS + 'narrower').length;
  const kind: Kind = classes === 0 && (concepts > 0 || kinds.has(SKOS + 'ConceptScheme')) ? (broader >= 2 && broader * 2 >= concepts ? 'taxonomy' : 'vocabulary') : 'ontology';
  const counts = new Map<string, number>();
  for (const st of statements) if (st.s.iri) counts.set(namespaceOf(st.s.iri), (counts.get(namespaceOf(st.s.iri)) || 0) + 1);
  const common = [...counts.entries()].sort((a, b) => b[1] - a[1])[0]?.[0] || 'https://example.org/terms#';
  const namespace = top ? (/[#/]$/.test(top) ? top : `${top}#`) : common;
  const title = titled?.labelled ? titled.label : name.replace(/\.[^.]+$/, '');
  const draft: Draft = { id: id(title), title, kind, namespace, description: titled?.definition || '', statements, revision: 1, history: [] };
  save([...load(), draft]);
  return { accepted: true, source: DRAFT + draft.id };
}

export function remove(source: string) { save(load().filter(d => DRAFT + d.id !== source)); }

// A change: whole statements added and removed against the revision it was read at, refused as the server refuses one.
function asNode(part: Part, where: string): Node {
  if ('iri' in part) {
    if (!IRI.test(part.iri)) throw new Error(`The ${where} is not a full IRI: ${part.iri}`);
    return { iri: part.iri };
  }
  return { value: String(part.value), language: part.language || null,
           datatype: part.language ? RDF + 'langString' : part.datatype || XSD + 'string' };
}
function asStatement(t: Triple): RuleStatement {
  if (!('iri' in t.subject) || !('iri' in t.predicate)) throw new Error('A statement\'s subject and property must be IRIs');
  return { s: asNode(t.subject, 'subject'), p: asNode(t.predicate, 'property').iri!, o: asNode(t.object, 'value') };
}
export function change(source: string, path: string, body: Record<string, unknown>): { accepted: boolean; refusal?: string; revision?: string; number?: number } {
  const draft = find(source);
  if (String(body.base_revision) !== String(draft.revision))
    return { accepted: false, refusal: 'The draft changed since it was read; read it again and retry' };
  if (path === 'undo') {
    const last = draft.history.pop();
    if (!last) return { accepted: false, refusal: 'There is no change to undo' };
    draft.statements = last.before;
  } else {
    let add: RuleStatement[], remove: RuleStatement[];
    try { add = ((body.add as Triple[]) || []).map(asStatement); remove = ((body.remove as Triple[]) || []).map(asStatement); }
    catch (error) { return { accepted: false, refusal: (error as Error).message }; }
    if (!add.length && !remove.length) return { accepted: false, refusal: 'The change adds and removes nothing' };
    for (const st of remove) if (!draft.statements.some(x => sameStatement(x, st))) return { accepted: false, refusal: 'A statement to remove is not in the draft' };
    const kept = draft.statements.filter(x => !remove.some(st => sameStatement(x, st)));
    for (const st of add) if (kept.some(x => sameStatement(x, st))) return { accepted: false, refusal: 'A statement to add is already in the draft' };
    const number = (draft.history[draft.history.length - 1]?.number || 0) + 1;
    draft.history.push({ number, at: new Date().toISOString(), note: String(body.note || ''), before: draft.statements });
    draft.history = draft.history.slice(-HISTORY);
    draft.statements = [...kept, ...add];
  }
  draft.revision += 1;
  const top = header(new Graph(draft.statements));
  if (top) { const g = new Graph(draft.statements), t = g.terms.get(top); if (t?.labelled) draft.title = t.label; draft.description = t?.definition || draft.description; }
  update(draft);
  return { accepted: true, revision: String(draft.revision), number: draft.history.length };
}

// The read-only answers, in the server's shapes (src/prontoview/views.py).
function ranges(members: Member[], start: number, end: number): Range[] {
  const step = Math.max(GROUP_LIMIT, Math.ceil((end - start) / GROUP_LIMIT));
  const out: Range[] = [];
  for (let first = start; first < end; first += step) {
    const last = Math.min(first + step, end) - 1;
    const range: Range = { label: first === last ? members[first].label : `${members[first].label} to ${members[last].label}`,
                           start: first, end: last + 1, count: last + 1 - first };
    if (range.count > GROUP_LIMIT) range.open = true;
    out.push(range);
  }
  return out;
}
function members(graph: Graph, iri: string, predicate: string, direction: 'in' | 'out'): Member[] {
  const found = direction === 'out'
    ? (graph.bySubject.get(iri) || []).filter(st => st.p === predicate && st.o.iri).map(st => st.o.iri!)
    : (graph.byObject.get(iri) || []).filter(st => st.p === predicate && st.s.iri).map(st => st.s.iri!);
  return graph.sorted(new Set(found)).map(t => ({ iri: t.iri, label: t.label }));
}
function rules(graph: Graph, iri: string, types: string[]) {
  const own = graph.bySubject.get(iri) || [];
  const isShape = own.some(st => (st.p === TYPE && [SH + 'NodeShape', SH + 'PropertyShape'].includes(st.o.iri || '')) || st.p === SH + 'property');
  const shapes = isShape ? [iri] : [...new Set(graph.statements.filter(st => st.p === SH + 'targetClass' && st.s.iri && [iri, ...types].includes(st.o.iri || ''))
    .map(st => st.s.iri!))].sort();
  const statements: RuleStatement[] = [], seen = new Set<string>(), queue: string[] = [...shapes];
  while (queue.length) {
    const at = queue.shift()!;
    if (seen.has(at)) continue;
    seen.add(at);
    for (const st of graph.bySubject.get(at) || []) {
      statements.push(st);
      if (st.o.blank || (st.p === SH + 'property' && st.o.iri)) queue.push(keyOf(st.o));
    }
  }
  const labels: Record<string, string> = {};
  for (const st of statements) for (const i of [st.s.iri, st.o.iri, st.p]) {
    const t = i ? graph.terms.get(i) : undefined;
    if (t?.labelled) labels[t.iri] = t.label;
  }
  return { shapes, statements, labels, complete: true };
}
function shapeList(graph: Graph): { total: number; items: ShapeBrief[] } {
  const shapes = graph.sorted(new Set(graph.statements.filter(st => st.p === TYPE && st.o.iri === SH + 'NodeShape' && st.s.iri).map(st => st.s.iri!)));
  return { total: shapes.length, items: shapes.map(t => ({ iri: t.iri, label: t.label,
    targets: graph.sorted((graph.bySubject.get(t.iri) || []).filter(st => st.p === SH + 'targetClass' && st.o.iri).map(st => st.o.iri!))
      .map(x => ({ iri: x.iri, label: x.label })) })) };
}
function matches(t: Term, words: string[]): boolean {
  const tokens = [t.label, ...t.synonyms, local(t.iri), t.definition || ''].join(' ').toLocaleLowerCase('en-GB').split(/[^\p{L}\p{N}_]+/u);
  return words.every(w => tokens.some(token => token.startsWith(w)));
}
const wordsOf = (q: string) => (q.toLocaleLowerCase('en-GB').match(/[\p{L}\p{N}_]+/gu) || []);

export function answer(source: string, path: string, q: Record<string, string | number>): unknown {
  const draft = find(source), graph = graphOf(draft);
  const num = (k: string, d: number) => (q[k] === undefined ? d : Number(q[k]));
  const named = () => [...graph.terms.values()].filter(t => t.out > 0);
  const roots = (offset: number, limit: number) => {
    const tops = named().filter(t => t.children.size > 0 && t.parents.size === 0)
      .sort((a, b) => b.children.size - a.children.size || naturalKey(a.label).localeCompare(naturalKey(b.label)));
    return { total: tops.length, offset, items: tops.slice(offset, offset + limit).map(t => ({ iri: t.iri, label: t.label, kind: t.kind, children: t.children.size })) };
  };
  const children = (iri: string, offset: number, limit: number) => {
    const all = graph.sorted(graph.get(iri).children);
    return { iri, total: all.length, offset, items: all.slice(offset, offset + limit).map(t => ({ iri: t.iri, label: t.label, kind: t.kind,
      children: t.children.size, other_parents: t.parents.size - 1 })) };
  };
  switch (path) {
    case 'overview': {
      const kinds = new Map<string, number>();
      for (const t of graph.terms.values()) if (t.kind) kinds.set(t.kind, (kinds.get(t.kind) || 0) + 1);
      const spaces = new Map<string, number>();
      for (const t of named()) spaces.set(namespaceOf(t.iri), (spaces.get(namespaceOf(t.iri)) || 0) + 1);
      return { triples: draft.statements.length, terms: graph.terms.size, subjects: named().length, files: 1,
               namespaces: [...spaces.entries()].sort((a, b) => b[1] - a[1]),
               kinds: [...kinds.entries()].sort((a, b) => b[1] - a[1]).slice(0, 30).map(([iri, count]) => ({ iri, label: graph.terms.get(iri)?.label || local(iri), count })),
               roots: roots(0, 20), header: header(graph), namespace: draft.namespace, shapes: shapeList(graph) };
    }
    case 'search': {
      const words = wordsOf(String(q.q || ''));
      if (q.table) {
        const offset = num('offset', 0), limit = Math.min(num('limit', 50), PAGE);
        const rows = graph.sorted(named().filter(t => !HEADERS.includes(t.kind || '') && (!words.length || matches(t, words))).map(t => t.iri));
        return { query: q.q, total: rows.length, offset, rows: rows.slice(offset, offset + limit).map((t): Row => ({ iri: t.iri, label: t.label, kind: t.kind,
          definition: t.definition, synonyms: t.synonyms, deprecated: t.deprecated })) };
      }
      if (!words.length) return { query: q.q, results: [] };
      const text = String(q.q).trim().toLocaleLowerCase('en-GB');
      const score = (t: Term) => { const l = t.label.toLocaleLowerCase('en-GB'); return l === text ? 0 : l.startsWith(text) ? 1 : 2; };
      const found = [...graph.terms.values()].filter(t => matches(t, words))
        .sort((a, b) => score(a) - score(b) || naturalKey(a.label).localeCompare(naturalKey(b.label)));
      return { query: q.q, results: found.slice(0, num('limit', 20)).map(t => graph.brief(t)) };
    }
    case 'roots': return roots(num('offset', 0), PAGE);
    case 'children': return children(String(q.iri), num('offset', 0), PAGE);
    case 'focus': {
      const iri = String(q.iri), centre = graph.get(iri);
      const groups = (direction: 'in' | 'out'): Group[] => {
        const list = direction === 'out' ? (graph.bySubject.get(iri) || []).filter(st => st.o.iri) : (graph.byObject.get(iri) || []).filter(st => st.s.iri);
        const predicates = new Map<string, number>();
        for (const st of list) predicates.set(st.p, (predicates.get(st.p) || 0) + 1);
        return [...predicates.entries()].sort((a, b) => b[1] - a[1]).map(([predicate]) => {
          const all = members(graph, iri, predicate, direction);
          const group: Group = { predicate, label: graph.terms.get(predicate)?.label || local(predicate), count: all.length,
                                 hierarchy: HIERARCHY.some(([p]) => p === predicate) };
          if (all.length <= GROUP_LIMIT) group.members = all; else group.groups = ranges(all, 0, all.length);
          return group;
        });
      };
      const literals = (graph.bySubject.get(iri) || []).filter(st => st.o.value !== undefined).slice(0, 200)
        .map(st => ({ predicate: st.p, label: local(st.p), value: st.o.value!, language: st.o.language, datatype: st.o.datatype }));
      const result: Focus = {
        focus: { ...graph.brief(centre), parents: centre.parents.size, out_degree: centre.out, in_degree: centre.inn, definition: centre.definition },
        parents: graph.sorted(centre.parents).slice(0, 50).map(t => ({ iri: t.iri, label: t.label, kind: t.kind })),
        children: centre.children.size ? children(iri, 0, GROUP_LIMIT) : { total: 0, items: [] },
        out: groups('out'), in: groups('in'), literals };
      return result;
    }
    case 'groups': {
      const all = members(graph, String(q.iri), String(q.predicate), q.direction === 'in' ? 'in' : 'out');
      const end = Math.max(0, Math.min(num('end', all.length), all.length)), start = Math.max(0, Math.min(num('start', 0), end));
      if (end - start <= GROUP_LIMIT || num('depth', 1) >= DEPTH_LIMIT)
        return { members: all.slice(start, Math.min(end, start + PAGE)), count: end - start, more: Math.max(0, end - start - PAGE) };
      return { groups: ranges(all, start, end), count: end - start };
    }
    case 'term': {
      const iri = String(q.iri), t = graph.get(iri);
      const statements: Statement[] = (graph.bySubject.get(iri) || []).map(st => {
        const entry: Statement = { predicate: st.p, predicate_label: local(st.p) };
        if (st.o.iri) { entry.iri = st.o.iri; entry.label = graph.terms.get(st.o.iri)?.label || local(st.o.iri); }
        else if (st.o.blank) entry.blank = st.o.blank;
        else { entry.value = st.o.value; entry.language = st.o.language; entry.datatype = st.o.datatype; }
        return entry;
      }).sort((a, b) => Number(a.predicate !== TYPE) - Number(b.predicate !== TYPE) || a.predicate.localeCompare(b.predicate)
                      || (a.value || a.label || '').localeCompare(b.value || b.label || ''));
      const types = statements.filter(s => s.predicate === TYPE && s.iri).map(s => s.iri!);
      const detail: Detail = { ...graph.brief(t), definition: t.definition, statements, types, shapes: [],
        provenance: statements.filter(s => PROVENANCE.some(p => s.predicate.startsWith(p))), rules: rules(graph, iri, types) };
      return detail;
    }
    case 'map': {
      const iri = q.iri ? String(q.iri) : '';
      const level = iri ? graph.sorted(graph.get(iri).children) : named().filter(t => t.children.size > 0 && t.parents.size === 0);
      const items = level.map(t => ({ iri: t.iri, label: t.label, size: graph.size(t.iri), children: t.children.size, kind: t.kind }))
        .sort((a, b) => b.size - a.size).slice(0, num('limit', 2000));
      return { centre: iri ? graph.brief(graph.get(iri)) : null, total: level.length, shown: items.length, outside: [], items };
    }
    case 'operations': return { operations: [], editable: false };
    case 'changes': return { revision: String(draft.revision), changes: draft.history.map(c => ({ number: c.number, at: c.at, note: c.note })) };
  }
  throw new Error('Not found');
}
