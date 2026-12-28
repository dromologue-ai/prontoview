// The data reading's two answers, for a published source or a draft (change 082): the items of a class with columns, and
// the page of one item. The server gives the same answers from src/prontoview/data.py, which says what each part means;
// a test holds the two alike. A key names a property, with ^ before it when it is read from the other end.

import type { DataCell, DataTable, DataValue, Gathering, ItemPage, LinkedItem, Member } from './api';
import type { Node, RuleStatement } from './rules';

const RDF = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#', RDFS = 'http://www.w3.org/2000/01/rdf-schema#';
const OWL = 'http://www.w3.org/2002/07/owl#', SKOS = 'http://www.w3.org/2004/02/skos/core#', SH = 'http://www.w3.org/ns/shacl#';
const XSD = 'http://www.w3.org/2001/XMLSchema#', TYPE = RDF + 'type';
const SAMPLE = 1000, COLUMNS = 6, CELL = 5, VALUES = 20, LINKED = 50, CHOICES = 200, PAGE = 200;
const LABELS = [SKOS + 'prefLabel', RDFS + 'label', 'http://purl.org/dc/elements/1.1/title', 'http://purl.org/dc/terms/title',
  'http://xmlns.com/foaf/0.1/name', 'https://schema.org/name', 'http://schema.org/name'];
const NUMERIC = new Set(['integer', 'decimal', 'double', 'float', 'int', 'long', 'short', 'byte', 'nonNegativeInteger', 'positiveInteger',
  'negativeInteger', 'nonPositiveInteger', 'unsignedInt', 'unsignedLong', 'unsignedShort', 'unsignedByte'].map(n => XSD + n));
const CONCEPTS = [SKOS + 'Concept', SKOS + 'ConceptScheme', SKOS + 'Collection'];
const INVERSES: [string, string][] = [[SKOS + 'broader', SKOS + 'narrower'], [SKOS + 'hasTopConcept', SKOS + 'topConceptOf']];
const SYMMETRIC = [SKOS + 'related'];
const NOT_LINKS = new Set([TYPE, RDFS + 'subClassOf', 'http://xmlns.com/foaf/0.1/depiction', 'http://xmlns.com/foaf/0.1/img',
  'https://schema.org/image', 'http://schema.org/image', 'http://xmlns.com/foaf/0.1/page', 'https://schema.org/subjectOf',
  'http://schema.org/subjectOf', 'http://www.w3.org/ns/dcat#downloadURL']);

interface Term { iri: string; label: string; labelled: boolean; kind: string | null; definition: string | null; deprecated: boolean; out: number;
  layer: 'ontology' | 'data' }
/** The statements of a source as local.ts reads them. */
export interface Source { terms: Map<string, Term>; bySubject: Map<string, RuleStatement[]>; byObject: Map<string, RuleStatement[]>;
  statements: RuleStatement[]; sorted(iris: Iterable<string>): Term[] }

const keyOf = (n: Node) => n.iri ?? n.blank ?? '';
const local = (iri: string) => { for (const m of ['#', '/', ':']) { const c = iri.lastIndexOf(m); if (c > 0 && c < iri.length - 1) return iri.slice(c + 1); } return iri; };
const natural = (text: string) => text.toLowerCase().replace(/\d+/g, d => d.padStart(12, '0'));
const compare = <T extends (string | number | boolean)[]>(a: T, b: T) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] < b[i] ? -1 : 1; return 0; };
const split = (key: string): [string, boolean] => key.startsWith('^') ? [key.slice(1), true] : [key, false];
const number = (n?: Node) => { const v = n?.value === undefined || !n.value.trim() ? NaN : Number(n.value); return Number.isNaN(v) ? null : v; };

interface Said { label: string | null; description: string | null; order: number | null; group: { key: string; label: string; order: number | null } | null }

