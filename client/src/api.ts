import type { Rules, RuleStatement } from './rules';
import type { Conformance } from './conform';
import type { GitHubCopy } from './github';
import type { Saving } from './account';
import * as drafts from './local';
import { takeLook } from './theme';

// The server's answers, as the client reads them. Every string here is source text: it is only ever put on the page
// with textContent or as an attribute value, never as markup.

export type Layer = 'ontology' | 'data';
/** The VOWL 2 element a term is drawn as (change 056), as src/prontoview/notation.py names it; none for a term VOWL has no element for. */
export type Element = 'class' | 'rdfs-class' | 'external' | 'thing' | 'deprecated' | 'datatype' | 'literal' | 'object-property' | 'datatype-property'
  | 'rdf-property' | 'annotation-property' | 'concept' | 'scheme' | 'shape' | 'item';
export interface Brief { iri: string; label: string; kind?: string | null; children?: number; namespace?: string; deprecated?: boolean; layer?: Layer;
  element?: Element | null }
/** A class at one end of a link, with its VOWL element. */
export interface End { iri: string; label: string; element?: Element | null }
/** An entry of the hierarchy: a link carries the classes it connects (change 056). */
export interface TreeItem extends Brief { other_parents?: number; domain?: End[]; range?: End[] }
/** A link drawn in the picture of a class: the link, which way it runs, and the class at its other end. */
export interface FocusLink extends Member { direction: 'out' | 'in'; element?: Element | null; other: End | null }
export type Section = 'hierarchy' | 'vocabulary' | 'links';
/** What is looked at (changes 060 and 094): the concepts, the vocabulary, the hierarchy, the links or the rules. */
export type Perspective = 'concepts' | 'vocabulary' | 'hierarchy' | 'links' | 'rules';
/** What a diagram draws: a perspective of the ontology, or the data's own graph of things and relationships (spec 017). */
export type Drawn = Perspective | 'data';
/** A node of a perspective's graph: a term, a copy of Thing, Literal or a datatype for one link, or a class made by a set operator. */
export interface DiagramNode { id: string; iri: string | null; label: string | null;
  element: Element | 'union' | 'intersection' | 'complement' | null; copy?: boolean; operator?: 'union' | 'intersection' | 'complement';
  shape?: boolean; focus?: boolean; equivalent?: { iri: string; label: string | null }[];
  /** The classes an item of data belongs to. */ classes?: Member[];
  /** The items an address names that this stands for (change 100). */ named?: string[] }
/** An edge: a link (property), a subclass, a disjointness, a set operator's member, a broader concept, a concept a class
 * falls into, the scheme a concept is only said to be in, a shape's target, a property rule, or a hierarchy a vocabulary declaration names. */
export interface DiagramEdge { id: string; kind: 'property' | 'subclass' | 'disjoint' | 'set' | 'broader' | 'top' | 'member' | 'in-concept' | 'in-scheme'
  | 'related' | 'targets' | 'constraint' | 'parent'; from: string; to: string; iri: string | null; label: string | null; element: Element | null;
  characteristics?: string[]; inverse?: { iri: string; label: string | null; cardinality?: string; quantifier?: 'some' | 'all' };
  cardinality?: string | null; quantifier?: 'some' | 'all'; operator?: 'union' | 'intersection' | 'complement'; focus?: boolean; named?: string[] }
export interface Diagram { perspective: Drawn; focus: string | null; nodes: DiagramNode[]; edges: DiagramEdge[]; complete: boolean; limit: number }
export interface Member { iri: string; label: string }
export interface Range { label: string; start: number; end: number; count: number; open?: boolean }
export interface ClassGroup { label: string; class: string; count: number; open: boolean }
export interface Group { predicate: string; label: string; count: number; hierarchy: boolean; members?: Member[]; groups?: Range[]; classes?: ClassGroup[] }
export interface Literal { predicate: string; label: string; value: string; language?: string | null; datatype?: string | null }
export interface Focus {
  focus: Brief & { parents: number; out_degree: number; in_degree: number; definition?: string | null };
  parents: Brief[]; children: { total: number; items: TreeItem[] }; out: Group[]; in: Group[]; literals: Literal[];
  /** A class's links (change 056); a link's own ends instead. */
  links?: { total: number; items: FocusLink[] }; ends?: { domain: End[]; range: End[] };
}
export interface Statement { predicate: string; predicate_label: string; value?: string; language?: string | null; datatype?: string | null; iri?: string; label?: string; blank?: string;
  /** The named graph the statement is in, and the members of the list it leads to. */ graph?: string; list?: { iri?: string; label?: string; value?: string }[] }
