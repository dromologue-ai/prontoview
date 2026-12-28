// The concepts of a source, on their own (change 094): its headings, the areas beneath them, and its lists of values. The
// same rules as the server's src/prontoview/concepts.py, which says what each part means, for a draft or a published
// source; a test holds the two alike.

import type { ConceptEntry, ConceptGroup, ConceptListing, ConceptUse, Member } from './api';
import type { RuleStatement } from './rules';

const RDF = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#', RDFS = 'http://www.w3.org/2000/01/rdf-schema#';
const OWL = 'http://www.w3.org/2002/07/owl#', SKOS = 'http://www.w3.org/2004/02/skos/core#', SH = 'http://www.w3.org/ns/shacl#';
const SUBJECT = 'http://purl.org/dc/terms/subject', IN_GROUP = 'https://dromologue.ai/ns/archetypes#inGroup', TYPE = RDF + 'type';
const SO = 'https://skill-ontology.ai/ns#';
/** A bounded context (Skill-O): which terms apply where. It is part of the ontology, never a record. */
export const CONTEXT = SO + 'Context';
const CONCEPT = SKOS + 'Concept', SCHEME = SKOS + 'ConceptScheme', COLLECTION = SKOS + 'Collection';
const KINDS = [CONCEPT, SCHEME, COLLECTION], CLASS_TYPES = [OWL + 'Class', RDFS + 'Class'], GROUPING = [IN_GROUP, SUBJECT];
const VIA = [SKOS + 'broader', SKOS + 'narrower', SKOS + 'topConceptOf', SKOS + 'hasTopConcept', SKOS + 'member'];
const PAGE = 200, SHOWN = 50, LIST_LIMIT = 5000, CONTEXTS = 200;

interface Term { iri: string; label: string; kind: string | null; definition: string | null; synonyms: string[]; out: number }
/** The statements of a source as local.ts reads them. */
export interface Source { terms: Map<string, Term>; bySubject: Map<string, RuleStatement[]>; byObject: Map<string, RuleStatement[]>;
  statements: RuleStatement[]; tree: { child: string; parent: string; via: string }[]; sorted(iris: Iterable<string>): Term[] }
type Links = Map<string, Set<string>>;
interface Structure { kinds: Links; parents: Links; children: Links; schemes: Links; placed: Links }

const local = (iri: string) => { for (const m of ['#', '/', ':']) { const c = iri.lastIndexOf(m); if (c > 0 && c < iri.length - 1) return iri.slice(c + 1); } return iri; };
const add = (to: Links, key: string, value: string) => { (to.get(key) ?? to.set(key, new Set()).get(key)!).add(value); };
const of = (links: Links, key: string) => links.get(key) ?? new Set<string>();
const compare = (a: (string | number)[], b: (string | number)[]) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] < b[i] ? -1 : 1; return 0; };
const out = (g: Source, s: string, p: string) => (g.bySubject.get(s) || []).filter(st => st.p === p).map(st => st.o);
const label = (g: Source, iri: string) => g.terms.get(iri)?.label ?? local(iri);
const member = (g: Source, iri: string): Member => ({ iri, label: label(g, iri) });

const kept = new WeakMap<Source, Structure>();
export function structure(g: Source): Structure {
  const known = kept.get(g);
  if (known) return known;
  const told: Structure = { kinds: new Map(), parents: new Map(), children: new Map(), schemes: new Map(), placed: new Map() };
  const join = (child: string, parent: string) => { if (child !== parent) { add(told.parents, child, parent); add(told.children, parent, child); } };
  const broader = new Set<string>();
  for (const e of g.tree) {
    if (VIA.includes(e.via)) join(e.child, e.parent);
    if (e.via === SKOS + 'broader' || e.via === SKOS + 'narrower') broader.add(e.child);
    if (GROUPING.includes(e.via)) add(told.placed, e.parent, e.child);
  }
  for (const st of g.statements) if (st.s.iri && st.o.iri) {
    if (st.p === TYPE && KINDS.includes(st.o.iri)) add(told.kinds, st.s.iri, st.o.iri);
    if (st.p === SKOS + 'inScheme' || st.p === SKOS + 'topConceptOf') add(told.schemes, st.s.iri, st.o.iri);
    if (st.p === SKOS + 'hasTopConcept') add(told.schemes, st.o.iri, st.s.iri);
  }
  // A concept with nothing broader, which only says which scheme it is in, stands directly in that scheme.
  for (const [child, schemes] of told.schemes) if (!broader.has(child)) for (const scheme of schemes) join(child, scheme);
  kept.set(g, told);
  return told;
}
function below(told: Structure, iri: string): Set<string> {
  const seen = new Set([iri]), queue = [iri];
  while (queue.length) for (const c of of(told.children, queue.pop()!)) if (!seen.has(c)) { seen.add(c); queue.push(c); }
  return seen;
}