class Reader {
  readonly inverse = new Map<string, string[]>();
  constructor(readonly g: Source) {
    const pairs = new Set<string>();
    const both = (a: string, b: string) => { pairs.add(`${a}\n${b}`); pairs.add(`${b}\n${a}`); };
    for (const st of g.statements) {
      if (st.p === OWL + 'inverseOf' && st.s.iri && st.o.iri) both(st.s.iri, st.o.iri);
      if (st.p === TYPE && st.o.iri === OWL + 'SymmetricProperty' && st.s.iri) both(st.s.iri, st.s.iri);
    }
    for (const [a, b] of INVERSES) both(a, b);
    for (const p of SYMMETRIC) both(p, p);
    for (const [a, b] of [...pairs].map(p => p.split('\n')).sort(compare)) this.inverse.set(a, [...(this.inverse.get(a) || []), b]);
  }
  objects(key: string, p: string): Node[] { return (this.g.bySubject.get(key) || []).filter(st => st.p === p).map(st => st.o); }
  one(key: string, p: string): Node | undefined { return this.objects(key, p)[0]; }
  literal(key: string, p: string): string | null { return this.one(key, p)?.value ?? null; }
  label(iri: string): string { return this.g.terms.get(iri)?.label ?? local(iri); }
  words(iri: string): string {
    const t = this.g.terms.get(iri);
    if (t?.labelled) return t.label;
    return (local(iri).match(/[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+|[^\W\d_]+/gu) || []).map(w => w.toLowerCase()).join(' ') || local(iri);
  }
  shaped(classes: string[]): Map<string, Said> {
    const own = [...new Set(classes)].sort(), above = new Set(own), queue = [...own];
    while (queue.length) for (const o of this.objects(queue.pop()!, RDFS + 'subClassOf')) if (o.iri && !above.has(o.iri)) { above.add(o.iri); queue.push(o.iri); }
    const found = new Map<string, Said>(), seen = new Set<string>();
    for (const c of [...own, ...[...above].filter(x => !own.includes(x)).sort()]) {
      const shapes = (this.g.byObject.get(c) || []).filter(st => st.p === SH + 'targetClass' && st.s.iri).map(st => st.s.iri!);
      const types = this.objects(c, TYPE).map(o => o.iri);
      if (types.includes(SH + 'NodeShape') && (types.includes(OWL + 'Class') || types.includes(RDFS + 'Class'))) shapes.push(c);
      for (const shape of [...new Set(shapes)].sort()) {
        if (seen.has(shape) || ['true', '1'].includes(this.literal(shape, SH + 'deactivated') || '')) continue;
        seen.add(shape);
        const read = this.objects(shape, SH + 'property').map(o => this.property(keyOf(o))).filter((p): p is Said & { key: string; path: string } => !!p);
        read.sort((a, b) => compare([a.order === null, a.order ?? 0, a.label || '', a.path], [b.order === null, b.order ?? 0, b.label || '', b.path]));
        for (const { key, path, ...said } of read) {
          void path;
          const kept = found.get(key);
          if (!kept) found.set(key, said);
          else { kept.label ??= said.label; kept.description ??= said.description; kept.order ??= said.order; kept.group ??= said.group; }
        }
      }
    }
    return found;
  }
  private property(node: string): (Said & { key: string; path: string }) | null {
    const at = this.one(node, SH + 'path');
    const back = at?.blank ? this.one(at.blank, SH + 'inversePath')?.iri : undefined;
    const path = at?.iri ?? back;
    if (!path) return null;
    const g = this.one(node, SH + 'group');
    return { key: (at?.iri ? '' : '^') + path, path, label: this.literal(node, SH + 'name'), description: this.literal(node, SH + 'description'),
             order: number(this.one(node, SH + 'order')),
             group: g ? { key: keyOf(g), label: this.literal(keyOf(g), RDFS + 'label') ?? local(keyOf(g)), order: number(this.one(keyOf(g), SH + 'order')) } : null };
  }
  heading(shapes: Map<string, Said>, key: string): string {
    const said = shapes.get(key)?.label;
    if (said) return said;
    const [path, back] = split(key), others = this.inverse.get(path) || [];
    if (!back) {
      for (const other of others) { const named = shapes.get('^' + other)?.label; if (named) return named; }
      return this.words(path);
    }
    return others.length ? this.words(others[0]) : `Linked here by \u201c${this.words(path)}\u201d`;
  }
  value(n: Node): DataValue {
    if (n.iri) return { iri: n.iri, label: this.label(n.iri), ...(this.g.terms.get(n.iri)?.out ? {} : { bare: true }) };
    if (n.value === undefined) return { unnamed: true };
    if (n.language) return { value: n.value, language: n.language };
    return n.datatype && n.datatype !== XSD + 'string' ? { value: n.value, datatype: n.datatype } : { value: n.value };
  }
  key(n: Node): [number, number, string] {
    if (n.value !== undefined && n.datatype && NUMERIC.has(n.datatype) && Number.isFinite(number(n) ?? NaN)) return [0, number(n)!, ''];
    return [1, 0, natural(n.iri ? this.label(n.iri) : n.value ?? '')];
  }
  nodes(iri: string, key: string): Node[] {
    const [path, back] = split(key), found = new Map<string, Node>();
    const all = back ? (this.g.byObject.get(iri) || []).filter(st => st.p === path).map(st => st.s) : this.objects(iri, path);
    for (const n of all) found.set(n.iri ? `<${n.iri}>` : n.blank ?? `"${n.value}"@${n.language || ''}^${n.datatype || ''}`, n);
    return [...found].map(([id, n]) => ({ n, at: [n.blank !== undefined, ...this.key(n), id] as (string | number | boolean)[] }))
      .sort((a, b) => compare(a.at, b.at)).map(x => x.n);
  }
}
const readers = new WeakMap<Source, Reader>();
function readerOf(g: Source): Reader { let r = readers.get(g); if (!r) readers.set(g, r = new Reader(g)); return r; }

function columnsOf(r: Reader, ofClass: string, items: Term[]): { columns: DataTable['columns']; ordered: boolean } {
  const shapes = r.shaped([ofClass]), name = (k: string) => r.heading(shapes, k), skip = new Set([TYPE, ...LABELS]);
  let keys = [...shapes].filter(([k, s]) => s.order !== null && !skip.has(k))
    .sort(([a, x], [b, y]) => compare([x.order!, name(a).toLowerCase(), a], [y.order!, name(b).toLowerCase(), b])).map(([k]) => k);
  const ordered = keys.length > 0;
  if (!ordered) {
    const sample = items.slice(0, SAMPLE), n = sample.length, having = new Map<string, number>(), values = new Map<string, Set<string>>();
    for (const t of sample) {
      const own = new Map<string, Set<string>>();
      for (const st of r.g.bySubject.get(t.iri) || []) if (!skip.has(st.p) && !st.p.startsWith(SH) && !st.p.startsWith(OWL) && st.o.blank === undefined) {
        if (!own.has(st.p)) own.set(st.p, new Set());
        own.get(st.p)!.add(st.o.iri ? `<${st.o.iri}>` : `"${st.o.value}"@${st.o.language || ''}^${st.o.datatype || ''}`);
      }
      for (const [p, said] of own) {
        having.set(p, (having.get(p) || 0) + 1);
        if (!values.has(p)) values.set(p, new Set());
        values.get(p)!.add([...said].sort().join('\n'));
      }
    }
    const telling = [...having.keys()].filter(p => n === 1 || having.get(p)! < n || values.get(p)!.size > 1)
      .sort((a, b) => compare([-having.get(a)!, name(a).toLowerCase(), a], [-having.get(b)!, name(b).toLowerCase(), b]));
    const most = telling.filter(p => having.get(p)! * 2 > n);
    keys = (most.length >= 3 ? most : telling.slice(0, 3)).slice(0, COLUMNS);
  }
  return { columns: keys.map(k => ({ key: k, label: name(k), description: shapes.get(k)?.description ?? null })), ordered };
}

export function table(g: Source, ofClass: string, matches: ((t: Term) => boolean) | null, offset: number, limit: number, sort: string, where: string): DataTable {
  const r = readerOf(g), cls = g.terms.get(ofClass);
  if (!cls) throw new Error('There is no such class in this source');
  limit = Math.max(1, Math.min(limit, PAGE)); offset = Math.max(0, offset);
  const items = g.sorted(new Set((g.byObject.get(ofClass) || []).filter(st => st.p === TYPE && st.s.iri && g.terms.get(st.s.iri)?.layer === 'data').map(st => st.s.iri!)));
  const { columns, ordered } = columnsOf(r, ofClass, items), keys = columns.map(c => c.key);
  const kept = matches ? items.filter(matches) : items;
  const pairs = where.split(/\s+/).filter(Boolean), chosen = new Map<string, string>();
  for (let i = 0; i < pairs.length; i += 2) {
    if (pairs[i + 1] === undefined || !keys.includes(pairs[i]) || chosen.has(pairs[i])) throw new Error('Filter by pairs of a column and the thing it links to, each column once');
    chosen.set(pairs[i], pairs[i + 1]);
  }
  const links = new Map<string, Map<string, Set<string>>>();
  for (const k of keys) {
    const [path, back] = split(k), found = new Map<string, Set<string>>();
    for (const t of items) for (const st of (back ? g.byObject : g.bySubject).get(t.iri) || []) {
      const other = back ? st.s.iri : st.o.iri;
      if (st.p !== path || !other) continue;
      if (!found.has(other)) found.set(other, new Set());
      found.get(other)!.add(t.iri);
    }
    links.set(k, found);
  }
  const held = [...chosen].map(([k, v]) => ({ k, only: links.get(k)!.get(v) || new Set<string>() }));
  let shown = kept.filter(t => held.every(h => h.only.has(t.iri)));
  const backwards = sort.startsWith('-'), by = backwards ? sort.slice(1) : sort;
  if (by === 'label') { if (backwards) shown = [...shown].reverse(); }
  else if (by) {
    if (!keys.includes(by)) throw new Error('Sort by one of the columns of the table');
    const ends = new Map<string, [number, number, string]>();
    for (const t of shown) {
      const found = r.nodes(t.iri, by).filter(n => n.blank === undefined).map(n => r.key(n));
      if (found.length) ends.set(t.iri, found.reduce((a, b) => (compare(b, a) < 0) !== backwards ? b : a));
    }
    const having = shown.filter(t => ends.has(t.iri)).sort((a, b) => (backwards ? -1 : 1) * compare(ends.get(a.iri)!, ends.get(b.iri)!));
    shown = [...having, ...shown.filter(t => !ends.has(t.iri))];
  }
  const rows = shown.slice(offset, offset + limit).map(t => ({ iri: t.iri, label: t.label, deprecated: t.deprecated, cells: keys.map((k): DataCell => {
    const values = r.nodes(t.iri, k);
    return { values: values.slice(0, CELL).map(v => r.value(v)), more: Math.max(0, values.length - CELL) };
  }) }));
  const filters: DataTable['filters'] = [];
  if (offset === 0) for (const column of columns) {
    const k = column.key, found = links.get(k)!;
    if (!found.size) continue;
    const left = new Set(kept.filter(t => held.every(h => h.k === k || h.only.has(t.iri))).map(t => t.iri));
    const wanted = chosen.get(k);
    const counts = new Map([...found].map(([o, ids]) => [o, [...ids].filter(i => left.has(i)).length]));
    const inOrder = g.sorted([...counts.keys()].filter(o => counts.get(o) || o === wanted));
    if (inOrder.length < 2 && !wanted) continue;
    const first = new Set([...inOrder].sort((a, b) => Number(a.iri !== wanted) - Number(b.iri !== wanted) || counts.get(b.iri)! - counts.get(a.iri)!).slice(0, CHOICES));
    filters.push({ key: k, label: column.label, chosen: wanted ?? null, more: inOrder.length - first.size,
                   choices: inOrder.filter(t => first.has(t)).map(t => ({ iri: t.iri, label: t.label, count: counts.get(t.iri)! })) });
  }
  return { class: { iri: ofClass, label: cls.label, definition: cls.definition }, total: shown.length, of: items.length, offset, columns, ordered, sort, rows, filters };
}

type Part = [string, boolean];
function gathering(r: Reader, iri: string, parts: Part[], offset: number, limit: number): { total: number; items: LinkedItem[] } {
  const found = new Set<string>(), out = parts.some(([, back]) => !back);
  for (const [p, back] of parts)
    for (const st of (back ? r.g.byObject : r.g.bySubject).get(iri) || []) { const other = back ? st.s.iri : st.o.iri; if (st.p === p && other) found.add(other); }
  const all = r.g.sorted(found).filter(t => out || t.layer === 'data' || CONCEPTS.includes(t.kind || ''));
  return { total: all.length, items: all.slice(offset, offset + limit).map(t =>
    ({ iri: t.iri, label: t.label, kind: t.kind ? r.label(t.kind) : null, ...(t.out ? {} : { bare: true }) })) };
}
function gatheredOf(r: Reader, iri: string): Map<string, Part[]> {
  const gathered = new Map<string, Part[]>();
  const add = (key: string, part: Part) => { const kept = gathered.get(key) || []; if (!kept.some(p => p[0] === part[0] && p[1] === part[1])) gathered.set(key, [...kept, part]); };
  const link = (p: string) => !NOT_LINKS.has(p) && !p.startsWith(SH);
  for (const st of r.g.bySubject.get(iri) || []) if (st.o.iri && link(st.p)) add(st.p, [st.p, false]);
  for (const st of r.g.byObject.get(iri) || []) if (st.s.iri && link(st.p)) add(r.inverse.get(st.p)?.[0] ?? '^' + st.p, [st.p, true]);
  return gathered;
}
export function more(g: Source, iri: string, key: string, offset: number): { key: string; total: number; offset: number; items: LinkedItem[] } {
  const r = readerOf(g), parts = gatheredOf(r, iri).get(key);
  if (!parts) throw new Error('Nothing is linked to this item that way');
  return { key, offset, ...gathering(r, iri, parts, offset, PAGE) };
}
export function page(g: Source, iri: string): ItemPage {
  const r = readerOf(g), t = g.terms.get(iri);
  if (!t) throw new Error('There is no such item in this source');
  const statements = g.bySubject.get(iri) || [];
  const classes = [...new Set(statements.filter(st => st.p === TYPE && st.o.iri).map(st => st.o.iri!))].sort();
  const shapes = r.shaped(classes), name = (k: string) => r.heading(shapes, k), gathered = gatheredOf(r, iri);
  const said = (k: string): Said | undefined => {
    const [path, back] = split(k);
    return shapes.get(k) ?? (back ? [] : r.inverse.get(path) || []).map(o => shapes.get('^' + o)).find(Boolean);
  };
  const place = (k: string) => [(said(k)?.order ?? null) === null, said(k)?.order ?? 0, name(k).toLowerCase(), k];
  const inPlace = (keys: Iterable<string>) => [...keys].sort((a, b) => compare(place(a), place(b)));
  const own = new Set(statements.filter(st => !st.o.iri && !st.p.startsWith(SH) && st.p !== TYPE
    && !(st.o.value !== undefined && ((LABELS.includes(st.p) && st.o.value === t.label) || st.o.value === t.definition))).map(st => st.p));
  const facts = inPlace(own).map(p => {
    const values = r.nodes(iri, p).filter(n => !n.iri && !(n.value !== undefined && ((LABELS.includes(p) && n.value === t.label) || n.value === t.definition)));
    return { key: p, label: name(p), description: said(p)?.description ?? null, values: values.slice(0, VALUES).map(v => r.value(v)), more: Math.max(0, values.length - VALUES) };
  });
  const sections = new Map<string, { label: string | null; order: number | null; gatherings: Gathering[] }>();
  for (const k of inPlace(gathered.keys())) {
    const found = gathering(r, iri, gathered.get(k)!, 0, LINKED);
    if (!found.total) continue;
    const group = said(k)?.group, at = group?.key ?? '';
    if (!sections.has(at)) sections.set(at, { label: group?.label ?? null, order: group?.order ?? null, gatherings: [] });
    sections.get(at)!.gatherings.push({ key: k, label: name(k), description: said(k)?.description ?? null, ...found });
  }
  const last = sections.get('');
  sections.delete('');
  const linked = [...sections.values()].sort((a, b) => compare([a.order === null, a.order ?? 0, a.label!.toLowerCase()], [b.order === null, b.order ?? 0, b.label!.toLowerCase()]));
  return { iri, label: t.label, definition: t.definition, classes: classes.map((c): Member => ({ iri: c, label: r.label(c) })), facts,
           linked: [...linked, ...(last ? [last] : [])].map(s => ({ label: s.label, gatherings: s.gatherings })) };
}