export interface Archetype { iri: string; label: string; colour: string; definition: string; usual: string; usual_label: string }
export interface OpenTerm { term: string; iri: string; reuse: 'Use' | 'Specialise' | 'Align'; why: string }
export interface Kit { archetypes: Archetype[]; offered: Record<string, OpenTerm[]>; statements: RuleStatement[]; credit: string; version: string }
export interface Proposal { iri: string; label: string; confidence: string | null; quote: string | null; document: string | null;
  location: string | null; evidence: string | null; offer: string[]; archetype: { iri: string; colour?: string; label?: string } | null }
export interface Detail extends Brief { definition?: string | null; statements: Statement[]; types: string[]; shapes: string[]; provenance: Statement[];
  rules?: Rules; conformance?: Conformance; classes?: Member[]; archetype?: { iri: string; label: string; colour: string };
  linked?: LinkedFile[]; questions?: { iri: string; words: string; drawing: Drawing }[]; note?: string; taxonomy?: Place }
// The taxonomy (change 049): concepts and the classes that fall into them, or the distinct terms inferred from a source
// that declares no concept.
export interface Place { concepts: (Member & { through: Member | null })[]; classes: { total: number; items: Member[] } }
// A link a class takes part in (change 051): out of it to the class its range names, or into it from its domain's class.
export interface Link extends Member { direction: 'out' | 'in'; other: Member | null }
export type Linked = Member & { definition?: string | null; links: Link[] };
export interface ConceptRow extends Member { definition: string | null; synonyms?: string[]; schemes: Member[]; broader: Member[]; classes: { total: number; items: Linked[] } }
export interface TermRow extends Member { key: string; definition: string | null; synonyms: string[]; broader: Member | null;
  uses: (Member & { kind: string | null; kind_label: string | null })[]; links: Link[] }
export interface Taxonomy { declared: boolean; offset: number;
  counts: { schemes: number; concepts: number; classes: number; grouped: number; ungrouped: number };
  ungrouped: { total: number; items: Linked[] }; loose_links: { total: number; items: Member[] };
  letters: { letter: string; count: number }[]; letter: string | null; q: string; concepts?: { total: number; offset: number; items: ConceptRow[] };
  terms?: { total: number; offset: number; items: TermRow[] } }
// The concepts on their own (change 094), as src/prontoview/concepts.py lists them: gathered by scheme, each concept after
// the one it is under, with what is in it and what uses it.
/** A link that leads to a concept, the class it starts from, and how many items do so; none yet where only a rule allows it. */
export interface ConceptUse { link: Member; from: Member | null; count: number }
export interface ConceptGroup { iri: string | null; label: string | null; definition: string | null; areas: boolean; total: number; uses: ConceptUse[] }
export interface ConceptEntry extends Member { definition: string | null; synonyms: string[]; scheme: number; depth: number; broader: Member[];
  things: { total: number; items: Member[] }; within: number; uses: ConceptUse[] }
export interface ConceptListing { declared: boolean; offset: number; q: string; total: number; counts: { schemes: number; concepts: number };
  schemes: ConceptGroup[]; items: ConceptEntry[]; unplaced: { total: number; items: Member[] };
  contexts: (Member & { definition: string | null; serves: Member[]; includes: Member[] })[] }
export interface ShapeBrief { iri: string; label: string; targets: Member[] }
// Readings a source declares about itself (changes 040 to 044).
export type Cell = { iri: string; label: string } | { value: string; language?: string; datatype?: string };
export type Drawing = 'table' | 'heat map' | 'diagram';
export interface QuestionBrief { iri: string; words: string; comment: string | null; drawing: Drawing; about: Member[] }
export interface QuestionAnswer { iri: string; words: string; comment: string | null; drawing: Drawing; columns: string[];
  rows: (Cell | null)[][]; complete: boolean; refusal?: string }
export interface Facets { facets: { iri: string; label: string; definition: string | null; classes: (Member & { items: number })[] }[]; start: Member[];
  others?: (Member & { items: number })[] }