/** The concept a term is found under: itself for a concept; for a class, the first concept it falls into, directly or
 * through a superclass; none for anything else. */
export function nearest(g: Source, iri: string): string {
  const told = structure(g);
  if (told.kinds.has(iri) || told.parents.has(iri) || told.children.has(iri)) return iri;
  const seen = new Set([iri]);
  for (let level = [iri]; level.length;) {
    const found = g.sorted(new Set(level.flatMap(i => g.tree.filter(e => e.child === i && GROUPING.includes(e.via)).map(e => e.parent))));
    if (found.length) return found[0].iri;
    const above = level.flatMap(i => g.tree.filter(e => e.child === i && e.via === RDFS + 'subClassOf').map(e => e.parent));
    level = [...new Set(above)].filter(i => !seen.has(i));
    level.forEach(i => seen.add(i));
  }
  return '';
}

/** One level of the map of the concepts: the schemes, or the concepts directly under a term, sized by the concepts beneath. */
export function mapLevel(g: Source, iri: string, limit: number, centre: unknown) {
  const told = structure(g);
  let level: string[], lone = 0;
  if (iri) level = [...of(told.children, iri)];
  else {
    const tops = [...new Set([...told.kinds.keys(), ...told.parents.keys(), ...told.children.keys()])].filter(t => !of(told.parents, t).size);
    level = tops.filter(t => of(told.children, t).size);
    lone = tops.length - level.length;
  }
  const items = g.sorted(level).map(t => ({ iri: t.iri, label: t.label, size: below(told, t.iri).size, children: of(told.children, t.iri).size, kind: t.kind }))
    .sort((a, b) => b.size - a.size);
  return { centre, total: items.length, shown: Math.min(items.length, limit), perspective: 'concepts',
           outside: lone ? [{ namespace: 'in no scheme', count: lone }] : [], items: items.slice(0, limit) };
}

