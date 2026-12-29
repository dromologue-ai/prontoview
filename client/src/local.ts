// Drafts: vocabularies, taxonomies and ontologies a person makes or opens in the page itself, kept in this browser.
// A draft answers the same questions as a source on the server (overview, search, table, tree, focus, term, map,
// changes) in the same shapes, so every view and every form works on it alike, on the hosted site as well as locally.
// A draft lives in the browser's own database (keep.ts). It is sent nowhere unless the person signs in and saves it (saving.ts).
// Drafts are meant to be small (thousands of statements, not millions), so each answer is worked out afresh.

import N3Parser from 'n3/src/N3Parser';
import type { Node, RuleStatement } from './rules';
import type { Brief, Changed, Drawn, Offered, OfferedProperty, Removal, ClassGroup, Diagram, DiagramEdge, DiagramNode, Element, End, FocusLink, TreeItem, ConceptRow, Detail, Facets, Focus, Group, Link, LinkedFile, Member, Place, QuestionBrief, Range, Row, SourceInfo, Statement, Taxonomy, TermRow, Triple, Part, ShapeBrief, Handover } from './api';
import { Checker, Conformance, FAILED } from './conform';
import * as concepts from './concepts';
import * as tabular from './tabular';
import { addressed, listAt, renamed } from './unnamed';
import { FORMATS, asUpdate, write, type Format } from './write';
import * as keep from './keep';
import { link as linkSaved, type Saving } from './account';

export type Kind = 'ontology' | 'vocabulary' | 'taxonomy' | 'data';
// What one change did, enough to undo it: how many statements it added at the end, and each one it removed with its place.
// Until change 087 each change kept every statement as it was before, which filled the browser after a few edits.
interface Change { number: number; at: string; note: string; added: number; removed: { at: number; st: RuleStatement }[] }
// A draft of data names the source it is mapped onto: another draft, or a source on the server.
interface Draft { id: string; title: string; kind: Kind; namespace: string; description: string; statements: RuleStatement[];
                  revision: number; history: Change[]; ontology?: string; open?: string; made?: number;
                  /** How the file it came from was written, the short names it declared, and the address its own were made from. */
                  format?: string; prefixes?: Record<string, string>; base?: string;
                  /** What every change since it was opened comes to; worked out from the history in a draft kept before there was one. */
                  net?: Net }
interface Net { add: RuleStatement[]; remove: RuleStatement[] }

const RDF = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#', RDFS = 'http://www.w3.org/2000/01/rdf-schema#';
const OWL = 'http://www.w3.org/2002/07/owl#', SKOS = 'http://www.w3.org/2004/02/skos/core#', SH = 'http://www.w3.org/ns/shacl#';
const DCT = 'http://purl.org/dc/terms/', XSD = 'http://www.w3.org/2001/XMLSchema#', PROV = 'http://www.w3.org/ns/prov#';
const TYPE = RDF + 'type';
// As the server's index reads them (src/prontoview/index.py): labels, synonyms and definitions in order of preference.
// The standard roles only: in the browser no vocabulary declaration is read (change 036).
const LABELS = [SKOS + 'prefLabel', RDFS + 'label', 'http://purl.org/dc/elements/1.1/title', DCT + 'title',
  'http://xmlns.com/foaf/0.1/name', 'https://schema.org/name', 'http://schema.org/name'];
const SYNONYMS = [SKOS + 'altLabel', SKOS + 'hiddenLabel', 'http://www.geneontology.org/formats/oboInOwl#hasExactSynonym',
  'http://www.geneontology.org/formats/oboInOwl#hasRelatedSynonym', SKOS + 'notation'];
const DEFINITIONS = [SKOS + 'definition', 'http://purl.obolibrary.org/obo/IAO_0000115', RDFS + 'comment', DCT + 'description'];
// With the taxonomy's own edges (change 049): a scheme holds its top concepts, a collection its members, and a concept the
// classes that fall into it (the builder kit's arc:inGroup).
const IN_GROUP = 'https://dromologue.ai/ns/archetypes#inGroup', SUBJECT = 'http://purl.org/dc/terms/subject';
const HIERARCHY: [string, boolean][] = [[RDFS + 'subClassOf', true], [RDFS + 'subPropertyOf', true], [SKOS + 'broader', true],
  [SKOS + 'narrower', false], [SKOS + 'topConceptOf', true], [SKOS + 'hasTopConcept', false], [SKOS + 'member', false], [IN_GROUP, true]];
const PROVENANCE = [PROV, DCT + 'source', DCT + 'created', DCT + 'creator', DCT + 'modified', OWL + 'versionInfo'];
const HEADERS = [OWL + 'Ontology', SKOS + 'ConceptScheme'];
const PREFIXES: Record<string, string> = { rdf: RDF, rdfs: RDFS, owl: OWL, skos: SKOS, sh: SH, xsd: XSD, dcterms: DCT };
// The two layers, read as the server reads them (src/prontoview/index.py): the ontology is its classes, properties,
// shapes, headers and concepts, and every term the data uses as a type or a property; the data is the rest.
const SCHEMA_TYPES = new Set(['Class', 'ObjectProperty', 'DatatypeProperty', 'AnnotationProperty', 'FunctionalProperty',
  'InverseFunctionalProperty', 'TransitiveProperty', 'SymmetricProperty', 'AsymmetricProperty', 'ReflexiveProperty', 'IrreflexiveProperty',
  'Ontology', 'Restriction', 'DataRange'].map(t => OWL + t).concat([RDFS + 'Class', RDF + 'Property', RDFS + 'Datatype', SH + 'NodeShape',
  SH + 'PropertyShape', SKOS + 'ConceptScheme', SKOS + 'Concept', SKOS + 'Collection', concepts.CONTEXT]));
const SCHEMA_PREDICATES = new Set([RDFS + 'subClassOf', RDFS + 'subPropertyOf', RDFS + 'domain', RDFS + 'range', OWL + 'equivalentClass',
  OWL + 'equivalentProperty', OWL + 'inverseOf', OWL + 'disjointWith', OWL + 'imports', OWL + 'versionIRI', OWL + 'propertyChainAxiom',
  OWL + 'unionOf', OWL + 'oneOf', SKOS + 'inScheme', SKOS + 'topConceptOf', SKOS + 'hasTopConcept']);
// Vocabularies any ontology may use without defining them (src/prontoview/views.py COMMON).
const COMMON = [RDF, RDFS, OWL, SKOS, SH, DCT, PROV, 'http://purl.org/dc/elements/1.1/', XSD, 'http://xmlns.com/foaf/0.1/', 'http://schema.org/',
  'https://schema.org/', 'http://rdfs.org/ns/void#'];
const VOID = 'http://rdfs.org/ns/void#', SUBSET = VOID + 'subset', AUDIENCE = DCT + 'audience';
const common = (iri: string) => COMMON.some(c => iri.startsWith(c));
export type Layer = 'ontology' | 'data';
const GROUP_LIMIT = 10, DEPTH_LIMIT = 3, PAGE = 200, HISTORY = 50;
const STORE = 'prontoview.drafts.v1';

export const DRAFT = 'draft:';
export function isDraft(source: string): boolean { return source.startsWith(DRAFT); }
// The drafts of data mapped onto a source on the server, which read from it before they answer.
export function mappedOntoServer(): string[] { return load().filter(d => d.ontology && !isDraft(d.ontology)).map(d => DRAFT + d.id); }

function namespaceOf(iri: string): string {
  for (const mark of ['#', '/', ':']) { const cut = iri.lastIndexOf(mark); if (cut > 0 && cut < iri.length - 1) return iri.slice(0, cut + 1); }
  return iri;
}
function local(iri: string): string { return iri.slice(namespaceOf(iri).length) || iri; }
function naturalKey(label: string): string { return label.toLocaleLowerCase('en-GB').replace(/\d+/g, d => d.padStart(12, '0')); }
const keyOf = (n: Node) => n.iri ?? n.blank ?? '';
const same = (a: Node, b: Node) => a.iri === b.iri && a.blank === b.blank && a.value === b.value && (a.language || null) === (b.language || null)
  && ((a.value === undefined) || !!a.language || (a.datatype || XSD + 'string') === (b.datatype || XSD + 'string'));
const sameStatement = (a: RuleStatement, b: RuleStatement) => a.p === b.p && same(a.s, b.s) && same(a.o, b.o)
  && (a.g ? !!b.g && same(a.g, b.g) : !b.g);

// The drafts in this browser. Reading never fails: storage that is missing or unreadable is an empty list.
// Published sources (change 027): a static site that publishes a few small files for the page to show, with no server
// to read them through. They are answered here exactly as drafts are, but they are the publisher's, so they are never
// kept in this browser's storage, never changed and never deleted.
let published: Draft[] = [];
const isPublished = (id: string) => published.some(d => d.id === id);
// The drafts as last read from the browser's database (keep.ts), read again before each view of the list of sources and
// whenever a change is refused because another tab made one.
let held: Draft[] = [];
function load(): Draft[] { return [...published, ...held.filter(d => !isPublished(d.id))]; }
export async function refresh(): Promise<void> {
  const left = await moveOld();
  const read = await keep.all<Draft>();
  if (read) held = [...read, ...left.filter(d => !read.some(k => k.id === d.id))].sort((a, b) => (a.made || 0) - (b.made || 0));
}
/** Whether drafts outlive the page in this browser. */
export const lasting = keep.lasting;

// Drafts a release before 0.38.0 kept as text are moved into the database once, then the text is removed; were anything to
// stop the move, the text stays, its drafts can still be read and downloaded, and it is tried again. The old history is
// turned into the new. Answers the drafts it could not move.
type Old = Omit<Draft, 'history'> & { history?: { number: number; at: string; note: string; before: RuleStatement[] }[] };
async function moveOld(): Promise<Draft[]> {
  let old: Draft[];
  try {
    const text = JSON.parse(localStorage.getItem(STORE) || 'null') as Old[];
    if (!Array.isArray(text)) return [];
    old = text.map((d, n) => ({ ...renewed(d), made: n }));
  } catch { return []; }
  const there = await keep.all<Draft>();
  if (!there) { if (!held.length) held = old; return old; }
  try {
    for (const draft of old) if (!there.some(d => d.id === draft.id)) await keep.put(draft, null);
    localStorage.removeItem(STORE);
    return [];
  } catch { return old; }
}
function renewed(old: Old): Draft {
  const history = old.history || [];
  return { ...old, history: history.map((c, n) => {
    const after = history[n + 1]?.before || old.statements, removed: Change['removed'] = [];
    let j = 0;
    c.before.forEach((st, at) => { if (j < after.length && sameStatement(st, after[j])) j++; else removed.push({ at, st }); });
    return { number: c.number, at: c.at, note: c.note, added: after.length - j, removed };
  }) };
}

function find(source: string): Draft {
  const draft = load().find(d => DRAFT + d.id === source);
  if (!draft) throw new Error('That draft is no longer kept in this browser');
  return draft;
}
// Keep a new draft, or the next revision of one. The page's own copy changes only once the browser has kept it.
type Answer = { accepted: boolean; refusal?: string; source?: string; revision?: string; number?: number };
async function store(draft: Draft, before: number | null): Promise<string | null> {
  // A new draft may take the name of one deleted, and is never taken for what that one was saved as.
  if (before === null) linkSaved(draft.id, null);
  try { await keep.put(draft, before); }
  catch (error) { if ((error as Error).message === keep.CHANGED) await refresh(); return (error as Error).message; }
  held = before === null ? [...held, draft] : held.map(d => (d.id === draft.id ? draft : d));
  cache.delete(draft.id);
  return null;
}

// One term's place in the draft, worked out once per revision.
interface Term { iri: string; label: string; labelled: boolean; kind: string | null; definition: string | null; synonyms: string[];
                 deprecated: boolean; parents: Set<string>; children: Set<string>; out: number; inn: number; schema: boolean; layer: Layer }
// The archetypes' usual rules, from the builder kit the server serves, so a draft whose shapes name one with sh:node is
// judged here as the server and the skill judge it.
let kitStatements: RuleStatement[] = [];
export function useKit(statements: RuleStatement[]) { kitStatements = statements; }
const ARC = 'https://dromologue.ai/ns/archetypes#', RV = 'https://dromologue.ai/ns/review#';