// The data reading (change 082): the items of one class with columns, and one item's page.
export type DataValue = { iri: string; label: string; bare?: boolean } | { value: string; language?: string; datatype?: string } | { unnamed: true };
export interface DataCell { values: DataValue[]; more: number }
export interface DataColumn { key: string; label: string; description: string | null }
export interface DataFilter { key: string; label: string; chosen: string | null; more: number; choices: (Member & { count: number })[] }
export interface DataTable { class: Member & { definition: string | null }; total: number; of: number; offset: number; columns: DataColumn[];
  ordered: boolean; sort: string; rows: (Member & { deprecated: boolean; cells: DataCell[] })[]; filters: DataFilter[] }
export type LinkedItem = Member & { kind: string | null; bare?: boolean };
export interface Gathering extends DataColumn { total: number; items: LinkedItem[] }
export interface ItemPage extends Member { definition: string | null; classes: Member[]; facts: (DataColumn & DataCell)[];
  linked: { label: string | null; gatherings: Gathering[] }[] }
export interface LinkedFile { predicate: string; predicate_label: string; address: string; kind: 'picture' | 'document'; type: string | null;
  name: string; where: 'local' | 'web' | 'unavailable'; url?: string }
export interface ShownStatement { predicate: string; predicate_label: string; iri?: string; label?: string; value?: string; language?: string | null }
export interface Comparison { items: { first: number; second: number }; same: number; only_first: Member[]; only_first_total: number;
  only_second: Member[]; only_second_total: number; changed: { iri: string; label: string; first: ShownStatement[]; second: ShownStatement[] }[];
  changed_total: number; offset: number; first: { name: string; title: string; note: string | null }; second: { name: string; title: string; note: string | null } }
export interface Operation { name: string; kind: string; classes: string[]; permission: string; refusals: string[];
  title: string; description?: string; adds: boolean; part: 'records' | 'vocabulary' | 'taxonomy';
  input: { properties: Record<string, { type: string; title?: string; description?: string }>; required?: string[] } }
export interface Choice { value: string; label?: string }
export interface Inputs { values: Record<string, string>; repeated: Record<string, string[]>; new: boolean; refusal?: string;
  choices?: Record<string, Choice[]> }
/** What an operation starts from with no record chosen (change 097); `given` is false when the service does not say. */
export interface Start extends Inputs { revision: string; given: boolean }
export interface AuthoredRecord { found: boolean; revision?: string; kind?: string; id?: string; classes?: string[];
  operations?: Record<string, Inputs> }
// An item's form, built by the server from the SHACL property shapes that apply to its classes (spec 002 I-01).
export interface FieldValue { key: string; label: string }
export interface ItemField { path: string; label: string; description: string | null; kind: 'text' | 'number' | 'whole' | 'date' | 'datetime' |
  'boolean' | 'web' | 'link' | 'choice' | 'any'; datatype: string | null; class: string | null; class_label: string | null; required: boolean;
  single: boolean; choices: FieldValue[] | null; pattern: string | null; read_only: boolean; severity: string; values: FieldValue[];
  classes?: Member[] | null; placeholders?: FieldValue[] | null }
export interface PlainStatement { statement: Triple; predicate_label: string; label: string; editable: boolean }
export interface Pending { item: string; reference: string; approver: string; note: string; message?: string | null; at: string;
  add: Triple[]; remove: Triple[] }
export interface ItemForm { item: string | null; new: boolean; classes: Member[]; fields: ItemField[]; other: PlainStatement[]; source: string;
  revision: string; owner: 'service' | 'file' | 'refused'; refusal: string | null; pending: Pending[]; namespace?: string }
export interface Problem { path: string | null; message: string; severity: string; constraint: string }
// The owner's answer to a change, or ProntoView's refusal before it was sent (spec 002 I-02 to I-04).
export interface ItemAnswer { accepted: boolean; outcome?: 'checked' | 'applied' | 'proposed' | 'refused' | 'blocked'; from?: 'service' | 'prontoview';
  revision?: string; reference?: string; approver?: string; reason?: string; message?: string; refusal?: string; problems?: Problem[];
  warnings?: Problem[]; error?: string }