// The links whose rules name each concept as an allowed value (sh:in, sh:hasValue), with the class each rule is about.
type Pair = [string, string];
const pairKey = (link: string, owner: string) => `${link}\n${owner}`;
const asPair = (key: string) => key.split('\n') as Pair;
function allowed(g: Source): Links {
  const found: Links = new Map(), key = (n: { iri?: string; blank?: string }) => n.iri ?? n.blank ?? '';
  for (const st of g.statements) {
    if (st.p !== SH + 'in' && st.p !== SH + 'hasValue') continue;
    const rule = key(st.s), path = out(g, rule, SH + 'path').find(o => o.iri)?.iri;
    if (!path) continue;
    let values = [st.o];
    if (st.p === SH + 'in') {
      values = [];
      const seen = new Set<string>();
      for (let head = key(st.o); head && !seen.has(head) && seen.size < LIST_LIMIT; head = key(out(g, head, RDF + 'rest')[0] || {})) {
        seen.add(head);
        values.push(...out(g, head, RDF + 'first').slice(0, 1));
      }
    }
    const owners = new Set<string>();
    for (const holder of g.byObject.get(rule) || []) if (holder.p === SH + 'property') {
      for (const t of out(g, key(holder.s), SH + 'targetClass')) if (t.iri) owners.add(t.iri);
      if (holder.s.iri && out(g, holder.s.iri, TYPE).some(t => CLASS_TYPES.includes(t.iri || ''))) owners.add(holder.s.iri);
    }
    for (const value of values) if (value.iri) for (const owner of owners.size ? owners : ['']) add(found, value.iri, pairKey(path, owner));
  }
  return found;
}
/** The links without a class to start from are left out where the same link is given with one. */
function namedOnly(uses: Map<string, number>): Map<string, number> {
  const named = new Set([...uses.keys()].map(asPair).filter(([, owner]) => owner).map(([link]) => link));
  return new Map([...uses].filter(([k]) => { const [link, owner] = asPair(k); return owner || !named.has(link); }));
}
function said(g: Source, uses: Map<string, number>): ConceptUse[] {
  return [...namedOnly(uses)].map(([k, count]): ConceptUse => {
    const [link, owner] = asPair(k);
    return { link: member(g, link), from: owner ? member(g, owner) : null, count };
  }).sort((a, b) => compare([-a.count, a.link.label.toLowerCase(), (a.from?.label || '').toLowerCase(), a.link.iri],
                            [-b.count, b.link.label.toLowerCase(), (b.from?.label || '').toLowerCase(), b.link.iri])).slice(0, SHOWN);
}
function usesOf(g: Source, iri: string, rules: Links): Map<string, number> {
  const uses = new Map([...of(rules, iri)].map(k => [k, 0] as [string, number])), from = new Map<string, Set<string>>();
  for (const st of g.byObject.get(iri) || []) {
    if (!st.s.iri || GROUPING.includes(st.p) || [SKOS, OWL, RDFS, RDF, SH].some(ns => st.p.startsWith(ns))) continue;
    const kind = g.terms.get(st.s.iri)?.kind || '';
    if (kind !== CONTEXT) add(from, pairKey(st.p, kind), st.s.iri);
  }
  for (const [k, items] of from) uses.set(k, items.size);
  return uses;
}

/** The concepts a page at a time, gathered by scheme: first the schemes that things are placed in, then the lists of values. */
export function listing(g: Source, offset = 0, q = ''): ConceptListing {
  const told = structure(g), words = q.toLowerCase().match(/[\p{L}\p{N}_]+/gu) || [], rules = allowed(g);
  const position = new Map(g.sorted(g.terms.keys()).map((t, n) => [t.iri, n]));
  const ranked = (iris: Iterable<string>) => [...iris].filter(i => position.has(i)).sort((a, b) => position.get(a)! - position.get(b)!);
  const holding = (kinds: string[]) => [...told.kinds].filter(([, own]) => kinds.some(k => own.has(k))).map(([iri]) => iri);
  const concepts = holding([CONCEPT, COLLECTION]), known = new Set(concepts);
  const schemes = new Set([...holding([SCHEME]), ...[...told.schemes.values()].flatMap(s => [...s])]);
  const home = (iri: string, seen: string[] = []): string => {
    const own = ranked(of(told.schemes, iri));
    if (own.length) return own[0];
    for (const up of ranked(of(told.parents, iri))) {
      if (schemes.has(up)) return up;
      if (!seen.includes(up) && known.has(up)) { const found = home(up, [...seen, iri]); if (found) return found; }
    }
    return '';
  };
  const groups = new Map<string, string[]>();
  for (const iri of ranked(concepts)) { const at = home(iri); (groups.get(at) ?? groups.set(at, []).get(at)!).push(iri); }
  for (const scheme of schemes) if (!groups.has(scheme)) groups.set(scheme, []);
  const hasThings = (group: string) => groups.get(group)!.some(i => of(told.placed, i).size);
  const order = [...groups.keys()].sort((a, b) => compare([hasThings(a) ? 0 : 1, a ? 0 : 1, position.get(a) ?? -1], [hasThings(b) ? 0 : 1, b ? 0 : 1, position.get(b) ?? -1]));
  const heads: ConceptGroup[] = [], lines: { group: number; iri: string; depth: number; over: string }[] = [];
  for (const group of order) {
    const every = groups.get(group)!, members = new Set(every), seen = new Set<string>();
    let line: { iri: string; depth: number; over: string }[] = [];
    // From the top down, each concept after the one above it; a ring of concepts with no top is entered at its first.
    for (const start of [...every.filter(i => ![...of(told.parents, i)].some(p => members.has(p))), ...every]) {
      const stack = [{ iri: start, depth: 0, over: '' }];
      while (stack.length) {
        const at = stack.pop()!;
        if (seen.has(at.iri)) continue;
        seen.add(at.iri); line.push(at);
        stack.push(...ranked(of(told.children, at.iri)).filter(c => members.has(c) && !seen.has(c)).reverse().map(c => ({ iri: c, depth: at.depth + 1, over: at.iri })));
      }
    }
    if (words.length) {
      line = line.filter(({ iri }) => { const t = g.terms.get(iri)!, names = [t.label, ...t.synonyms].join(' ').toLowerCase(); return words.every(w => names.includes(w)); })
        .map(({ iri }) => ({ iri, depth: 0, over: '' }));
      if (!line.length) continue;
    }
    const scheme = group ? g.terms.get(group)! : null, taken = new Map(every.flatMap(i => [...of(rules, i)]).map(k => [k, 0]));
    heads.push({ iri: scheme?.iri ?? null, label: scheme?.label ?? null, definition: scheme?.definition ?? null, areas: hasThings(group), total: line.length, uses: said(g, taken) });
    for (const at of line) lines.push({ group: heads.length - 1, ...at });
  }
  const items = lines.slice(offset, offset + PAGE).map(({ group, iri, depth, over }): ConceptEntry => {
    const t = g.terms.get(iri)!, inside = ranked(of(told.placed, iri));
    return { iri, label: t.label, definition: t.definition, synonyms: t.synonyms, scheme: group, depth,
             broader: ranked(of(told.parents, iri)).filter(p => p !== over && !schemes.has(p)).slice(0, SHOWN).map(p => member(g, p)),
             things: { total: inside.length, items: inside.slice(0, SHOWN).map(i => member(g, i)) },
             within: new Set([...below(told, iri)].flatMap(c => [...of(told.placed, c)])).size, uses: said(g, usesOf(g, iri, rules)) };
  });
  return { declared: concepts.length > 0, offset, q, total: lines.length, schemes: heads, items, counts: { schemes: schemes.size, concepts: concepts.length },
           contexts: contexts(g), unplaced: order.some(hasThings) ? unplaced(g, told) : { total: 0, items: [] } };
}