class Graph {
  terms = new Map<string, Term>();
  bySubject = new Map<string, RuleStatement[]>();
  byObject = new Map<string, RuleStatement[]>();
  /** Everything said, with the graph each statement is in: `statements` holds what two graphs both say once. */
  readonly said: RuleStatement[];
  /** A link from a thing to each member of a list it leads to, so a list can be followed. */
  readonly listed: RuleStatement[];
  private listedOut = new Map<string, RuleStatement[]>();
  private listedIn = new Map<string, RuleStatement[]>();
  /** Every hierarchy edge with the predicate that makes it, so each section of the tree keeps its own (change 060). */
  tree: { child: string; parent: string; via: string }[] = [];
  readonly statements: RuleStatement[];
  private checker?: Checker;
  // `ontology` is what the draft is mapped onto: every term it describes is in the ontology layer.
  constructor(readonly own: RuleStatement[], readonly ontology: RuleStatement[] = [], private ontologyTerms?: number) {
    const seen = new Set<string>();
    const key = (st: RuleStatement) => `${keyOf(st.s)}\n${st.p}\n${st.o.iri ?? st.o.blank ?? `"${st.o.value}"@${st.o.language || ''}^${st.o.datatype || ''}`}`;
    // The two are read as one, so the ontology's own blank nodes are told apart from the data's, which may have the same names.
    const all = ontology.length ? [...own, ...renamed(ontology, 'f2')] : own, defined = new Set(ontology.map(st => st.s.iri));
    const schema = schemaOf(all);
    const read = addressed(all, iri => schema.has(iri) || defined.has(iri), { types: SCHEMA_TYPES, predicates: SCHEMA_PREDICATES });
    this.said = read.statements; this.listed = read.listed;
    for (const st of this.listed) {
      (this.listedOut.get(st.s.iri!) ?? this.listedOut.set(st.s.iri!, []).get(st.s.iri!)!).push(st);
      (this.listedIn.get(st.o.iri!) ?? this.listedIn.set(st.o.iri!, []).get(st.o.iri!)!).push(st);
    }
    this.statements = [];
    for (const st of this.said) { const k = key(st); if (!seen.has(k)) { seen.add(k); this.statements.push(st); } }
    const statements = this.statements;
    const term = (iri: string) => {
      let found = this.terms.get(iri);
      if (!found) {
        found = { iri, label: local(iri), labelled: false, kind: null, definition: null, synonyms: [], deprecated: false, parents: new Set(),
                  children: new Set(), out: 0, inn: 0, schema: false, layer: 'data' };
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
      term(st.p).schema = true;
      if (!st.s.iri) continue;
      const subject = term(st.s.iri);
      subject.out++;
      const structural = SCHEMA_PREDICATES.has(st.p) || st.p.startsWith(SH);
      if (structural) subject.schema = true;
      if (st.o.iri) {
        const object = term(st.o.iri);
        object.inn++;
        if (structural || st.p === TYPE) object.schema = true;
        if (st.p === TYPE && SCHEMA_TYPES.has(st.o.iri)) subject.schema = true;
        if (st.p === TYPE && !subject.kind) subject.kind = st.o.iri;
        const childIsSubject = hierarchy.get(st.p);
        if (childIsSubject !== undefined && st.o.iri !== st.s.iri) {
          const [child, parent] = childIsSubject ? [subject, object] : [object, subject];
          child.parents.add(parent.iri); parent.children.add(child.iri);
          this.tree.push({ child: child.iri, parent: parent.iri, via: st.p });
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
    for (const st of this.listed) term(st.o.iri!).inn++;
    for (const t of this.terms.values()) if (!t.labelled && t.iri.startsWith('_:')) {
      const kind = t.kind ? this.terms.get(t.kind) : undefined;
      t.label = `${kind ? kind.label : 'Thing'} (no name, ${t.iri.slice(2)})`;
    }
    // dcterms:subject places a class under its concept (Skill-O 1.1); on any other item it is not a place in the taxonomy.
    const classes = new Set(statements.filter(st => st.p === TYPE && st.s.iri && (st.o.iri === OWL + 'Class' || st.o.iri === RDFS + 'Class')).map(st => st.s.iri!));
    for (const st of statements) if (st.p === SUBJECT && st.s.iri && st.o.iri && classes.has(st.s.iri) && st.o.iri !== st.s.iri) {
      const child = term(st.s.iri), parent = term(st.o.iri);
      child.parents.add(parent.iri); parent.children.add(child.iri);
      this.tree.push({ child: child.iri, parent: parent.iri, via: SUBJECT });
    }
    for (const st of ontology) if (st.s.iri) term(st.s.iri).schema = true;
    for (const t of this.terms.values()) t.layer = t.schema ? 'ontology' : 'data';
  }
  /** What is said of a term, each statement in its own graph. */
  about(iri: string): RuleStatement[] { return this.said.length === this.statements.length ? this.bySubject.get(iri) || [] : this.said.filter(st => keyOf(st.s) === iri); }
  /** What leads out of a thing and into it, the members of its lists among them. */
  leadsOut(iri: string): RuleStatement[] { return [...(this.bySubject.get(iri) || []).filter(st => st.o.iri), ...(this.listedOut.get(iri) || [])]; }
  leadsIn(iri: string): RuleStatement[] { return [...(this.byObject.get(iri) || []).filter(st => st.s.iri), ...(this.listedIn.get(iri) || [])]; }
  layers(): Record<Layer, number> {
    const counts = { ontology: 0, data: 0 };
    for (const t of this.terms.values()) if (t.out > 0 && !HEADERS.includes(t.kind || '')) counts[t.layer]++;
    if (this.ontologyTerms !== undefined) counts.ontology = this.ontologyTerms;
    return counts;
  }
  check(iri: string): Conformance {
    if (!this.checker) {
      const about = new Map<string, RuleStatement[]>(), pointing = new Map<string, RuleStatement[]>();
      for (const st of kitStatements) {
        const s = keyOf(st.s), o = keyOf(st.o);
        if (!about.has(s)) about.set(s, []);
        about.get(s)!.push(st);
        if (st.o.iri || st.o.blank) { if (!pointing.has(o)) pointing.set(o, []); pointing.get(o)!.push(st); }
      }
      this.checker = new Checker({ all: [...this.statements, ...kitStatements],
        about: k => [...(this.bySubject.get(k) || []), ...(about.get(k) || [])],
        pointing: k => [...(this.byObject.get(k) || []), ...(pointing.get(k) || [])] });
    }
    return this.checker.check(iri, i => this.terms.get(i)?.label || local(i));
  }
  sorted(iris: Iterable<string>): Term[] {
    return [...iris].map(i => this.terms.get(i)!).filter(Boolean)
      .sort((a, b) => naturalKey(a.label).localeCompare(naturalKey(b.label)) || a.iri.localeCompare(b.iri));
  }
  brief(t: Term): Brief { return { iri: t.iri, label: t.label, kind: t.kind, namespace: namespaceOf(t.iri), children: t.children.size, deprecated: t.deprecated,
                                   layer: t.layer }; }
  get(iri: string): Term { const t = this.terms.get(iri); if (!t) throw new Error('There is no such term in this draft'); return t; }
  size(iri: string, seen = new Set<string>()): number {
    if (seen.has(iri)) return 0;
    seen.add(iri);
    let total = 1;
    for (const child of this.get(iri).children) total += this.size(child, seen);
    return total;
  }
}
// The terms of the ontology among some statements, as the constructor below and the server's index find them.
function schemaOf(statements: RuleStatement[]): Set<string> {
  const found = new Set<string>();
  for (const st of statements) {
    found.add(st.p);
    if (!st.s.iri) continue;
    const structural = SCHEMA_PREDICATES.has(st.p) || st.p.startsWith(SH);
    if (structural) found.add(st.s.iri);
    if (st.o.iri && (structural || st.p === TYPE)) found.add(st.o.iri);
    if (st.p === TYPE && st.o.iri && SCHEMA_TYPES.has(st.o.iri)) found.add(st.s.iri);
  }
  return found;
}
const cache = new Map<string, { revision: string; graph: Graph }>();
function graphOf(draft: Draft): Graph {
  const ontology = ontologyOf(draft);
  const revision = `${draft.revision}/${ontology.revision}`;
  const kept = cache.get(draft.id);
  if (kept && kept.revision === revision) return kept.graph;
  const graph = new Graph(draft.statements, ontology.statements, ontology.terms);
  cache.set(draft.id, { revision, graph });
  return graph;
}

// The ontology a draft of data is mapped onto. Another draft gives all its statements. A source on the server gives what
// it says about each class and property the data uses, with the classes above them and the rules on them, read through
// the same reading API the page uses (prepare, before each answer), so it works on a hosted site as well as locally.
const fetched = new Map<string, { revision: string; statements: RuleStatement[]; terms?: number; offers?: Offered | null }>();
// What each ontology on the server has said of its terms, null for one it does not have, so that a change to the data asks
// only of terms new to it; asked again once the ontology's own overview says that it changed.
const asked = new Map<string, { told: string; terms: Map<string, Detail | null>; offers?: Offered | null }>();
function ontologyOf(draft: Draft): { revision: string; statements: RuleStatement[]; terms?: number } {
  if (!draft.ontology) return { revision: '', statements: [] };
  if (isDraft(draft.ontology)) {
    const other = load().find(d => DRAFT + d.id === draft.ontology && !d.ontology);
    return other ? { revision: `${other.id}@${other.revision}`, statements: other.statements } : { revision: 'missing', statements: [] };
  }
  return fetched.get(draft.id) || { revision: 'unread', statements: [] };
}
type Reader = (source: string, path: string, params: Record<string, string>) => Promise<unknown>;
const FETCH_LIMIT = 400;
export async function prepare(source: string, read: Reader): Promise<void> {
  const draft = load().find(d => DRAFT + d.id === source);
  if (!draft?.ontology || isDraft(draft.ontology)) return;
  const revision = `${draft.ontology}@${draft.revision}`;
  if (fetched.get(draft.id)?.revision === revision) return;
  const wanted = new Set<string>();
  for (const st of draft.statements) { if (!common(st.p)) wanted.add(st.p); if (st.p === TYPE && st.o.iri && !st.o.iri.startsWith(VOID)) wanted.add(st.o.iri); }
  const statements: RuleStatement[] = [], done = new Set<string>();
  // How many terms the whole ontology holds, for the layer switch: only part of it is read.
  const told = await read(draft.ontology, 'overview', {}).catch(() => null) as { layers?: { ontology: number }; header?: string | null } | null;
  // The ontology itself, where the graph names it, so that it is not drawn as a thing of the graph.
  if (told?.header && namesOf(draft).names?.some(n => n.iri === told.header)) wanted.add(told.header);
  const now = JSON.stringify(told);
  let answered = asked.get(draft.ontology);
  if (!answered || answered.told !== now) asked.set(draft.ontology, answered = { told: now, terms: new Map() });
  const { terms } = answered;
  // What the ontology defines is offered in the forms whether or not the graph uses it yet.
  if (answered.offers === undefined) answered.offers = await read(draft.ontology, 'search', { offered: '1' }).catch(() => null) as Offered | null;
  const ask = async (iri: string): Promise<Detail | null> => {
    if (terms.has(iri)) return terms.get(iri)!;
    const answer = await read(draft.ontology!, 'term', { iri }).catch(e => { if (e instanceof TypeError) throw e; return null; }) as Detail | null;
    terms.set(iri, answer);
    return answer;
  };
  let queue = [...wanted];
  while (queue.length && done.size < FETCH_LIMIT) {
    const batch = queue.splice(0, 8).filter(i => !done.has(i));
    batch.forEach(i => done.add(i));
    const answers = await Promise.all(batch.map(iri => ask(iri).catch(() => null)));
    answers.forEach((detail, n) => {
      if (!detail) return;
      const s = { iri: batch[n] };
      for (const st of detail.statements) {
        const o: Node = st.iri ? { iri: st.iri } : st.blank ? { blank: st.blank } : { value: st.value, language: st.language || null, datatype: st.datatype || null };
        statements.push({ s, p: st.predicate, o });
        if (st.predicate === RDFS + 'subClassOf' && st.iri && !done.has(st.iri)) queue.push(st.iri);
      }
      for (const st of detail.rules?.statements || []) statements.push(st);
    });
    queue = queue.filter(i => !done.has(i));
  }
  fetched.set(draft.id, { revision, statements, terms: told?.layers?.ontology, offers: answered.offers });
}

function header(graph: Graph): string | null {
  for (const st of graph.own) if (st.p === TYPE && st.s.iri && HEADERS.includes(st.o.iri || '')) return st.s.iri;
  return null;
}
// The one dataset a graph of data says it is (spec 017 GF-13), which names it before any header, as the server has it.
function dataset(graph: Graph): string | null {
  const found = [...graph.terms.values()].filter(t => t.kind === VOID + 'Dataset' && !t.iri.startsWith('_:'));
  return found.length === 1 ? found[0].iri : null;
}
const headerOf = (graph: Graph, kind: Kind) => (kind === 'data' && dataset(graph)) || header(graph);

// Reading and writing Turtle with N3.js.
function node(term: N3Term): Node {
  if (term.termType === 'NamedNode') return { iri: term.value };
  if (term.termType === 'BlankNode') return { blank: `_:${term.value}` };
  return { value: term.value, language: term.language || null, datatype: term.datatype?.value || null };
}
// What a file is written in, read from its name, and from how it starts where the name does not settle it: an .owl file
// may hold RDF/XML or Turtle. The graphs of a quad file are set aside.
function formatOf(name: string, text: string): string {
  if (/\.nq$/i.test(name)) return 'N-Quads';
  if (/\.nt$/i.test(name)) return 'N-Triples';
  if (/\.trig$/i.test(name)) return 'TriG';
  if (/^\s*<(\?xml|!DOCTYPE|!--|[^\s<>:/]*:?(RDF|Ontology)[\s>])/.test(text) || /\.(rdf|xml)$/i.test(name)) return 'RDF/XML';
  if (/\.json(ld)?$/i.test(name) || /^\s*(\[\s*)?\{\s*"/.test(text)) return 'JSON-LD';
  return 'Turtle';
}
// The readers of RDF/XML and JSON-LD (formats.ts) are a script of their own, loaded from beside this one when first needed.
async function readers(): Promise<typeof import('./formats')> {
  const beside = './formats.js';
  try { return await import(beside); }
  catch { throw new Error('the part of ProntoView that reads it could not be loaded. Check your connection, reload the page and try again'); }
}
interface Read { statements: RuleStatement[]; format: string; prefixes: Record<string, string> }
async function parse(text: string, base: string, name: string): Promise<Read> {
  const format = formatOf(name, text), prefixes: Record<string, string> = format === 'RDF/XML' ? declared(text) : {};
  const quads = format === 'RDF/XML' ? await (await readers()).xml(text, base)
    : format === 'JSON-LD' ? await (await readers()).json(text, base)
      : new N3Parser({ baseIRI: base, format }).parse(text, null, (prefix, iri) => { prefixes[prefix] = iri.value; });
  if (format === 'JSON-LD') Object.assign(prefixes, shortNames(text));
  if (quads.some(q => q.subject.termType === 'Quad' || q.object.termType === 'Quad')) throw new Error('it makes statements about statements, which is not read yet');
  return { format, prefixes, statements: renamed(quads.map(q => ({ s: node(q.subject), p: q.predicate.value, o: node(q.object),
    ...(q.graph && q.graph.termType !== 'DefaultGraph' ? { g: node(q.graph) } : {}) }))) };
}
// The short names a file declares for the starts of its addresses, kept so a file written from the draft reads as its own did.
function declared(xml: string): Record<string, string> {
  // The first tag that is a tag: remarks, instructions and the document type before it are passed over where they stand.
  let at = xml.indexOf('<');
  while (at >= 0 && /[?!]/.test(xml[at + 1] || '')) {
    const end = xml.startsWith('<!--', at) ? xml.indexOf('-->', at + 4) : xml.indexOf('>', at);
    at = end < 0 ? -1 : xml.indexOf('<', end + 1);
  }
  const root = at < 0 ? '' : xml.slice(at, xml.indexOf('>', at) + 1);
  return Object.fromEntries([...root.matchAll(/\sxmlns:([\w.-]+)\s*=\s*["']([^"'&<]+)["']/g)].map(([, prefix, iri]) => [prefix, iri]));
}
function shortNames(json: string): Record<string, string> {
  const whole = JSON.parse(json.replace(/^\uFEFF/, '')) as Record<string, unknown> | null, found: Record<string, string> = {};
  for (const context of [(whole ?? {})['@context']].flat()) if (context && typeof context === 'object')
    for (const [name, iri] of Object.entries(context)) if (!name.startsWith('@') && typeof iri === 'string' && /^[a-z][a-z0-9+.-]*:.*[#/]$/i.test(iri)) found[name] = iri;
  return found;
}
// A file's text in the encoding it states: by its first bytes, or for XML in its first line; UTF-8 otherwise.
export async function textOf(file: Blob): Promise<string> {
  const bytes = new Uint8Array(await file.arrayBuffer());
  const wide = bytes[0] === 0xFF && bytes[1] === 0xFE ? 'utf-16le' : bytes[0] === 0xFE && bytes[1] === 0xFF ? 'utf-16be' : null;
  const stated = /^(?:\xEF\xBB\xBF)?<\?xml[^>]*?encoding\s*=\s*["']([\w.:-]+)["']/.exec(String.fromCharCode(...bytes.subarray(0, 200)))?.[1];
  const encoding = wide || stated || 'utf-8';
  try { return new TextDecoder(encoding).decode(bytes); }
  catch { throw new Error(`Its encoding, ${encoding}, is not one this browser reads`); }
}
// The short names a draft is written with: those its file declared, else its own namespace and the common ones, and any
// common one a change has brought in.
function prefixesOf(draft: Draft): Record<string, string> {
  if (!draft.prefixes || !Object.keys(draft.prefixes).length) return { '': draft.namespace, ...PREFIXES };
  const out = { ...draft.prefixes }, used = new Set(draft.statements.flatMap(st => [st.p, st.o.iri, st.o.datatype]).filter(Boolean).map(i => namespaceOf(i!)));
  for (const [name, space] of Object.entries(PREFIXES)) if (used.has(space) && !(name in out) && !Object.values(out).includes(space)) out[name] = space;
  if (!('' in out) && !Object.values(out).includes(draft.namespace)) out[''] = draft.namespace;
  return out;
}
const hasGraphs = (draft: Draft) => draft.statements.some(st => st.g);
/** What a draft can be written as, the form of the file it came from first where that can hold what it now says. */
export function writable(source: string): Format[] {
  const draft = find(source), all = FORMATS.filter(f => f.graphs || !hasGraphs(draft)).map(f => f.name);
  const own = all.find(f => f === draft.format) || all[0];
  return [own, ...all.filter(f => f !== own)];
}
export async function file(source: string, format = writable(source)[0]): Promise<{ name: string; type: string; text: string }> {
  const draft = find(source), { ending, type } = FORMATS.find(f => f.name === format)!;
  // A part of a larger graph is never given the name the whole one may have.
  return { name: `${draft.id}${marksOf(draft.statements).length ? '-part' : ''}.${ending}`, type, text: await write(draft.statements, format, prefixesOf(draft), draft.base) };
}

// What saving in an account needs (saving.ts): a draft whole, opening one that was saved, and word of each change.
export const isHeld = (source: string) => load().some(d => DRAFT + d.id === source && !isPublished(d.id));
export async function whole(source: string): Promise<{ title: string; kind: Kind; revision: number; text: string }> {
  const draft = find(source), { title, kind, revision } = draft;
  // Turtle, or where it holds named graphs TriG, which is Turtle with graphs.
  return { title: title.slice(0, 200), kind, revision, text: (await file(source, hasGraphs(draft) ? 'TriG' : 'Turtle')).text };
}
let told: (source: string) => void = () => undefined;
export function whenChanged(tell: (source: string) => void) { told = tell; }
/** Open what an account holds, as a new draft, or in place of what `into` holds. */
export async function openSaved(item: { title: string; kind: string; text: string }, into: string | null): Promise<Answer> {
  const answer = await open(`${item.title}.trig`, item.text, '', into);
  return answer.accepted ? { ...answer, revision: String(find(answer.source!).revision) } : answer;
}

// How a file names the ontology or the rules its data is written to, as the server reads it (src/prontoview/index.py NAMES).
const NAMES = [OWL + 'imports', DCT + 'conformsTo', SH + 'shapesGraph'], GRAPHED = ['TriG', 'N-Quads', 'JSON-LD'];
function namesOf(draft: { statements: RuleStatement[] }): Pick<SourceInfo, 'names' | 'graphs'> {
  const names = [...new Set(draft.statements.filter(st => NAMES.includes(st.p) && st.o.iri).map(st => st.o.iri!))].slice(0, 20);
  const graphs = [...new Set(draft.statements.filter(st => st.g).map(st => keyOf(st.g!)))].sort().slice(0, 200);
  return { ...(names.length ? { names: names.map(iri => ({ iri, source: null })) } : {}), ...(graphs.length ? { graphs } : {}) };
}
const plain = (iri: string) => iri.replace(/[#/]+$/, '');
/** The open source that is the ontology a file names, by the address its header gives, with or without its last # or /. */
function sourceOf(iri: string, sources: SourceInfo[]): SourceInfo | undefined {
  return sources.find(s => s.kind !== 'data' && !s.ontology && !!s.header && plain(s.header) === plain(iri));
}
/** Say which open source each draft's named ontologies are, among all the page lists. */
export function matchNames(sources: SourceInfo[]) {
  for (const s of sources) if (s.draft) s.names = s.names?.map(n => ({ iri: n.iri, source: sourceOf(n.iri, sources)?.name ?? null }));
}
/** Read a draft of data against an ontology, or against none. */
export async function mapOnto(source: string, ontology: string | null): Promise<Answer> {
  const was = find(source), refusal = await store({ ...was, ontology: ontology || undefined, revision: was.revision + 1 }, was.revision);
  return refusal ? { accepted: false, refusal } : { accepted: true, source };
}

// The drafts as sources, for the source picker.
export function sources(): SourceInfo[] {
  return load().map(d => {
    const graph = graphOf(d), mine = !isPublished(d.id);
    return { name: DRAFT + d.id, authored: false, editable: false, file_editable: mine, draft: mine, triples: d.statements.length,
             terms: [...graph.terms.values()].filter(t => t.out > 0).length, title: d.title, description: d.description || null, kind: d.kind,
             ontology: d.ontology || null, layers: graph.layers(), header: headerOf(graph, d.kind), ...namesOf(d), ...toldOf(d, graph), ...(mine ? { format: d.format, graphed: hasGraphs(d) || GRAPHED.includes(d.format || '') } : {}), ...(d.open && !mine ? { open: d.open } : {}) };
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
export async function create(body: Record<string, unknown>): Promise<Answer> {
  const title = String(body.title ?? '').split(/\s+/).join(' ').trim(), kind = String(body.kind ?? '') as Kind;
  const namespace = String(body.namespace ?? '').trim(), description = String(body.description ?? '').split(/\s+/).join(' ').trim();
  if (!title) return { accepted: false, refusal: 'Give it a title' };
  const graph = String(body.kind) === 'graph', onto = graph ? String(body.ontology ?? '') : '', format = String(body.format || 'Turtle');
  if (!graph && !['ontology', 'vocabulary', 'taxonomy'].includes(kind)) return { accepted: false, refusal: 'Choose a vocabulary, a taxonomy, an ontology or a graph' };
  if (!IRI.test(namespace) || !/[#/]$/.test(namespace)) return { accepted: false, refusal: 'Give the namespace as a full IRI ending in # or /, such as https://example.org/my-terms#' };
  const self = { iri: namespace.replace(/[#/]$/, '') };
  const statements: RuleStatement[] = [
    { s: self, p: TYPE, o: { iri: graph ? VOID + 'Dataset' : kind === 'ontology' ? OWL + 'Ontology' : SKOS + 'ConceptScheme' } },
    { s: self, p: DCT + 'title', o: { value: title, language: 'en' } }];
  if (description) statements.push({ s: self, p: DCT + 'description', o: { value: description, language: 'en' } });
  // A graph names the ontology it is written to by the address the ontology gives itself.
  if (body.conforms) statements.push({ s: self, p: DCT + 'conformsTo', o: { iri: String(body.conforms) } });
  const draft: Draft = { id: id(title), title, kind: graph ? 'data' : kind, namespace, description, statements, revision: 1, history: [], made: Date.now(),
                         ...(graph ? { format, prefixes: { '': namespace, ...PREFIXES, void: VOID } } : {}), ...(onto ? { ontology: onto } : {}) };
  const refusal = await store(draft, null);
  if (refusal) return { accepted: false, refusal };
  return { accepted: true, source: DRAFT + draft.id };
}

// A file the person opens from their own computer becomes a draft. Its kind is read from it as the server reads one.
// With `ontology`, the file is data mapped onto that source: a draft, or a source on the server.
// A file of data that names an ontology among the open sources is mapped onto it (spec 017 GF-09).
export async function open(name: string, text: string, ontology = '', into: string | null = null, among: SourceInfo[] = []): Promise<Answer> {
  const base = `file:///${encodeURIComponent(name)}`;
  let read: Read;
  try { read = await parse(text, base, name); }
  catch (error) { return { accepted: false, refusal: `It could not be read as ${formatOf(name, text)}: ${(error as Error).message}` }; }
  const { statements, format, prefixes } = read;
  if (!statements.length) return { accepted: false, refusal: 'The file holds no statements' };
  const graph = new Graph(statements);
  // Items that instantiate an ontology and describe none of their own are data, as the server's views.about has it.
  const data = graph.layers().data > 0 && ![...graph.terms.values()].some(t => t.layer === 'ontology' && t.out > 0 && !HEADERS.includes(t.kind || ''));
  const top = headerOf(graph, ontology || data ? 'data' : 'ontology');
  const titled = top ? graph.terms.get(top) : undefined;
  const kinds = new Map<string, number>();
  for (const t of graph.terms.values()) if (t.kind) kinds.set(t.kind, (kinds.get(t.kind) || 0) + 1);
  const classes = (kinds.get(OWL + 'Class') || 0) + (kinds.get(RDFS + 'Class') || 0);
  const concepts = kinds.get(SKOS + 'Concept') || 0;
  const broader = statements.filter(st => st.p === SKOS + 'broader' || st.p === SKOS + 'narrower').length;
  const kind: Kind = classes === 0 && (concepts > 0 || kinds.has(SKOS + 'ConceptScheme')) ? (broader >= 2 && broader * 2 >= concepts ? 'taxonomy' : 'vocabulary') : 'ontology';
  if (data && !ontology) ontology = (namesOf({ statements }).names || []).map(n => sourceOf(n.iri, among)?.name).find(Boolean) || '';
  const counts = new Map<string, number>();
  for (const st of statements) if (st.s.iri) counts.set(namespaceOf(st.s.iri), (counts.get(namespaceOf(st.s.iri)) || 0) + 1);
  const common = [...counts.entries()].sort((a, b) => b[1] - a[1])[0]?.[0] || 'https://example.org/terms#';
  const namespace = top ? (/[#/]$/.test(top) ? top : `${top}#`) : common;
  const title = titled?.labelled ? titled.label : name.replace(/\.[^.]+$/, '');
  const draft: Draft = { id: id(title), title, kind: ontology || data ? 'data' : kind, namespace, description: titled?.definition || '', statements,
                         revision: 1, history: [], made: Date.now(), format, prefixes, base, ...(ontology ? { ontology } : {}) };
  const was = into ? find(into) : null;
  if (was) Object.assign(draft, { id: was.id, made: was.made, revision: was.revision + 1 });
  const refusal = await store(draft, was ? was.revision : null);
  if (refusal) return { accepted: false, refusal };
  return { accepted: true, source: DRAFT + draft.id };
}

// A copy of a source that is shown but not one's own, to change as one likes.
export async function copy(source: string): Promise<Answer> {
  const from = find(source), title = `${from.title}, my copy`;
  const draft: Draft = { ...from, id: id(title), title, revision: 1, history: [], made: Date.now(), open: undefined };
  const refusal = await store(draft, null);
  return refusal ? { accepted: false, refusal } : { accepted: true, source: DRAFT + draft.id };
}

export async function remove(source: string): Promise<Answer> {
  const gone = find(source);
  try { await keep.drop(gone.id); } catch (error) { return { accepted: false, refusal: (error as Error).message }; }
  held = held.filter(d => d.id !== gone.id);
  linkSaved(gone.id, null);
  cache.delete(gone.id);
  return { accepted: true };
}

// What a static site publishes beside the page: `sources.json`, written by `prontoview publish`, names each source's
// file, title, description and kind, and for data the source it is mapped onto. Absent, the page reads its server.
export interface Published { contract: { version: string; vocabulary: { version: string } }; home?: { href: string; label: string } | null;
  kit?: unknown; saving?: Saving | null; sources: { name: string; file: string; title: string; description?: string; kind: Kind; ontology?: string; readings?: string; open?: string }[] }
// What `prontoview publish` worked out with ProntoView's reading code for each source and wrote beside it, since the
// page cannot run a question itself: the questions and their answers, the facets and start points, and each term's
// pictures and documents, copied beside the site (changes 040 to 043).
interface Readings { questions: { total: number; items: QuestionBrief[] }; answers: Record<string, unknown>; facets: Facets;
  linked: Record<string, LinkedFile[]> }
const readings = new Map<string, Readings>();
export function isPublishedSource(source: string): boolean { return isDraft(source) && isPublished(source.slice(DRAFT.length)); }
export async function publish(told: Published): Promise<void> {
  const made: Draft[] = [];
  for (const s of told.sources) {
    if (!/^[a-z0-9][a-z0-9-]*$/.test(s.name)) throw new Error(`A published source has an unusable name: ${s.name}`);
    const response = await fetch(s.file, { credentials: 'same-origin' });
    if (!response.ok) throw new Error(`The published file ${s.file} could not be read`);
    const { statements, format, prefixes } = await parse(await response.text(), new URL(s.file, location.href).href, s.file);
    const top = header(new Graph(statements));
    const namespace = top ? (/[#/]$/.test(top) ? top : `${top}#`) : 'https://example.org/terms#';
    made.push({ id: s.name, title: s.title || s.name, kind: s.kind, namespace, description: s.description || '', statements, revision: 1,
                history: [], format, prefixes, ...(s.ontology ? { ontology: DRAFT + s.ontology } : {}), ...(s.open === 'data' ? { open: 'data' } : {}) });
    if (s.readings && /^readings\/[a-z0-9][a-z0-9-]*\.json$/.test(s.readings)) {
      const read = await fetch(s.readings, { credentials: 'same-origin' });
      if (read.ok) readings.set(s.name, await read.json() as Readings);
    }
  }
  published = made;
  for (const d of made) cache.delete(d.id);
}

// A change: whole statements added and removed against the revision it was read at, refused as the server refuses one.
function asNode(part: Part | { blank: string }, where: string): Node {
  if ('blank' in part) return { blank: `_:${part.blank}` };
  if ('iri' in part) {
    if (/^_:[\w.-]+$/.test(part.iri) && where !== 'property') return { blank: part.iri };      // a thing with no name
    if (!IRI.test(part.iri)) throw new Error(`The ${where} is not a full IRI: ${part.iri}`);
    return { iri: part.iri };
  }
  return { value: String(part.value), language: part.language || null,
           datatype: part.language ? RDF + 'langString' : part.datatype || XSD + 'string' };
}
function asStatement(t: Triple): RuleStatement {
  if ('value' in t.subject || !('iri' in t.predicate)) throw new Error('A statement\'s subject and property must be IRIs');
  return { s: asNode(t.subject, 'subject'), p: asNode(t.predicate, 'property').iri!, o: asNode(t.object, 'value'), ...(t.graph ? { g: asNode(t.graph, 'graph') } : {}) };
}
export async function change(source: string, path: string, body: Record<string, unknown>): Promise<Answer> {
  const was = find(source), draft: Draft = { ...was, history: [...was.history] };
  if (isPublished(draft.id)) return { accepted: false, refusal: 'This source is published read-only; download it and open the file to change a copy' };
  if (String(body.base_revision) !== String(draft.revision))
    return { accepted: false, refusal: 'The draft changed since it was read; read it again and retry' };
  if (path === 'undo') {
    const last = draft.history.pop();
    if (!last) return { accepted: false, refusal: 'There is no change to undo' };
    // Newest first: the added statements are the last ones, and each removed one goes back to its own place.
    draft.net = folded(netOf(was), last.removed.map(r => r.st), draft.statements.slice(draft.statements.length - last.added));
    const back = draft.statements.slice(0, draft.statements.length - last.added);
    for (const { at, st } of last.removed) back.splice(at, 0, st);
    draft.statements = back;
  } else {
    let add: RuleStatement[], remove: RuleStatement[];
    try { add = ((body.add as Triple[]) || []).map(asStatement); remove = ((body.remove as Triple[]) || []).map(asStatement); }
    catch (error) { return { accepted: false, refusal: (error as Error).message }; }
    if (!add.length && !remove.length) return { accepted: false, refusal: 'The change adds and removes nothing' };
    for (const st of remove) if (!draft.statements.some(x => sameStatement(x, st))) return { accepted: false, refusal: 'A statement to remove is not in the draft' };
    const marked = marksOf(draft.statements).flatMap(m => m.statements);
    if (remove.some(st => marked.some(m => sameStatement(m, st)) && !add.some(x => sameStatement(x, st))))
      return { accepted: false, refusal: 'This graph is a part of a larger one, and the statements that say so stay in it' };
    const left: RuleStatement[] = [], removed: Change['removed'] = [];
    draft.statements.forEach((st, at) => { if (remove.some(x => sameStatement(x, st))) removed.push({ at, st }); else left.push(st); });
    for (const st of add) if (left.some(x => sameStatement(x, st))) return { accepted: false, refusal: 'A statement to add is already in the draft' };
    const number = (draft.history[draft.history.length - 1]?.number || 0) + 1;
    draft.history.push({ number, at: new Date().toISOString(), note: String(body.note || ''), added: add.length, removed });
    draft.net = folded(netOf(was), add, removed.map(r => r.st));
    draft.history = draft.history.slice(-HISTORY);
    draft.statements = [...left, ...add];
  }
  draft.revision += 1;
  const g = new Graph(draft.statements), top = headerOf(g, draft.kind);
  if (top) { const t = g.terms.get(top); if (t?.labelled) draft.title = t.label; draft.description = t?.definition || draft.description; }
  const refusal = await store(draft, was.revision);
  if (refusal) return { accepted: false, refusal };
  told(source);
  return { accepted: true, revision: String(draft.revision), number: draft.history.length };
}

// Handing a graph over (spec 017 GF-14 to GF-16), as the server does it in src/prontoview/handover.py. A mark says a graph is a
// part of a larger one, cut down for a reader: the whole names the part, and the part names its reader.
function marksOf(statements: RuleStatement[]): { whole: Node; readers: Node[]; statements: RuleStatement[] }[] {
  const out: ReturnType<typeof marksOf> = [];
  for (const part of new Map(statements.filter(st => st.p === SUBSET).map(st => [keyOf(st.o), st.o])).values()) {
    const wholes = statements.filter(st => st.p === SUBSET && same(st.o, part)), readers = statements.filter(st => st.p === AUDIENCE && same(st.s, part));
    if (readers.length) out.push({ whole: wholes[0].s, readers: readers.map(st => st.o), statements: [...wholes, ...readers] });
  }
  return out;
}
// What a draft's changes come to with one more: what is put in and taken out again leaves nothing to hand over.
function folded(net: Net, add: RuleStatement[], remove: RuleStatement[]): Net {
  const out: Net = { add: [...net.add], remove: [...net.remove] };
  const move = (st: RuleStatement, mine: RuleStatement[], other: RuleStatement[]) => {
    const at = other.findIndex(x => sameStatement(x, st));
    if (at >= 0) other.splice(at, 1); else mine.push(st);
  };
  for (const st of remove) move(st, out.remove, out.add);
  for (const st of add) move(st, out.add, out.remove);
  return out;
}
function netOf(draft: Draft): Net {
  if (draft.net) return draft.net;
  // Newest first, each change is taken back to see what it did, then all are gathered in the order they were made.
  let now = draft.statements;
  const made: Net[] = [];
  for (const c of [...draft.history].reverse()) {
    made.unshift({ add: now.slice(now.length - c.added), remove: c.removed.map(r => r.st) });
    now = now.slice(0, now.length - c.added);
    for (const { at, st } of c.removed) now.splice(at, 0, st);
  }
  return made.reduce((net, c) => folded(net, c.add, c.remove), { add: [], remove: [] });
}
function toldOf(draft: Draft, graph: Graph): Pick<SourceInfo, 'dataset' | 'part' | 'unsent'> {
  const [mark, ...more] = marksOf(draft.statements), net = netOf(draft), own = draft.kind === 'data' ? dataset(graph) : null;
  const name = (n: Node) => (n.iri && graph.terms.get(n.iri)?.labelled ? graph.terms.get(n.iri)!.label : n.value ?? keyOf(n));
  return { ...(own ? { dataset: own } : {}), ...(mark ? { part: { whole: keyOf(mark.whole), readers: [mark, ...more].flatMap(m => m.readers).map(name) } } : {}),
           ...(net.add.length || net.remove.length ? { unsent: { added: net.add.length, removed: net.remove.length } } : {}) };
}
export async function handover(source: string): Promise<Handover> {
  const draft = find(source), { add, remove } = netOf(draft), [mark] = marksOf(draft.statements);
  if ([...add, ...remove].some(st => st.s.blank || st.o.blank || st.g?.blank)) throw new Error('A change here concerns a thing with no name. Nobody else can tell which one '
    + 'is meant, so the changes cannot be handed over as a list. Undo that change, or give the thing an address');
  const part = (n: Node): Part => (n.iri !== undefined ? { iri: n.iri } : { value: n.value ?? '', ...(n.language ? { language: n.language }
    : n.datatype && n.datatype !== XSD + 'string' ? { datatype: n.datatype } : {}) });
  const told = (st: RuleStatement): Triple => ({ subject: part(st.s), predicate: { iri: st.p }, object: part(st.o), ...(st.g ? { graph: part(st.g) } : {}) });
  const body = { add: add.map(told), remove: remove.map(told) };
  const notes = [`Changes made to ${draft.title} in ProntoView: ${add.length} added, ${remove.length} removed.`,
    ...(mark ? [`${draft.title} is a part of ${keyOf(mark.whole)}. Apply these changes to the whole; never put the part in its place.`] : [])];
  return { source, revision: String(draft.revision), ...body, update: add.length || remove.length ? await asUpdate(add, remove, notes) : '', checks: checks(source, body) };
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
  const found = direction === 'out' ? graph.leadsOut(iri).filter(st => st.p === predicate).map(st => st.o.iri!)
    : graph.leadsIn(iri).filter(st => st.p === predicate).map(st => st.s.iri!);
  return graph.sorted(new Set(found)).map(t => ({ iri: t.iri, label: t.label }));
}
// A crowded relation grouped by the class of its members first (change 042), as the server groups it.
const NO_CLASS = '-';
function classesOf(graph: Graph, iri: string): string[] {
  return (graph.bySubject.get(iri) || []).filter(st => st.p === TYPE && st.o.iri).map(st => st.o.iri!);
}
function byClass(graph: Graph, all: Member[]): ClassGroup[] | null {
  const counts = new Map<string, number>();
  let none = 0;
  for (const m of all) {
    const kinds = classesOf(graph, m.iri);
    if (!kinds.length) none += 1;
    for (const k of new Set(kinds)) counts.set(k, (counts.get(k) || 0) + 1);
  }
  const out: ClassGroup[] = [...counts.entries()].sort((a, b) => b[1] - a[1] || naturalKey(graph.terms.get(a[0])?.label || a[0]).localeCompare(naturalKey(graph.terms.get(b[0])?.label || b[0])))
    .map(([iri, count]) => ({ label: graph.terms.get(iri)?.label || local(iri), class: iri, count, open: count > GROUP_LIMIT }));
  if (none) out.push({ label: 'No class', class: NO_CLASS, count: none, open: none > GROUP_LIMIT });
  return out.length > 1 ? out : null;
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

// How the data lies on its ontology, as the server says it (views.mapping).
function mapping(graph: Graph) {
  const counts = new Map<string, Set<string>>();
  let untyped = 0;
  const used = new Set<string>();
  for (const t of graph.terms.values()) {
    if (t.layer !== 'data' || t.out === 0) continue;
    const own = graph.bySubject.get(t.iri) || [];
    if (!own.some(st => st.p === TYPE)) untyped++;
    for (const st of own) {
      used.add(st.p);
      if (st.p === TYPE && st.o.iri) { if (!counts.has(st.o.iri)) counts.set(st.o.iri, new Set()); counts.get(st.o.iri)!.add(t.iri); }
    }
  }
  const defined = (iri: string) => common(iri) || (graph.terms.get(iri)?.out || 0) > 0;
  const classes = [...counts.entries()].map(([iri, items]) => ({ iri, label: graph.terms.get(iri)?.label || local(iri), count: items.size, defined: defined(iri) }))
    .sort((a, b) => b.count - a.count || naturalKey(a.label).localeCompare(naturalKey(b.label))).slice(0, 200);
  const undefinedProperties = [...used].filter(p => !defined(p)).sort().map(iri => ({ iri, label: graph.terms.get(iri)?.label || local(iri) }));
  return { items: graph.layers().data, classes, untyped, undefined_classes: classes.filter(c => !c.defined), undefined_properties: undefinedProperties };
}
// Every item of the data checked against the rules, as the server's summary (conform.summary) gives it.
function summary(graph: Graph) {
  const items = graph.sorted([...graph.terms.values()].filter(t => t.layer === 'data' && t.out > 0).map(t => t.iri));
  let meets = 0, without = 0, warned = 0;
  const failing: { iri: string; label: string; problems: string[] }[] = [], problems = new Map<string, number>();
  for (const t of items.slice(0, 5000)) {
    const result = graph.check(t.iri);
    if (!result.rules) without++;
    else if (result.conforms) { meets++; if (result.warnings) warned++; }
    else {
      for (const p of result.problems) {
        if (p.severity !== 'Violation') continue;
        const rule = `${p.path ? `${graph.terms.get(p.path)?.label || local(p.path)}: ` : ''}${FAILED[p.constraint] || p.constraint}`;
        problems.set(rule, (problems.get(rule) || 0) + 1);
      }
      if (failing.length < 200) failing.push({ iri: t.iri, label: t.label,
        problems: result.problems.filter(p => p.severity === 'Violation').map(p => p.message).slice(0, 5) });
    }
  }
  const checked = Math.min(items.length, 5000);
  return { items: items.length, checked, conforming: meets, with_warnings: warned, without_rules: without, failing: checked - meets - without, examples: failing,
           commonest: [...problems.entries()].sort((a, b) => b[1] - a[1]).slice(0, 20).map(([rule, count]) => ({ rule, count })),
           complete: checked === items.length };
}

// The taxonomy, read as the server reads it (src/prontoview/views.py, change 049).
const CLASS_TYPES = [OWL + 'Class', RDFS + 'Class'], CONCEPT = SKOS + 'Concept', SCHEME = SKOS + 'ConceptScheme';
const NOT_TERMS = [OWL + 'Ontology', SCHEME, SH + 'NodeShape', SH + 'PropertyShape', OWL + 'Restriction'];
const USE_ORDER = [...CLASS_TYPES, CONCEPT];
// A link is never a term of the taxonomy (change 051): it is shown with the classes it connects.
const LINK_TYPES = [OWL + 'ObjectProperty', OWL + 'DatatypeProperty', RDF + 'Property'];
NOT_TERMS.push(...LINK_TYPES, OWL + 'AnnotationProperty');
const LINKS_SHOWN = 20;
const lower = (s: string) => s.toLowerCase();
// Python's order of tuples: each part compared by code point, as the server sorts them.
const before = (a: string[], b: string[]) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] < b[i] ? -1 : 1; return 0; };
const linkKey = (l: Link) => [l.direction === 'out' ? '0' : '1', lower(l.label), lower(l.other?.label || '')];
function linksOf(graph: Graph, iri: string): Link[] { return allLinks(graph, iri).slice(0, LINKS_SHOWN); }
function allLinks(graph: Graph, iri: string): Link[] {
  const found: Link[] = [];
  for (const [here, there, direction] of [[RDFS + 'domain', RDFS + 'range', 'out'], [RDFS + 'range', RDFS + 'domain', 'in']] as const)
    for (const p of linked(graph, iri, here, 'in')) {
      const others = linked(graph, p, there, 'out');
      for (const o of others.length ? others : [null])
        found.push({ ...member(graph, p), direction, other: o ? member(graph, o) : null });
    }
  return found.sort((a, b) => before(linkKey(a), linkKey(b)));
}
const withLinks = (graph: Graph, m: Member) => ({ ...m, definition: graph.terms.get(m.iri)?.definition ?? null, links: linksOf(graph, m.iri) });
function looseLinks(graph: Graph): { total: number; items: Member[] } {
  const loose = graph.sorted([...graph.terms.values()].filter(t => t.out > 0 && t.layer === 'ontology' && LINK_TYPES.includes(t.kind || '')
    && !linked(graph, t.iri, RDFS + 'domain', 'out').length && !linked(graph, t.iri, RDFS + 'range', 'out').length).map(t => t.iri));
  return { total: loose.length, items: loose.slice(0, MEMBERS_SHOWN).map(t => member(graph, t.iri)) };
}
const MEMBERS_SHOWN = 50;
export function termKey(label: string): string {
  const words = (label || '').match(/[A-Z]?[a-z]+|[A-Z]+(?![a-z])|[0-9]+|\p{L}+/gu) || [];
  return words.map(w => w.toLowerCase()).join(' ') || (label || '').toLowerCase();
}
const typesOf = (graph: Graph, iri: string) => (graph.bySubject.get(iri) || []).filter(st => st.p === TYPE && st.o.iri).map(st => st.o.iri!);
const linked = (graph: Graph, iri: string, p: string, direction: 'out' | 'in') => direction === 'out'
  ? (graph.bySubject.get(iri) || []).filter(st => st.p === p && st.o.iri).map(st => st.o.iri!)
  : (graph.byObject.get(iri) || []).filter(st => st.p === p && st.s.iri).map(st => st.s.iri!);
const isClass = (graph: Graph, iri: string) => typesOf(graph, iri).some(k => CLASS_TYPES.includes(k));
// The concepts a term names as its place: arc:inGroup always, dcterms:subject only from a class, as the server reads them.
const placedIn = (graph: Graph, iri: string) => [...linked(graph, iri, IN_GROUP, 'out'), ...(isClass(graph, iri) ? linked(graph, iri, SUBJECT, 'out') : [])];
const placedUnder = (graph: Graph, iri: string) => [...linked(graph, iri, IN_GROUP, 'in'), ...linked(graph, iri, SUBJECT, 'in').filter(c => isClass(graph, c))];
const member = (graph: Graph, iri: string): Member => ({ iri, label: graph.terms.get(iri)?.label || local(iri) });
function groupedFrom(graph: Graph, starts: string[]): Set<string> {
  const seen = new Set<string>(), queue = [...starts];
  while (queue.length) {
    const next = queue.shift()!;
    if (seen.has(next)) continue;
    seen.add(next);
    queue.push(...linked(graph, next, RDFS + 'subClassOf', 'in'));
  }
  return seen;
}
function taxonomyPlace(graph: Graph, iri: string): Place {
  const up = new Set<string>(), queue = [iri];
  while (queue.length) { const next = queue.shift()!; if (up.has(next)) continue; up.add(next); queue.push(...linked(graph, next, RDFS + 'subClassOf', 'out')); }
  const concepts = new Map<string, Member & { through: Member | null }>();
  for (const a of up) for (const c of placedIn(graph, a))
    if (!concepts.has(c)) concepts.set(c, { ...member(graph, c), through: a === iri ? null : member(graph, a) });
  const direct = graph.sorted(new Set(placedUnder(graph, iri)));
  return { concepts: graph.sorted(concepts.keys()).slice(0, MEMBERS_SHOWN).map(t => concepts.get(t.iri)!),
           classes: { total: direct.length ? groupedFrom(graph, direct.map(t => t.iri)).size : 0,
                      items: direct.slice(0, MEMBERS_SHOWN).map(t => member(graph, t.iri)) } };
}
// A large taxonomy is browsed by letter and by words (change 052), as the server files them.
export function initial(text: string): string {
  const first = Array.from((text || '').trim().normalize('NFKD'))[0] || '';
  const up = Array.from(first.toUpperCase())[0] || '';
  return /^\p{L}$/u.test(up) ? up : '#';
}
const wordsIn = (text: string) => (text || '').toLowerCase().match(/[\p{L}\p{N}_]+/gu) || [];
const kept = (label: string, letter: string | null, words: string[]) => {
  const folded = (label || '').toLowerCase();
  return (!letter || initial(label) === letter) && words.every(w => folded.includes(w));
};
function lettersOf(labels: string[]): { letter: string; count: number }[] {
  const counted = new Map<string, number>();
  for (const l of labels) { const k = initial(l); counted.set(k, (counted.get(k) || 0) + 1); }
  return [...counted.keys()].sort((a, b) => before([a === '#' ? '1' : '0', a], [b === '#' ? '1' : '0', b])).map(letter => ({ letter, count: counted.get(letter)! }));
}
function taxonomy(graph: Graph, offset: number, chosen = '', q = ''): Taxonomy {
  const letter = Array.from(chosen.trim().toUpperCase())[0] || null, words = wordsIn(q);
  const named = [...graph.terms.values()].filter(t => t.out > 0);
  const ofType = (types: string[]) => named.filter(t => typesOf(graph, t.iri).some(k => types.includes(k)));
  const concepts = ofType([CONCEPT]), classes = ofType(CLASS_TYPES), classSet = new Set(classes.map(t => t.iri));
  const grouped = groupedFrom(graph, graph.statements.filter(st => st.s.iri && st.o.iri
    && (st.p === IN_GROUP || (st.p === SUBJECT && isClass(graph, st.s.iri)))).map(st => st.s.iri!));
  const groupedClasses = classes.filter(t => grouped.has(t.iri)).length;
  const lone = graph.sorted(classes.filter(t => !grouped.has(t.iri)
    && !linked(graph, t.iri, RDFS + 'subClassOf', 'out').some(p => classSet.has(p) && !grouped.has(p))).map(t => t.iri));
  const result: Taxonomy = { declared: concepts.length > 0, offset,
    counts: { schemes: ofType([SCHEME]).length, concepts: concepts.length, classes: classes.length, grouped: groupedClasses,
              ungrouped: classes.length - groupedClasses },
    ungrouped: { total: 0, items: [] }, loose_links: looseLinks(graph), letter, q, letters: [] };
  const loneKept = lone.filter(t => kept(t.label, letter, words));
  result.ungrouped = { total: loneKept.length, items: loneKept.slice(offset, offset + PAGE).map(t => withLinks(graph, member(graph, t.iri))) };
  if (result.declared) {
    const every = graph.sorted(concepts.map(t => t.iri));
    result.letters = lettersOf(every.map(t => t.label));
    const chosenConcepts = every.filter(t => kept(t.label, letter, words));
    const page = chosenConcepts.slice(offset, offset + PAGE);
    result.concepts = { total: chosenConcepts.length, offset, items: page.map((t): ConceptRow => ({ ...member(graph, t.iri), definition: t.definition, synonyms: t.synonyms,
      schemes: graph.sorted([...linked(graph, t.iri, SKOS + 'inScheme', 'out'), ...linked(graph, t.iri, SKOS + 'topConceptOf', 'out')]).slice(0, 5).map(s => member(graph, s.iri)),
      broader: graph.sorted([...linked(graph, t.iri, SKOS + 'broader', 'out'), ...linked(graph, t.iri, SKOS + 'narrower', 'in')]).slice(0, 5).map(s => member(graph, s.iri)),
      classes: (c => ({ ...c, items: c.items.map(m => withLinks(graph, m)) }))(taxonomyPlace(graph, t.iri).classes) })) };
  } else {
    const keys = new Map<string, Term[]>();
    for (const t of graph.sorted(named.filter(t => t.layer === 'ontology' && !NOT_TERMS.includes(t.kind || '')).map(t => t.iri))) {
      const key = termKey(t.label);
      if (!keys.has(key)) keys.set(key, []);
      keys.get(key)!.push(t);
    }
    const order = (t: Term) => { const at = USE_ORDER.indexOf(t.kind || ''); return at < 0 ? USE_ORDER.length : at; };
    result.letters = lettersOf([...keys.keys()]);
    const keptKeys = [...keys.entries()].filter(([key]) => kept(key, letter, words));
    const items = keptKeys.slice(offset, offset + PAGE).map(([key, all]): TermRow => {
      const uses = all.slice(0, MEMBERS_SHOWN).sort((a, b) => order(a) - order(b)), main = uses[0];
      const above = graph.sorted(main.parents)[0];
      return { key, iri: main.iri, label: main.label, definition: main.definition, synonyms: main.synonyms,
               broader: above ? member(graph, above.iri) : null,
               uses: uses.map(u => ({ ...member(graph, u.iri), kind: u.kind, kind_label: u.kind ? graph.terms.get(u.kind)?.label || local(u.kind) : null })),
               links: linksOf(graph, main.iri) };
    });
    result.terms = { total: keptKeys.length, offset, items };
  }
  return result;
}

// The VOWL 2 notation (change 056), as src/prontoview/notation.py reads it: the element each term is drawn as.
const THING = OWL + 'Thing', LITERAL = RDFS + 'Literal';
const DATATYPES = [RDF + 'langString', RDF + 'PlainLiteral', RDF + 'XMLLiteral', RDF + 'HTML', RDF + 'JSON'];
const OBJECT_ONLY = ['ObjectProperty', 'InverseFunctionalProperty', 'TransitiveProperty', 'SymmetricProperty', 'AsymmetricProperty',
  'ReflexiveProperty', 'IrreflexiveProperty'].map(t => OWL + t);
const PROPERTY_TYPES = [...OBJECT_ONLY, OWL + 'DatatypeProperty', OWL + 'FunctionalProperty', OWL + 'AnnotationProperty', RDF + 'Property'];
const PROPERTY_ELEMENTS: (Element | null)[] = ['object-property', 'datatype-property', 'rdf-property', 'annotation-property'];
const FOCUS_LINKS = 40;
function elementOf(graph: Graph, iri: string): Element | null {
  if (iri === THING) return 'thing';
  if (iri === LITERAL) return 'literal';
  const types = new Set((graph.bySubject.get(iri) || []).filter(st => st.p === TYPE && st.o.iri).map(st => st.o.iri!));
  if (iri.startsWith(XSD) || DATATYPES.includes(iri) || types.has(RDFS + 'Datatype')) return 'datatype';
  const t = graph.terms.get(iri);
  let kind: Element | null = null;
  if (types.has(OWL + 'DatatypeProperty')) kind = 'datatype-property';
  else if (OBJECT_ONLY.some(o => types.has(o)) || types.has(OWL + 'FunctionalProperty')) kind = 'object-property';
  else if (types.has(OWL + 'AnnotationProperty')) kind = 'annotation-property';
  else if (types.has(RDF + 'Property')) kind = 'rdf-property';
  else if (types.has(OWL + 'Class')) kind = 'class';
  else if (types.has(RDFS + 'Class')) kind = 'rdfs-class';
  else if (types.has(SH + 'NodeShape') || types.has(SH + 'PropertyShape')) kind = 'shape';
  else if (types.has(SKOS + 'ConceptScheme')) kind = 'scheme';
  else if (types.has(SKOS + 'Concept') || types.has(SKOS + 'Collection')) kind = 'concept';
  else if (!t || t.out === 0) return 'external';
  return kind && t?.deprecated ? 'deprecated' : kind;
}
const endOf = (graph: Graph, iri: string): End => ({ ...member(graph, iri), element: elementOf(graph, iri) });
function endsOf(graph: Graph, iri: string): { domain: End[]; range: End[] } {
  const side = (p: string) => graph.sorted(linked(graph, iri, p, 'out')).map(t => endOf(graph, t.iri));
  return { domain: side(RDFS + 'domain'), range: side(RDFS + 'range') };
}
function treeItem(graph: Graph, t: Term, withParents = false): TreeItem {
  const element = elementOf(graph, t.iri);
  const item: TreeItem = { iri: t.iri, label: t.label, kind: t.kind, children: t.children.size, element };
  if (withParents) item.other_parents = t.parents.size - 1;
  if (PROPERTY_ELEMENTS.includes(element)) Object.assign(item, endsOf(graph, t.iri));
  return item;
}
function focusLinks(graph: Graph, iri: string): { total: number; items: FocusLink[] } {
  const every = allLinks(graph, iri);
  return { total: every.length, items: every.slice(0, FOCUS_LINKS).map(l => ({ ...l, element: elementOf(graph, l.iri),
    other: l.other ? { ...l.other, element: elementOf(graph, l.other.iri) } : null })) };
}

// The perspectives (change 060), read as src/prontoview/views.py and diagram.py read them: each section of the tree keeps
// its own edges, and each perspective is a graph of nodes and edges for the VOWL and UML visualisations.
const VOCABULARY_VIA = [SKOS + 'broader', SKOS + 'narrower', SKOS + 'topConceptOf', SKOS + 'hasTopConcept', SKOS + 'member', IN_GROUP, SUBJECT];
const LINKS_VIA = [RDFS + 'subPropertyOf'];
const CONCEPT_KINDS = [SKOS + 'Concept', SKOS + 'ConceptScheme', SKOS + 'Collection'];
type Section = 'hierarchy' | 'vocabulary' | 'links';
type Perspective = 'concepts' | 'vocabulary' | 'hierarchy' | 'links' | 'rules';
function sectionOf(value: unknown): Section {
  if (value === undefined || value === '' || value === 'classes') return 'hierarchy';
  if (value === 'hierarchy' || value === 'vocabulary' || value === 'links') return value;
  throw new Error('Ask for the hierarchy, the vocabulary or the links');
}
const inSection = (via: string, section: Section) => section === 'vocabulary' ? VOCABULARY_VIA.includes(via)
  : section === 'links' ? LINKS_VIA.includes(via) : !VOCABULARY_VIA.includes(via) && !LINKS_VIA.includes(via);
function sectionTree(graph: Graph, section: Section) {
  const children = new Map<string, Set<string>>(), parents = new Map<string, Set<string>>();
  for (const e of graph.tree) if (inSection(e.via, section)) {
    if (!children.has(e.parent)) children.set(e.parent, new Set());
    if (!parents.has(e.child)) parents.set(e.child, new Set());
    children.get(e.parent)!.add(e.child); parents.get(e.child)!.add(e.parent);
  }
  return { children: (iri: string) => children.get(iri) || new Set<string>(), parents: (iri: string) => parents.get(iri) || new Set<string>() };
}
function sectionItem(graph: Graph, t: Term, section: Section, withParents = false): TreeItem {
  const tree = sectionTree(graph, section);
  const item = treeItem(graph, t, withParents);
  item.children = tree.children(t.iri).size;
  if (withParents) item.other_parents = tree.parents(t.iri).size - 1;
  return item;
}
function sectionTops(graph: Graph, section: Section, inLayer: (t: Term) => boolean): Term[] {
  const tree = sectionTree(graph, section);
  // A parent the source only names, such as prov:Entity above its own classes, is a top as the server counts it (#51):
  // a term needs statements of its own only when nothing in this section hangs beneath it.
  const named = [...graph.terms.values()].filter(t => (t.out > 0 || tree.children(t.iri).size > 0) && inLayer(t) && tree.parents(t.iri).size === 0);
  const kind = (t: Term) => t.kind || '';
  const bySize = (a: Term, b: Term) => graph.size(b.iri) - graph.size(a.iri) || naturalKey(a.label).localeCompare(naturalKey(b.label));
  if (section === 'links') return graph.sorted(named.filter(t => PROPERTY_TYPES.includes(kind(t))).map(t => t.iri));
  if (section === 'vocabulary') return named.filter(t => CONCEPT_KINDS.includes(kind(t))).sort(bySize);
  return named.filter(t => !PROPERTY_TYPES.includes(kind(t)) && !CONCEPT_KINDS.includes(kind(t))
                           && (CLASS_TYPES.includes(kind(t)) || tree.children(t.iri).size > 0)).sort(bySize);
}
function perspectiveOf(value: unknown): Perspective {
  if (value === undefined || value === '') return 'hierarchy';
  if (value === 'concepts' || value === 'vocabulary' || value === 'hierarchy' || value === 'links' || value === 'rules') return value;
  throw new Error('Ask for the concepts, the vocabulary, the hierarchy, the links or the rules');
}
function mapOf(graph: Graph, perspective: Perspective, iri: string, limit: number, inLayer: (t: Term) => boolean) {
  if (perspective === 'concepts') return concepts.mapLevel(graph, iri && graph.get(iri).iri, limit, iri ? graph.brief(graph.get(iri)) : null);
  if (perspective === 'links' || perspective === 'rules') {
    const counts = new Map<string, number>();
    let loose = 0;
    if (perspective === 'links') {
      for (const t of graph.terms.values()) if (t.out > 0 && t.layer === 'ontology' && PROPERTY_TYPES.includes(t.kind || '')) {
        const domains = linked(graph, t.iri, RDFS + 'domain', 'out');
        if (!domains.length) loose++;
        for (const d of domains) counts.set(d, (counts.get(d) || 0) + 1);
      }
    } else {
      for (const st of graph.statements) if (st.p === SH + 'targetClass' && st.o.iri)
        counts.set(st.o.iri, (counts.get(st.o.iri) || 0) + (graph.bySubject.get(keyOf(st.s)) || []).filter(x => x.p === SH + 'property').length);
    }
    const rows = [...counts.entries()].map(([i, n]) => ({ iri: i, label: graph.terms.get(i)?.label || local(i), n }))
      .sort((a, b) => b.n - a.n || before([lower(a.label)], [lower(b.label)]));
    return { centre: null, total: rows.length, shown: Math.min(rows.length, limit), perspective,
             outside: loose ? [{ namespace: 'links from no named class', count: loose }] : [],
             items: rows.slice(0, limit).map(r => ({ iri: r.iri, label: r.label, size: Math.max(1, r.n), children: 0, kind: graph.terms.get(r.iri)?.kind || null })) };
  }
  const section = sectionOf(perspective), tree = sectionTree(graph, section);
  // A tile is sized by the distinct terms under it in this perspective alone, as the server sizes it.
  const sizeOf = (start: string) => {
    const seen = new Set<string>([start]), queue = [start];
    while (queue.length) for (const c of tree.children(queue.pop()!)) if (!seen.has(c)) { seen.add(c); queue.push(c); }
    return seen.size;
  };
  const brief = (t: Term, children: number) => ({ iri: t.iri, label: t.label, size: sizeOf(t.iri), children, kind: t.kind });
  if (iri) {
    const level = graph.sorted(tree.children(graph.get(iri).iri)).sort((a, b) => sizeOf(b.iri) - sizeOf(a.iri));
    return { centre: graph.brief(graph.get(iri)), total: level.length, shown: Math.min(level.length, limit), outside: [], perspective,
             items: level.slice(0, limit).map(t => brief(t, tree.children(t.iri).size)) };
  }
  const tops = sectionTops(graph, section, inLayer);
  const level = tops.filter(t => tree.children(t.iri).size > 0), lone = tops.length - level.length;
  return { centre: null, total: level.length, shown: Math.min(level.length, limit), perspective,
           outside: lone ? [{ namespace: section === 'hierarchy' ? 'in no hierarchy' : 'in no broader term', count: lone }] : [],
           items: level.slice(0, limit).map(t => brief(t, tree.children(t.iri).size)) };
}

const CHARACTERISTICS: Record<string, string> = { FunctionalProperty: 'functional', InverseFunctionalProperty: 'inverse functional',
  TransitiveProperty: 'transitive', SymmetricProperty: 'symmetric', AsymmetricProperty: 'asymmetric', ReflexiveProperty: 'reflexive',
  IrreflexiveProperty: 'irreflexive' };
const OPERATORS: [string, 'union' | 'intersection' | 'complement'][] = [[OWL + 'unionOf', 'union'], [OWL + 'intersectionOf', 'intersection'], [OWL + 'complementOf', 'complement']];
const DIAGRAM_LIMIT = 80, DIAGRAM_MAX = 300;
function cardinality(low: number | null, high: number | null): string | null {
  if (low === null && high === null) return null;
  if (low !== null && high !== null && low === high) return String(low);
  return `${low ?? 0}..${high ?? '*'}`;
}
const BRANCHES = 60;      // the most relationships drawn each way from one thing, as src/prontoview/diagram.py has it
function diagramOf(graph: Graph, perspective: Drawn, asked: string, limit: number, together: string[] = []): Diagram {
  // In the concepts a class is found by the concept it falls into (change 094).
  const focus = asked && perspective === 'concepts' ? concepts.nearest(graph, asked) : asked;
  // Nodes are kept by their key: an IRI, or a blank node's key in the draft.
  const nodes = new Map<string, DiagramNode>(), edges = new Map<string, DiagramEdge>(), alias = new Map<string, string>();
  const queue: string[] = [], seen = new Set<string>();
  let more = false;
  const name = (i: string) => graph.terms.get(i)?.label || local(i);
  const blanks = new Set<string>();
  for (const st of graph.statements) { if (st.s.blank) blanks.add(st.s.blank); if (st.o.blank) blanks.add(st.o.blank); }
  const named = (k: string) => !blanks.has(k);
  const objects = (s: string, p: string) => (graph.bySubject.get(s) || []).filter(st => st.p === p && (st.o.iri || st.o.blank)).map(st => keyOf(st.o));
  const literals = (s: string, p: string) => (graph.bySubject.get(s) || []).filter(st => st.p === p && st.o.value !== undefined).map(st => st.o.value!);
  const subjects = (p: string, o: string) => (graph.byObject.get(o) || []).filter(st => st.p === p).map(st => keyOf(st.s));
  const types = (k: string) => new Set(objects(k, TYPE));
  const items = (head: string | undefined) => {
    const found: string[] = [], visited = new Set<string>();
    while (head && head !== RDF + 'nil' && !visited.has(head) && found.length < 50) {
      visited.add(head);
      const first = objects(head, RDF + 'first'); if (first.length) found.push(first[0]);
      head = objects(head, RDF + 'rest')[0];
    }
    return found;
  };
  const number = (k: string, ...ps: string[]) => {
    for (const p of ps) for (const v of literals(k, p)) { const n = parseInt(v, 10); if (!Number.isNaN(n)) return n; }
    return null;
  };
  const keyFor = (k: string) => alias.get(k) || k;
  const idOf = (k: string) => (named(k) ? k : `_:${k}`);
  const node = (k: string, enqueue = true, extra: Partial<DiagramNode> = {}) => {
    const key = keyFor(k);
    if (!nodes.has(key)) {
      nodes.set(key, { id: idOf(key), iri: named(key) ? key : null, label: null, element: null, ...extra });
      if (enqueue && !seen.has(key)) queue.push(key);
    }
    return key;
  };
  const copy = (iri: string, owner: string) => {
    const key = `${iri}~${owner}`;
    if (!nodes.has(key)) nodes.set(key, { id: key, iri, label: null, element: null, copy: true });
    return key;
  };
  const edge = (kind: DiagramEdge['kind'], from: string, to: string, iri: string | null = null, extra: Partial<DiagramEdge> = {}) => {
    const key = kind === 'disjoint' ? `${kind} ${[from, to].sort().join(' ')}` : `${kind} ${from} ${to} ${iri || ''}`;
    if (!edges.has(key)) edges.set(key, { id: `e${edges.size}`, kind, from, to, iri, label: null, element: null, ...extra });
    return edges.get(key)!;
  };
  const full = () => nodes.size >= limit;
  const hasOperator = (k: string) => OPERATORS.some(([p]) => objects(k, p).length > 0);
  const operator = (k: string, key: string) => {
    for (const [p, name] of OPERATORS) for (const head of objects(k, p)) {
      const members = name === 'complement' ? [head] : items(head);
      nodes.get(key)!.operator = name;
      for (const m of members) edge('set', key, node(m), null, { operator: name });
      return true;
    }
    return false;
  };
  const isClassKey = (k: string) => CLASS_TYPES.some(c => types(k).has(c));
  const expandHierarchy = (k: string, key: string) => {
    if (!named(k)) { operator(k, key); return; }
    for (const parent of objects(k, RDFS + 'subClassOf')) if (named(parent) || hasOperator(parent)) edge('subclass', key, node(parent));
    for (const child of subjects(RDFS + 'subClassOf', k)) if (named(child)) edge('subclass', node(child), key);
    for (const other of [...objects(k, OWL + 'equivalentClass'), ...subjects(OWL + 'equivalentClass', k)]) {
      if (named(other) && other !== key) {
        if (!nodes.has(other) && !seen.has(other)) {
          alias.set(other, key); seen.add(other);
          const n = nodes.get(key)!; (n.equivalent ||= []).push({ iri: other, label: null });
          expandHierarchy(other, key);
        }
      } else if (!named(other)) operator(other, key);
    }
    operator(k, key);
    for (const other of [...objects(k, OWL + 'disjointWith'), ...subjects(OWL + 'disjointWith', k)]) if (named(other)) edge('disjoint', key, node(other));
    for (const group of subjects(OWL + 'members', k)) if (types(group).has(OWL + 'AllDisjointClasses'))
      for (const other of items(objects(group, OWL + 'members')[0]).slice(0, 10)) if (named(other) && other !== key) edge('disjoint', key, node(other));
    for (const e of graph.tree) if (inSection(e.via, 'hierarchy') && e.via !== RDFS + 'subClassOf') {
      if (e.child === k) edge('parent', key, node(e.parent), e.via);
      if (e.parent === k) edge('parent', node(e.child), key, e.via);
    }
  };
  const linkEnd = (ends: string[], datatypeLink: boolean, owner: string) => {
    const found: string[] = [];
    for (const end of ends) {
      if (named(end)) {
        const el = elementOf(graph, end);
        found.push(el === 'datatype' || el === 'literal' || el === 'thing' ? copy(end, owner) : node(end));
      } else if (hasOperator(end)) found.push(node(end));
    }
    if (!found.length) found.push(copy(datatypeLink ? RDFS + 'Literal' : OWL + 'Thing', owner));
    return found;
  };
  const link = (p: string, fromKey?: string, toKey?: string) => {
    const ts = types(p);
    const sources = fromKey ? [fromKey] : linkEnd(objects(p, RDFS + 'domain'), false, `${p} domain`);
    const targets = toKey ? [toKey] : linkEnd(objects(p, RDFS + 'range'), ts.has(OWL + 'DatatypeProperty'), p);
    const characteristics = [...ts].sort().filter(t => t.startsWith(OWL) && CHARACTERISTICS[t.slice(OWL.length)]).map(t => CHARACTERISTICS[t.slice(OWL.length)]);
    const inverse = [...objects(p, OWL + 'inverseOf'), ...subjects(OWL + 'inverseOf', p)].find(named);
    const made: DiagramEdge[] = [];
    for (const s of sources) for (const t of targets) {
      if (inverse) {
        const twin = [...edges.values()].find(e => e.kind === 'property' && e.iri === inverse && e.from === t && e.to === s);
        if (twin) { twin.inverse ||= { iri: p, label: null }; made.push(twin); continue; }
      }
      const e = edge('property', s, t, p);
      if (characteristics.length) e.characteristics = characteristics;
      made.push(e);
    }
    return made;
  };
  const expandLinks = (k: string, key: string) => {
    if (!named(k)) { operator(k, key); return; }
    if (PROPERTY_TYPES.some(t => types(k).has(t))) { link(k); return; }
    for (const p of subjects(RDFS + 'domain', k)) if (named(p)) link(p, key);
    for (const p of subjects(RDFS + 'range', k)) if (named(p)) link(p, undefined, key);
    for (const r of [...objects(k, RDFS + 'subClassOf'), ...objects(k, OWL + 'equivalentClass')]) {
      if (named(r)) continue;
      const on = objects(r, OWL + 'onProperty');
      if (!on.length || !named(on[0])) continue;
      const p = on[0];
      let quantifier: 'some' | 'all' | undefined, filler: string | undefined;
      for (const [pred, q] of [[OWL + 'someValuesFrom', 'some'], [OWL + 'allValuesFrom', 'all']] as const) {
        const f = objects(r, pred); if (f.length) { quantifier = q; filler = f[0]; }
      }
      filler ||= [...objects(r, OWL + 'onClass'), ...objects(r, OWL + 'onDataRange')][0];
      const exact = number(r, OWL + 'cardinality', OWL + 'qualifiedCardinality');
      const low = exact ?? number(r, OWL + 'minCardinality', OWL + 'minQualifiedCardinality');
      const high = exact ?? number(r, OWL + 'maxCardinality', OWL + 'maxQualifiedCardinality');
      const target = filler !== undefined ? linkEnd([filler], false, `${p} ${key}`)[0] : undefined;
      // A restriction that names no class is on the line to the link's range, whatever order it is read in.
      const ends = new Set(target !== undefined ? [target] : linkEnd(objects(p, RDFS + 'range'), types(p).has(OWL + 'DatatypeProperty'), p));
      const existing = [...edges.values()].filter(e => e.kind === 'property' && ends.has(e.iri === p ? e.to : e.from)
        && ((e.iri === p && e.from === key) || (e.inverse?.iri === p && e.to === key)));
      for (const e of existing.length ? existing : link(p, key, target)) {
        const said = e.iri === p ? e : e.inverse!;
        if (quantifier) said.quantifier = quantifier;
        if (low !== null || high !== null) said.cardinality = cardinality(low, high)!;
      }
    }
  };
  const arrange = (k: string, key: string) => {
    for (const p of [...objects(k, SKOS + 'broader'), ...subjects(SKOS + 'narrower', k)]) edge('broader', key, node(p));
    for (const c of [...subjects(SKOS + 'broader', k), ...objects(k, SKOS + 'narrower')]) edge('broader', node(c), key);
    for (const sc of [...objects(k, SKOS + 'topConceptOf'), ...subjects(SKOS + 'hasTopConcept', k)]) edge('top', key, node(sc));
    for (const t of [...subjects(SKOS + 'topConceptOf', k), ...objects(k, SKOS + 'hasTopConcept')]) edge('top', node(t), key);
    for (const m of objects(k, SKOS + 'member')) edge('member', node(m), key);
    for (const o of objects(k, SKOS + 'related')) if (named(o)) edge('related', key, node(o));
  };
  const expandVocabulary = (k: string, key: string) => {
    if (!named(k)) return;
    arrange(k, key);
    for (const c of [...objects(k, IN_GROUP), ...(isClassKey(k) ? objects(k, SUBJECT) : [])]) if (named(c)) edge('in-concept', key, node(c));
    for (const c of [...subjects(IN_GROUP, k), ...subjects(SUBJECT, k).filter(isClassKey)]) if (named(c)) edge('in-concept', node(c), key);
  };
  // The concepts among themselves; one that only says which scheme it is in, with nothing broader, is joined to that scheme.
  const expandConcepts = (k: string, key: string) => {
    if (!named(k)) return;
    arrange(k, key);
    const above = (c: string) => objects(c, SKOS + 'broader').length + subjects(SKOS + 'narrower', c).length > 0;
    const top = (c: string, scheme: string) => objects(c, SKOS + 'topConceptOf').includes(scheme) || subjects(SKOS + 'hasTopConcept', c).includes(scheme);
    for (const scheme of objects(k, SKOS + 'inScheme')) if (named(scheme) && !above(k) && !top(k, scheme)) edge('in-scheme', key, node(scheme));
    for (const c of subjects(SKOS + 'inScheme', k)) if (named(c) && !above(c) && !top(c, k)) edge('in-scheme', node(c), key);
  };
  const constraints = (shape: string, owner: string) => {
    for (const ps of objects(shape, SH + 'property')) {
      const path = objects(ps, SH + 'path').find(named);
      const low = number(ps, SH + 'minCount'), high = number(ps, SH + 'maxCount');
      const place = `${owner} ${path || idOf(ps)}`;
      let target: string | undefined;
      for (const c of objects(ps, SH + 'class')) if (named(c)) target = node(c);
      for (const d of objects(ps, SH + 'datatype')) if (named(d)) target = copy(d, place);
      for (const n of objects(ps, SH + 'node')) if (named(n)) target = node(n);
      target ||= copy(OWL + 'Thing', place);
      edge('constraint', owner, target, path || null, { cardinality: cardinality(low, high) });
    }
  };
  const expandRules = (k: string, key: string) => {
    if (!named(k)) return;
    const ts = types(k), classy = isClassKey(k);
    if (ts.has(SH + 'NodeShape') && !classy) {
      const targets = objects(k, SH + 'targetClass').filter(named);
      for (const t of targets) edge('targets', key, node(t));
      if (!targets.length) constraints(k, key);
      return;
    }
    for (const shape of subjects(SH + 'targetClass', k)) {
      const sk = node(shape, false, { shape: true }); seen.add(sk);
      edge('targets', sk, key); constraints(shape, key);
    }
    if (ts.has(SH + 'NodeShape')) constraints(k, key);
  };
  // A thing, with every relationship out of it and those that lead to it from other things.
  const expandData = (k: string, key: string) => {
    if (graph.terms.get(k)?.layer !== 'data') return;
    for (const inward of [false, true]) {
      const end = (st: RuleStatement) => (inward ? st.s.iri! : st.o.iri!), found = new Map<string, RuleStatement>();
      for (const st of inward ? graph.leadsIn(k) : graph.leadsOut(k)) if (st.p !== TYPE && !(inward && graph.terms.get(end(st))?.layer !== 'data')) found.set(`${end(st)} ${st.p}`, st);
      const label = (st: RuleStatement) => naturalKey(name(end(st)));
      let taken = 0;
      for (const st of [...found.values()].sort((a, b) => before([label(a), end(a), a.p], [label(b), end(b), b.p]))) {
        if (taken >= BRANCHES || (!nodes.has(end(st)) && full())) { more = true; break; }
        taken++;
        const other = node(end(st));
        if (inward) edge('property', other, key, st.p); else edge('property', key, other, st.p);
      }
    }
  };
  const expand = { data: expandData, hierarchy: expandHierarchy, links: expandLinks, concepts: expandConcepts, vocabulary: expandVocabulary, rules: expandRules }[perspective];
  const seeds = (): string[] => {
    if (perspective === 'data') return graph.sorted([...graph.terms.values()].filter(t => t.layer === 'data' && t.out > 0).map(t => t.iri))
      .sort((a, b) => (b.inn + b.out) - (a.inn + a.out)).map(t => t.iri);
    const ontology = [...graph.terms.values()].filter(t => t.layer === 'ontology' && t.out > 0);
    const by = (kinds: string[]) => ontology.filter(t => kinds.includes(t.kind || ''))
      .sort((a, b) => b.children.size - a.children.size || (b.inn + b.out) - (a.inn + a.out) || naturalKey(a.label).localeCompare(naturalKey(b.label))).map(t => t.iri);
    if (perspective === 'concepts' || perspective === 'vocabulary') return by(CONCEPT_KINDS);
    if (perspective === 'rules') return by([SH + 'NodeShape']);
    if (perspective === 'links') {
      const used = new Map<string, number>();
      for (const st of graph.statements) if ((st.p === RDFS + 'domain' || st.p === RDFS + 'range') && st.o.iri) used.set(st.o.iri, (used.get(st.o.iri) || 0) + 1);
      const ends = [...used.entries()].filter(([i]) => !['datatype', 'literal', 'thing'].includes(elementOf(graph, i) || ''))
        .sort((a, b) => b[1] - a[1] || naturalKey(graph.terms.get(a[0])?.label || '').localeCompare(naturalKey(graph.terms.get(b[0])?.label || ''))).map(([i]) => i);
      return [...ends, ...graph.sorted(ontology.filter(t => PROPERTY_TYPES.includes(t.kind || '')).map(t => t.iri)).map(t => t.iri)];
    }
    return by(CLASS_TYPES);
  };
  const isLink = (k: string) => perspective === 'links' && PROPERTY_TYPES.some(t => types(k).has(t));
  if (focus && isLink(focus)) link(focus);
  // Each item an address names is drawn, whatever else there is room for (spec 005 V-65).
  const marked = new Map<string, string[]>();
  for (const each of new Set(together)) {
    const at = perspective === 'concepts' ? concepts.nearest(graph, each) : each;
    if (at) (marked.get(at) ?? marked.set(at, []).get(at)!).push(each);
  }
  if (marked.size) for (const each of [...(focus && !isLink(focus) ? [focus] : []), ...marked.keys()]) if (isLink(each)) link(each); else node(each);
  for (const seed of [...(focus ? [focus] : []), ...seeds()]) {
    if (full()) { more = true; break; }
    if (seen.has(keyFor(seed))) continue;
    if (perspective === 'links' && PROPERTY_TYPES.some(t => types(seed).has(t))) { seen.add(seed); link(seed); }
    else node(seed);
    while (queue.length) {
      if (full()) { more = true; break; }
      const key = queue.shift()!;
      if (seen.has(key)) continue;
      seen.add(key);
      expand(key, key);
    }
  }
  if (queue.length) more = true;
  // Names and elements, as diagram.py's finish gives them; edges name their ends by the nodes' ids.
  for (const n of nodes.values()) {
    if (n.iri) { n.label = name(n.iri); n.element = elementOf(graph, n.iri); }
    if (perspective === 'data' && n.iri && graph.terms.get(n.iri)?.layer === 'data') {
      n.element = 'item'; n.classes = graph.sorted(new Set(typesOf(graph, n.iri))).map(t => ({ iri: t.iri, label: t.label }));
    }
    // A concept of another ontology, named here and not described, is a concept still.
    if (n.iri && perspective === 'concepts' && (!n.element || n.element === 'external')) n.element = 'concept';
    if (n.operator && !n.iri) { n.element = n.operator; n.label = n.operator[0].toUpperCase() + n.operator.slice(1); }
    if (n.shape && !n.iri) { n.element = 'shape'; n.label = 'Shape'; }
    for (const q of n.equivalent || []) q.label = name(q.iri);
    if (focus && n.iri === focus) n.focus = true;
    if (n.iri && marked.has(n.iri) && !n.copy) n.named = marked.get(n.iri);
  }
  const ids = (k: string) => nodes.get(k)?.id ?? k;
  for (const e of edges.values()) {
    e.from = ids(e.from); e.to = ids(e.to);
    if (e.iri) { e.label = name(e.iri); e.element = elementOf(graph, e.iri); }
    if (e.inverse) e.inverse.label = name(e.inverse.iri);
    if (focus && e.iri === focus) e.focus = true;
    const carried = [e.iri, e.inverse?.iri].flatMap(i => (i && marked.get(i)) || []);
    if (carried.length) e.named = carried;
  }
  const sorted = [...nodes.values()].sort((a, b) => Number(!a.focus) - Number(!b.focus) || before([lower(a.label || ''), a.id], [lower(b.label || ''), b.id]));
  return { perspective, focus: focus || null, nodes: sorted, edges: [...edges.values()], complete: !more, limit };
}

// What goes when a thing goes, or when one relationship of it does, as src/prontoview/items.py works it out: what is said of
// it, what leads to it from other things, and what is said of the things with no name that nothing else leads to.
function removal(graph: Graph, iri: string, predicate: string, value: string): Removal {
  const about = graph.about(iri), into = predicate ? [] : graph.said.filter(st => keyOf(st.o) === iri && keyOf(st.s) !== iri && st.o.value === undefined);
  const first = predicate ? about.filter(st => st.p === predicate && st.o.value === undefined && keyOf(st.o) === value) : about;
  if (predicate && !first.length) throw new Error('There is no such relationship in this draft');
  const leading = into.filter(st => st.p !== RDF + 'first' && st.p !== RDF + 'rest');
  const gone = new Set([...first, ...leading]), within: RuleStatement[] = [];
  const unnamed = (n: Node) => (n.blank || n.iri?.startsWith('_:') ? keyOf(n) : null);
  const queue = first.map(st => unnamed(st.o)).filter((k): k is string => !!k && k !== iri);
  while (queue.length) {
    const thing = queue.pop()!;
    if (graph.said.some(st => st.o.value === undefined && keyOf(st.o) === thing && !gone.has(st))) continue;
    for (const st of graph.about(thing)) if (!gone.has(st)) { gone.add(st); within.push(st); const next = unnamed(st.o); if (next) queue.push(next); }
  }
  const part = (n: Node): Part => (n.value === undefined ? { iri: keyOf(n) } : n.language ? { value: n.value, language: n.language } : { value: n.value, ...(n.datatype ? { datatype: n.datatype } : {}) });
  const told = (st: RuleStatement): Triple => ({ subject: part(st.s), predicate: { iri: st.p }, object: part(st.o), ...(st.g ? { graph: part(st.g) } : {}) });
  return { remove: [...first, ...leading, ...within].map(told), about: first.length, leading: leading.length, within: within.length, listed: into.length - leading.length };
}
// What a form that edits a graph can offer, as src/prontoview/items.py gives it.
function offered(graph: Graph): Offered {
  const properties: OfferedProperty[] = [], used = new Map<string, Node>();
  for (const st of graph.statements) if (!used.has(st.p)) used.set(st.p, st.o);
  const inData = new Set(graph.statements.filter(st => graph.terms.get(keyOf(st.s))?.layer === 'data').map(st => st.p));
  const wanted = [...graph.terms.values()].filter(t => PROPERTY_TYPES.includes(t.kind || '') || (used.has(t.iri) && (common(t.iri) ? !t.iri.startsWith(OWL) : inData.has(t.iri))));
  for (const t of graph.sorted(wanted.map(t => t.iri))) {
    if (t.iri.startsWith(RDF) || t.iri.startsWith(SH) || SCHEMA_PREDICATES.has(t.iri)) continue;
    const types = typesOf(graph, t.iri), said = used.get(t.iri), declared = linked(graph, t.iri, RDFS + 'range', 'out')[0] || '';
    const object = types.includes(OWL + 'ObjectProperty');
    const value = types.includes(OWL + 'DatatypeProperty') || (!object && (said ? said.value !== undefined : declared.startsWith(XSD)));
    const datatype = declared.startsWith(XSD) ? declared : said?.value !== undefined && !said.language ? said.datatype || XSD + 'string' : null;
    properties.push({ iri: t.iri, label: t.label, leads_to: value ? 'value' : object || said ? 'thing' : null, datatype: value ? datatype : null });
  }
  const classes = new Set([...mapping(graph).classes.map(c => c.iri), ...[...graph.terms.values()].filter(t => t.layer === 'ontology' && CLASS_TYPES.includes(t.kind || '')).map(t => t.iri)]);
  return { properties, classes: graph.sorted(classes).map(t => ({ iri: t.iri, label: t.label })) };
}
function merged(own: Offered, more?: Offered | null): Offered {
  if (!more) return own;
  const join = <T extends Member>(a: T[], b: T[]) => [...a, ...b.filter(m => !a.some(x => x.iri === m.iri))]
    .sort((x, y) => naturalKey(x.label).localeCompare(naturalKey(y.label)) || (x.iri < y.iri ? -1 : 1));
  return { properties: join(own.properties, more.properties), classes: join(own.classes, more.classes) };
}
/** The things a change touched that do not comply with the ontology as the draft now stands (spec 017 GF-10), as the
 * server's Session.checks gives them. */
export function checks(source: string, body: Record<string, unknown>): NonNullable<Changed['checks']> {
  const draft = find(source), graph = graphOf(draft), undefinedHere = new Map<string, string>();
  if (draft.ontology) for (const m of [...mapping(graph).undefined_classes, ...mapping(graph).undefined_properties]) undefinedHere.set(m.iri, m.label);
  const parts = [...(body.add as Triple[] || []), ...(body.remove as Triple[] || [])].flatMap(t => [t.subject, t.object]);
  const out: NonNullable<Changed['checks']> = [];
  for (const iri of [...new Set(parts.map(p => ('iri' in p ? p.iri : '')))].slice(0, 50)) {
    const t = graph.terms.get(iri);
    if (!t || t.layer !== 'data' || !t.out) continue;
    const problems = graph.check(iri).problems.map(p => ({ severity: p.severity as string, message: p.message }));
    const uses = new Set((graph.bySubject.get(iri) || []).flatMap(st => [st.p, ...(st.p === TYPE && st.o.iri ? [st.o.iri] : [])]));
    for (const u of [...uses].sort()) if (undefinedHere.has(u)) problems.push({ severity: 'Warning', message: `${undefinedHere.get(u)} is not defined in the ontology` });
    if (problems.length) out.push({ iri, label: t.label, problems });
  }
  return out;
}

export function answer(source: string, path: string, q: Record<string, string | number>): unknown {
  const draft = find(source), graph = graphOf(draft);
  const num = (k: string, d: number) => (q[k] === undefined ? d : Number(q[k]));
  const layer = q.layer === 'ontology' || q.layer === 'data' ? q.layer : null;
  if (q.layer && !layer) throw new Error('Ask for the ontology layer or the data layer');
  const named = () => [...graph.terms.values()].filter(t => t.out > 0);
  const inLayer = (t: Term) => !layer || t.layer === layer;
  // The tree in three sections (changes 056 and 060): the hierarchy, the vocabulary and the links, as the server gives them.
  const roots = (offset: number, limit: number, section: Section) => {
    const tops = sectionTops(graph, section, inLayer);
    return { total: tops.length, offset, section, items: tops.slice(offset, offset + limit).map(t => sectionItem(graph, t, section)) };
  };
  const children = (iri: string, offset: number, limit: number, section?: Section) => {
    if (!section) {
      const all = graph.sorted(graph.get(iri).children);
      return { iri, total: all.length, offset, items: all.slice(offset, offset + limit).map(t => treeItem(graph, t, true)) };
    }
    const all = graph.sorted(sectionTree(graph, section).children(graph.get(iri).iri));
    return { iri, total: all.length, offset, section, items: all.slice(offset, offset + limit).map(t => sectionItem(graph, t, section, true)) };
  };
  switch (path) {
    case 'overview': {
      const kinds = new Map<string, number>();
      for (const t of graph.terms.values()) if (t.kind) kinds.set(t.kind, (kinds.get(t.kind) || 0) + 1);
      const spaces = new Map<string, number>();
      for (const t of named()) if (!t.iri.startsWith('_:')) spaces.set(namespaceOf(t.iri), (spaces.get(namespaceOf(t.iri)) || 0) + 1);
      const layers = graph.layers();
      return { triples: draft.statements.length, terms: graph.terms.size, subjects: named().length, files: 1,
               namespaces: [...spaces.entries()].sort((a, b) => b[1] - a[1]),
               kinds: [...kinds.entries()].sort((a, b) => b[1] - a[1]).slice(0, 30).map(([iri, count]) => ({ iri, label: graph.terms.get(iri)?.label || local(iri), count })),
               roots: roots(0, 20, 'hierarchy'), header: headerOf(graph, draft.kind), namespace: draft.namespace, shapes: shapeList(graph), layers,
               ontology_files: [], data: layers.data ? mapping(graph) : null, areas: concepts.areas(graph) };
    }
    case 'search': {
      const words = wordsOf(String(q.q || ''));
      if (q.check) return summary(graph);
      if (q.offered) return merged(offered(graph), fetched.get(draft.id)?.offers);
      if (q.columns) return tabular.table(graph, String(q.class || ''), words.length ? t => matches(t as Term, words) : null, num('offset', 0),
                                          num('limit', 100), String(q.sort || ''), String(q.where || ''));
      if (q.table) {
        const offset = num('offset', 0), limit = Math.min(num('limit', 50), PAGE);
        const cls = q.class ? String(q.class) : '';
        // The concepts or the classes of an ontology (change 052): owl:Class and rdfs:Class are both classes.
        const kinds = CLASS_TYPES.includes(cls) ? CLASS_TYPES : [cls];
        if (cls && !kinds.some(k => graph.terms.has(k)) && !CLASS_TYPES.includes(cls) && cls !== CONCEPT) throw new Error('There is no such class in this draft');
        const ofClass = (t: Term) => !cls || (graph.bySubject.get(t.iri) || []).some(st => st.p === TYPE && kinds.includes(st.o.iri || ''));
        const rows = graph.sorted(named().filter(t => !HEADERS.includes(t.kind || '') && inLayer(t) && ofClass(t) && (!words.length || matches(t, words))).map(t => t.iri));
        return { query: q.q, total: rows.length, offset, rows: rows.slice(offset, offset + limit).map((t): Row => ({ iri: t.iri, label: t.label, kind: t.kind,
          definition: t.definition, synonyms: t.synonyms, deprecated: t.deprecated, layer: t.layer,
          kind_label: t.kind ? graph.terms.get(t.kind)?.label || local(t.kind) : null })) };
      }
      if (!words.length) return { query: q.q, results: [] };
      const text = String(q.q).trim().toLocaleLowerCase('en-GB');
      const score = (t: Term) => { const l = t.label.toLocaleLowerCase('en-GB'); return l === text ? 0 : l.startsWith(text) ? 1 : 2; };
      const found = [...graph.terms.values()].filter(t => inLayer(t) && matches(t, words))
        .sort((a, b) => score(a) - score(b) || naturalKey(a.label).localeCompare(naturalKey(b.label)));
      return { query: q.q, results: found.slice(0, num('limit', 20)).map(t => graph.brief(t)) };
    }
    case 'roots': return roots(num('offset', 0), PAGE, sectionOf(q.section));
    case 'children': return children(String(q.iri), num('offset', 0), PAGE, q.section ? sectionOf(q.section) : undefined);
    case 'diagram': {
      const iri = q.iri ? String(q.iri) : '';
      if (iri) graph.get(iri);
      const together = String(q.with || '').split(' ').filter(Boolean);
      together.forEach(i => graph.get(i));
      return diagramOf(graph, q.perspective === 'data' ? 'data' : perspectiveOf(q.perspective), iri, Math.max(5, Math.min(num('limit', DIAGRAM_LIMIT), DIAGRAM_MAX)), together);
    }
    case 'focus': {
      const iri = String(q.iri), centre = graph.get(iri);
      const groups = (direction: 'in' | 'out'): Group[] => {
        const list = direction === 'out' ? graph.leadsOut(iri) : graph.leadsIn(iri);
        const predicates = new Map<string, number>();
        for (const st of list) predicates.set(st.p, (predicates.get(st.p) || 0) + 1);
        return [...predicates.entries()].sort((a, b) => b[1] - a[1]).map(([predicate]) => {
          const all = members(graph, iri, predicate, direction);
          const group: Group = { predicate, label: graph.terms.get(predicate)?.label || local(predicate), count: all.length,
                                 hierarchy: HIERARCHY.some(([p]) => p === predicate) };
          if (all.length <= GROUP_LIMIT) group.members = all;
          else {
            const classes = byClass(graph, all);
            if (classes) group.classes = classes; else group.groups = ranges(all, 0, all.length);
          }
          return group;
        });
      };
      const literals = (graph.bySubject.get(iri) || []).filter(st => st.o.value !== undefined).slice(0, 200)
        .map(st => ({ predicate: st.p, label: local(st.p), value: st.o.value!, language: st.o.language, datatype: st.o.datatype }));
      const result: Focus = {
        focus: { ...graph.brief(centre), parents: centre.parents.size, out_degree: centre.out, in_degree: centre.inn, definition: centre.definition,
                 element: elementOf(graph, iri) },
        parents: graph.sorted(centre.parents).slice(0, 50).map(t => ({ iri: t.iri, label: t.label, kind: t.kind, element: elementOf(graph, t.iri) })),
        children: centre.children.size ? children(iri, 0, GROUP_LIMIT) : { total: 0, items: [] },
        out: groups('out'), in: groups('in'), literals };
      if (PROPERTY_ELEMENTS.includes(result.focus.element ?? null)) result.ends = endsOf(graph, iri);
      else result.links = focusLinks(graph, iri);
      return result;
    }
    case 'groups': {
      const cls = q.class ? String(q.class) : '';
      const all = members(graph, String(q.iri), String(q.predicate), q.direction === 'in' ? 'in' : 'out')
        .filter(m => !cls || (cls === NO_CLASS ? !classesOf(graph, m.iri).length : classesOf(graph, m.iri).includes(cls)));
      const end = Math.max(0, Math.min(num('end', all.length), all.length)), start = Math.max(0, Math.min(num('start', 0), end));
      if (end - start <= GROUP_LIMIT || num('depth', 1) >= DEPTH_LIMIT)
        return { members: all.slice(start, Math.min(end, start + PAGE)), count: end - start, more: Math.max(0, end - start - PAGE) };
      return { groups: ranges(all, start, end), count: end - start };
    }
    case 'term': {
      const iri = String(q.iri);
      if (q.removal) return removal(graph, iri, String(q.predicate || ''), String(q.object || ''));
      if (q.key) return tabular.more(graph, iri, String(q.key), num('offset', 0));
      const t = graph.get(iri);
      const statements: Statement[] = graph.about(iri).map(st => {
        const entry: Statement = { predicate: st.p, predicate_label: local(st.p) };
        if (st.o.iri) { entry.iri = st.o.iri; entry.label = graph.terms.get(st.o.iri)?.label || local(st.o.iri); }
        else if (st.o.blank) {
          entry.blank = st.o.blank;
          const { members } = listAt(b => graph.bySubject.get(b) || [], st.o.blank);
          if (members.length) entry.list = members.slice(0, 100).map(m => (m.iri ? member(graph, m.iri) : { value: m.value ?? '' }));
        }
        else { entry.value = st.o.value; entry.language = st.o.language; entry.datatype = st.o.datatype; }
        if (st.g) entry.graph = keyOf(st.g);
        return entry;
      }).sort((a, b) => Number(a.predicate !== TYPE) - Number(b.predicate !== TYPE) || a.predicate.localeCompare(b.predicate)
                      || (a.value || a.label || '').localeCompare(b.value || b.label || ''));
      const types = statements.filter(s => s.predicate === TYPE && s.iri).map(s => s.iri!);
      const detail: Detail = { ...graph.brief(t), definition: t.definition, statements, types, shapes: [],
        provenance: statements.filter(s => PROVENANCE.some(p => s.predicate.startsWith(p))), rules: rules(graph, iri, types) };
      const told = readings.get(draft.id);
      detail.linked = told?.linked[iri] || [];
      detail.questions = (told?.questions.items || []).filter(x => x.about.some(a => a.iri === iri || types.includes(a.iri))).map(x => ({ iri: x.iri, words: x.words, drawing: x.drawing }));
      const place = taxonomyPlace(graph, iri);
      if (place.concepts.length || place.classes.total) detail.taxonomy = place;
      if (t.layer === 'data') {
        detail.conformance = graph.check(iri);
        detail.classes = types.map(c => ({ iri: c, label: graph.terms.get(c)?.label || local(c) }));
      }
      return q.page ? { ...detail, page: tabular.page(graph, iri) } : detail;
    }
    case 'map': {
      const iri = q.iri ? String(q.iri) : '';
      if (q.perspective) return mapOf(graph, perspectiveOf(q.perspective), iri, num('limit', 2000), inLayer);
      const level = iri ? graph.sorted(graph.get(iri).children) : named().filter(t => t.children.size > 0 && t.parents.size === 0 && inLayer(t));
      const items = level.map(t => ({ iri: t.iri, label: t.label, size: graph.size(t.iri), children: t.children.size, kind: t.kind }))
        .sort((a, b) => b.size - a.size).slice(0, num('limit', 2000));
      return { centre: iri ? graph.brief(graph.get(iri)) : null, total: level.length, shown: items.length, outside: [], items };
    }
    case 'taxonomy': if (q.by === 'scheme') return concepts.listing(graph, num('offset', 0), String(q.q || ''));
      return taxonomy(graph, num('offset', 0), String(q.letter || ''), String(q.q || ''));
    case 'operations': return { operations: [], editable: false };
    case 'questions': return readings.get(draft.id)?.questions || { total: 0, items: [] };
    case 'question': {
      const told = readings.get(draft.id)?.answers[String(q.iri)];
      if (!told) throw new Error('There is no such question in this source');
      return told;
    }
    case 'facets': return readings.get(draft.id)?.facets || { facets: [], start: [] };
    case 'file': {
      const file = (readings.get(draft.id)?.linked[String(q.iri)] || []).find(f => f.address === String(q.address));
      if (!file || !file.url || !/^files\/[a-z0-9-]+\/[\w.-]+$/.test(file.url)) throw new Error('This file is not published beside the site');
      return { name: file.name, type: file.type, url: file.url };
    }
    case 'compare': throw new Error('Comparing two sources needs ProntoView\'s reading code, on a laptop or a host');
    // The proposals of a draft still to be decided, as the server's review answer gives them (builder.proposals).
    case 'review': {
      const one = (s: string, p: string) => (graph.bySubject.get(s) || []).find(st => st.p === p)?.o;
      const proposals = graph.statements.filter(st => st.p === RV + 'status' && st.o.iri === RV + 'Proposed' && st.s.iri).map(st => {
        const s = st.s.iri!, arche = one(s, ARC + 'archetype')?.iri;
        return { iri: s, label: graph.terms.get(s)?.label || local(s), confidence: one(s, RV + 'confidence')?.value ?? null,
                 quote: one(s, RV + 'quote')?.value ?? null, document: one(s, RV + 'document')?.value ?? null,
                 location: one(s, RV + 'location')?.value ?? null, evidence: one(s, RV + 'evidence')?.value ?? null,
                 offer: (graph.bySubject.get(s) || []).filter(x => x.p === RV + 'offer' && x.o.iri).map(x => x.o.iri!),
                 archetype: arche ? { iri: arche } : null };
      }).sort((a, b) => a.label.toLowerCase().localeCompare(b.label.toLowerCase()));
      return { proposals };
    }
    case 'changes': return { revision: String(draft.revision), changes: draft.history.map(c => ({ number: c.number, at: c.at, note: c.note })) };
  }
  throw new Error('Not found');
}