export interface SourceInfo { name: string; authored: boolean; editable: boolean; file_editable?: boolean; triples: number; terms: number;
  items_editable?: boolean; owner?: 'service' | 'file' | 'refused' | null;
  title?: string; description?: string | null; kind?: 'ontology' | 'vocabulary' | 'taxonomy' | 'data'; draft?: boolean;
  ontology?: string | null; layers?: Record<Layer, number> | null; note?: string | null; comparable?: string[];
  github?: GitHubCopy | null;
  /** The address its header gives the ontology or scheme. */ header?: string | null;
  /** The ontologies and rules the file names, each with the open source that is it; its named graphs; how it is written. */
  names?: { iri: string; source: string | null }[]; graphs?: string[]; format?: string; graphed?: boolean;
  /** Whether it is a part of a larger graph, cut down for a reader; how much was changed here and not handed over; and the
   * database it is kept in (spec 017 GF-14 to GF-18). */
  /** The address a graph gives itself, where it says it is one dataset. */ dataset?: string;
  part?: { whole: string; readers: string[] }; unsent?: { added: number; removed: number };
  database?: { address: string; graph: string | null; read_at: string | null };
  /** 'data' when the publisher opens the source as data (change 082). */ open?: string }
// How a source's data lies on its ontology, and the data checked against the rules.
export interface Mapping { items: number; untyped: number; classes: (Member & { count: number; defined: boolean })[];
  undefined_classes: (Member & { count: number })[]; undefined_properties: Member[] }
export interface CheckSummary { items: number; checked: number; conforming: number; with_warnings?: number; without_rules: number; failing: number;
  examples: (Member & { problems: string[] })[]; commonest: { rule: string; count: number }[]; complete: boolean }
export interface FrameLink { href: string; label: string; current?: boolean; paid?: boolean }
export interface FrameGroup { label: string; links: FrameLink[] }
// How the host draws its own site round the viewer: the brand, the product, its sections and the section's pages.
export interface Frame { brand: string; product?: string; href?: string; logo?: string; nav?: FrameLink[]; groups?: FrameGroup[];
  section?: FrameLink[]; section_label?: string }
export interface SessionInfo { contract: { version: string; vocabulary: { version: string } }; sources: SourceInfo[]; read_only: boolean;
  home?: { href: string; label: string } | null; workspace?: boolean; frame?: Frame | null; github?: boolean; saving?: Saving | null;
  look?: unknown }
export interface Row { iri: string; label: string; kind?: string | null; definition?: string | null; synonyms: string[]; deprecated: boolean;
  layer?: Layer; kind_label?: string | null }

let source = '', layer: Layer | '' = '';
export function useSource(name: string) { source = name; }
// Which layer the tree, the table, the map and search show: the ontology, the data, or both when unset.
export function useLayer(next: Layer | '') { layer = next; }

async function fetchFrom<T>(from: string, path: string, params: Record<string, string | number>): Promise<T> {
  const query = new URLSearchParams();
  if (from) query.set('source', from);
  for (const [key, value] of Object.entries(params)) query.set(key, String(value));
  const response = await fetch(`api/${path}?${query}`, { credentials: 'same-origin' });
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || `The server answered ${response.status}`);
  return body as T;
}
async function get<T>(path: string, params: Record<string, string | number> = {}): Promise<T> {
  // A draft kept in this browser answers here; nothing about it goes to the server. A draft of data mapped onto a
  // source on the server first reads, from that source, what its ontology says about the classes and properties it uses.
  if (drafts.isDraft(source) && path !== 'session') {
    // A change is made against the latest revision, which another tab may have made.
    if (path === 'handover') return await drafts.handover(source) as T;
    if (path === 'changes') await drafts.refresh();
    await drafts.prepare(source, (from, p, q) => fetchFrom(from, p, q));
    return drafts.answer(source, path, params) as T;
  }
  return fetchFrom<T>(source, path, params);
}
const layered = (params: Record<string, string | number>) => (layer ? { ...params, layer } : params);

// A static site publishes its sources in a file the page names (change 027); the page then asks no server anything.
let published: drafts.Published | null | undefined;
async function publishedSite(): Promise<drafts.Published | null> {
  if (published !== undefined) return published;
  // Only a page that `prontoview publish` wrote names the file, so a page with a server never asks for it.
  const named = document.querySelector<HTMLMetaElement>('meta[name="prontoview-published"]')?.content || '';
  if (!named) return (published = null);
  try {
    const response = await fetch(named, { credentials: 'same-origin' });
    const told = response.ok ? await response.json() as drafts.Published : null;
    if (told && Array.isArray(told.sources)) await drafts.publish(told);
    published = told && Array.isArray(told.sources) ? told : null;
  } catch { published = null; }
  return published;
}