/** The classes the ontology describes that fall into no concept, themselves or through a superclass. */
function unplaced(g: Source, told: Structure) {
  const done = new Set<string>(), queue = [...told.placed.values()].flatMap(s => [...s]), narrower: Links = new Map();
  for (const e of g.tree) if (e.via === RDFS + 'subClassOf') add(narrower, e.parent, e.child);
  while (queue.length) { const iri = queue.pop()!; if (!done.has(iri)) { done.add(iri); queue.push(...of(narrower, iri)); } }
  const classes = new Set(g.statements.filter(st => st.p === TYPE && st.s.iri && CLASS_TYPES.includes(st.o.iri || '')).map(st => st.s.iri!));
  const left = g.sorted([...classes].filter(i => !done.has(i) && ![RDF, RDFS, OWL, SKOS, SH].some(ns => i.startsWith(ns))));
  return { total: left.length, items: left.slice(0, SHOWN).map(t => member(g, t.iri)) };
}

/** The bounded contexts a source declares: each with its meaning, the concepts it serves and the terms that apply in it. */
function contexts(g: Source) {
  const found = g.sorted(new Set(g.statements.filter(st => st.p === TYPE && st.o.iri === CONTEXT && st.s.iri).map(st => st.s.iri!)));
  const named = (iri: string, p: string) => g.sorted(new Set(out(g, iri, p).flatMap(o => o.iri || []))).slice(0, CONTEXTS).map(t => member(g, t.iri));
  return found.slice(0, CONTEXTS).map(t => ({ iri: t.iri, label: t.label, definition: t.definition, serves: named(t.iri, SUBJECT), includes: named(t.iri, SO + 'includes') }));
}

/** How many concepts have things placed in them: where any have, the concepts are the way in. */
export const areas = (g: Source): number => [...structure(g).placed.keys()].filter(concept => structure(g).kinds.has(concept)).length;