export const api = {
  // The server's sources, then the drafts kept in this browser; on a static site, the published sources, then the drafts.
  session: async () => {
    const site = await publishedSite();
    await drafts.refresh();
    const listed = () => { const all = drafts.sources(); drafts.matchNames(all); return all; };
    if (site) return { contract: site.contract, sources: listed(), read_only: true, home: site.home || null, saving: site.saving || null, frame: null } as SessionInfo;
    const kept = source; source = '';
    try {
      const told = await get<SessionInfo>('session');
      takeLook(told.look);
      await Promise.all(drafts.mappedOntoServer().map(name => drafts.prepare(name, (from, p, q) => fetchFrom(from, p, q)).catch(() => undefined)));
      told.sources = [...told.sources, ...drafts.sources()];
      drafts.matchNames(told.sources);
      return told;
    }
    finally { source = kept; }
  },
  overview: () => get<{ triples: number; terms: number; kinds: { iri: string; label: string; count: number }[];
    roots: { total: number; items: Brief[] }; header?: string | null; namespace?: string; namespaces?: [string, number][];
    shapes?: { total: number; items: ShapeBrief[] }; layers?: Record<Layer, number>; data?: Mapping | null; areas?: number }>('overview'),
  search: (q: string, inLayer?: Layer) => get<{ results: Brief[] }>('search', { q, limit: 12, ...(inLayer ? { layer: inLayer } : {}) }),
  items: (ofClass: string, q = '', offset = 0, sort = '', where = '') => get<DataTable>('search',
    { columns: 1, class: ofClass, q, offset, limit: 100, ...(sort ? { sort } : {}), ...(where ? { where } : {}) }),
  table: (q: string, offset = 0, ofClass = '', inLayer?: Layer) => get<{ total: number; offset: number; rows: Row[] }>('search',
    inLayer ? { q, table: 1, offset, limit: 100, layer: inLayer } : layered({ q, table: 1, offset, limit: 100, ...(ofClass ? { class: ofClass } : {}) })),
  check: () => get<CheckSummary>('search', { check: 1 }),
  roots: (offset = 0, section: Section = 'hierarchy') => get<{ total: number; items: TreeItem[] }>('roots', layered({ offset, section })),
  children: (iri: string, offset = 0, section?: Section) => get<{ total: number; items: TreeItem[] }>('children', section ? { iri, offset, section } : { iri, offset }),
  diagram: (perspective: Drawn, iri = '', named: string[] = [], limit = 80) => get<Diagram>('diagram',
    { perspective, limit, ...(iri ? { iri } : {}), ...(named.length ? { with: named.join(' ') } : {}) }),
  focus: (iri: string) => get<Focus>('focus', { iri }),
  groups: (iri: string, predicate: string, direction: 'in' | 'out', start: number, end: number, depth: number, ofClass = '') =>
    get<{ groups?: Range[]; members?: Member[]; count: number; more?: number }>('groups',
      { iri, predicate, direction, start, end, depth, ...(ofClass ? { class: ofClass } : {}) }),
  questions: () => get<{ total: number; items: QuestionBrief[] }>('questions'),
  question: (iri: string) => get<QuestionAnswer>('question', { iri }),
  facets: () => get<Facets>('facets'),
  // A picture or document beside the source, as data the page shows; a published site gives its address instead.
  file: (iri: string, address: string) => get<{ name: string; type: string | null; data?: string; url?: string }>('file', { iri, address }),
  compare: (other: string, offset = 0) => get<Comparison>('compare', { other, offset }),
  map: (iri?: string, limit = 2000, perspective?: Perspective) => get<{ centre: Brief | null; total: number; shown: number; outside: { namespace: string; count: number }[];
    items: { iri: string; label: string; size: number; children: number }[] }>('map', { ...(iri ? { iri, limit } : layered({ limit })), ...(perspective ? { perspective } : {}) }),
  term: (iri: string) => get<Detail>('term', { iri }),
  itemPage: (iri: string) => get<Detail & { page: ItemPage }>('term', { iri, page: 1 }),
  linkedMore: (iri: string, key: string, offset: number) => get<{ total: number; offset: number; items: LinkedItem[] }>('term', { iri, key, offset }),
  // What goes when a thing goes, or when one of its relationships does; and what a form that edits a graph can offer.
  removal: (iri: string, predicate = '', object = '') => get<Removal>('term', { iri, removal: 1, ...(predicate ? { predicate, object } : {}) }),
  offered: () => get<Offered>('search', { offered: 1 }),
  concepts: (offset = 0, q = '') => get<ConceptListing>('taxonomy', { by: 'scheme', offset, ...(q ? { q } : {}) }),
  taxonomy: (offset = 0, letter = '', q = '') => get<Taxonomy>('taxonomy', { offset, ...(letter ? { letter } : {}), ...(q ? { q } : {}) }),
  operation: (operation: string) => get<Start>('operation', { operation }),
  operations: () => get<{ operations: Operation[]; editable: boolean }>('operations'),
  record: (iri: string) => get<AuthoredRecord>('record', { iri }),
  // The builder kit is the same for every source, so it is read from the server, never from a draft.
  kit: async () => {
    const site = await publishedSite();
    if (site) { if (!site.kit) throw new Error('The site publishes no builder kit'); return site.kit as Kit; }
    return fetchFrom<Kit>('', 'kit', {});
  },
  review: () => get<{ proposals: Proposal[] }>('review'),
  // An item's form, or the empty form for a new item of a class; only a local server answers these.
  item: (iri: string) => fetchFrom<ItemForm>(source, 'item', { iri }),
  itemOf: (ofClass: string) => fetchFrom<ItemForm>(source, 'item', { class: ofClass }),
  // The items of one class whose labels match, for a field that refers to another item.
  itemsOf: (q: string, ofClass: string) => fetchFrom<{ total: number; rows: Row[] }>(source, 'search',
    { q, table: 1, offset: 0, limit: 20, layer: 'data', class: ofClass }),
  handover: () => get<Handover>('handover'),
  changes: () => get<{ revision: string; changes: { number: number; at: string; note: string; undone?: boolean; undoes?: number }[] }>('changes'),
};

// A part of a statement as a change names it: an IRI, or a value with a language or a datatype.
export type Part = { iri: string } | { value: string; language?: string; datatype?: string };
export interface Triple { subject: Part; predicate: Part; object: Part; graph?: Part | null }
/** What was changed here, whole statements added and removed, and the same as SPARQL 1.1 Update. */
export interface Handover { source: string; revision: string; add: Triple[]; remove: Triple[]; update: string;
  checks: (Member & { problems: { severity: string; message: string }[] })[] }
export interface Removal { remove: Triple[]; about: number; leading: number; within: number; listed: number }
export interface OfferedProperty extends Member { leads_to: 'thing' | 'value' | null; datatype: string | null }
export interface Offered { properties: OfferedProperty[]; classes: Member[] }
/** What a change came to: the items it touched that do not comply, what the file now calls the things with no name, and
 * whether the whole file had to be written again. */
export interface Changed { accepted: boolean; refusal?: string; revision?: string; number?: number; source?: string;
  checks?: (Member & { problems: { severity: string; message: string }[] })[]; renamed?: Record<string, string>; whole?: boolean;
  /** The record an operation of the implementer's added. */ made?: string }

export async function change(token: string, path: 'change' | 'undo' | 'new' | 'database/save' | 'database/read', body: Record<string, unknown>):
    Promise<Changed> {
  return edit(token, body, path);
}

export async function edit(token: string, body: Record<string, unknown>, path = 'edit'): Promise<Changed> {
  if (drafts.isDraft(source) && (path === 'change' || path === 'undo')) {
    const from = source, made = await drafts.change(from, path, body);
    if (!made.accepted || path === 'undo') return made;
    await drafts.prepare(from, (other, p, q) => fetchFrom(other, p, q)).catch(() => undefined);
    return { ...made, checks: drafts.checks(from, body) };
  }
  const response = await fetch(`api/${path}`, {
    method: 'POST', credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json', 'X-ProntoView-Token': token },
    body: JSON.stringify({ ...body, source }),
  });
  const answer = await response.json();
  if (answer.accepted === undefined) return { accepted: false, refusal: answer.error || 'The edit was refused' };
  return answer;
}

// A change to an item, checked and sent to the item's owner by the local server (spec 002 I-02 to I-04), or a pending
// change settled. The answer is passed back as it came: the owner's outcome in its own words, or the rules' words.
export async function itemChange(token: string, path: 'item' | 'forget', body: Record<string, unknown>): Promise<ItemAnswer> {
  const response = await fetch(`api/${path}`, {
    method: 'POST', credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json', 'X-ProntoView-Token': token },
    body: JSON.stringify({ ...body, source }),
  });
  const answer = await response.json() as ItemAnswer;
  if (answer.accepted === undefined) return { accepted: false, refusal: answer.error || 'The change was refused' };
  return answer;
}
