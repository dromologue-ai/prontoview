// Things with no name: the blank nodes of a graph file that are data, and not a part of an ontology, a rule or a list
// (spec 017 GF-03). Each is given an address of the form _:b1, so every view shows it and every link to it can be
// followed, as for a thing with an IRI. The server decides which they are in src/prontoview/index.py (_things and
// _members), and a test holds the two alike.

import type { Node, RuleStatement } from './rules';

const RDF = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#', RDFS = 'http://www.w3.org/2000/01/rdf-schema#';
const OWL = 'http://www.w3.org/2002/07/owl#', SH = 'http://www.w3.org/ns/shacl#';
const TYPE = RDF + 'type', FIRST = RDF + 'first', REST = RDF + 'rest';

export interface Structure { types: Set<string>; predicates: Set<string> }
type About = Map<string, RuleStatement[]>;

function describes(st: RuleStatement, { types, predicates }: Structure): boolean {
  const o = st.o.iri;
  return predicates.has(st.p) || ((st.p.startsWith(SH) || st.p.startsWith(OWL)) && st.p !== OWL + 'sameAs')
    || (st.p === TYPE && !!o && (types.has(o) || o.startsWith(OWL) || o.startsWith(RDFS) || o.startsWith(SH)));
}

/** The members of the list that starts at a blank node, and the statements that make it up; none when it is not a list. */
export function listAt(about: (blank: string) => RuleStatement[], head: string): { members: Node[]; cells: RuleStatement[] } {
  const members: Node[] = [], cells: RuleStatement[] = [], seen = new Set<string>();
  for (let at: string | undefined = head; at && !seen.has(at);) {
    seen.add(at);
    const said: RuleStatement[] = about(at), first = said.find(st => st.p === FIRST);
    if (!first) break;
    members.push(first.o); cells.push(...said);
    at = said.find(st => st.p === REST)?.o.blank;
  }
  return { members, cells };
}

/** The statements with each thing that has no name given its address, and a link from each thing to every member of a list
 * it leads to. `schema` says which IRIs are terms of the ontology. */
export function addressed(statements: RuleStatement[], schema: (iri: string) => boolean, structure: Structure): { statements: RuleStatement[]; listed: RuleStatement[] } {
  const about: About = new Map(), leads: { st: RuleStatement; item: boolean }[] = [];
  for (const st of statements) {
    if (st.s.blank) (about.get(st.s.blank) ?? about.set(st.s.blank, []).get(st.s.blank)!).push(st);
    else if (st.o.blank && st.s.iri) leads.push({ st, item: !schema(st.s.iri) });
  }
  if (!about.size) return { statements, listed: [] };
  const led = new Set(leads.map(l => l.st.o.blank!));
  for (const said of about.values()) for (const st of said) if (st.o.blank) led.add(st.o.blank);
  const queue = [...leads.filter(l => l.item).map(l => l.st.o.blank!), ...[...about.keys()].filter(b => !led.has(b))];
  const things = new Set<string>(), seen = new Set<string>();
  while (queue.length) {
    const at = queue.pop()!, said = about.get(at);
    if (!said || seen.has(at)) continue;
    seen.add(at);
    if (!said.some(st => st.p === FIRST)) {
      if (said.some(st => describes(st, structure))) continue;
      things.add(at);
    }
    for (const st of said) if (st.o.blank) queue.push(st.o.blank);
  }
  if (!things.size && !leads.some(l => l.item)) return { statements, listed: [] };
  const named = (n: Node): Node => (n.blank && things.has(n.blank) ? { iri: n.blank } : n);
  const listed: RuleStatement[] = [];
  const spread = (st: RuleStatement) => {
    if (!st.o.blank || things.has(st.o.blank)) return;
    for (const m of listAt(b => about.get(b) || [], st.o.blank).members.map(named)) if (m.iri) listed.push({ s: named(st.s), p: st.p, o: m });
  };
  for (const l of leads) if (l.item) spread(l.st);
  for (const thing of things) about.get(thing)!.forEach(spread);
  return { statements: statements.map(st => (st.s.blank || st.o.blank ? { ...st, s: named(st.s), o: named(st.o) } : st)), listed };
}

/** The statements with every blank node called by its place in the order of first use, b1, b2 and on, with `before` in
 * front, as the server calls them; so a draft gives a thing with no name one address for as long as it is kept. */
export function renamed(statements: RuleStatement[], before = ''): RuleStatement[] {
  const names = new Map<string, string>();
  const stable = <T extends Node | undefined>(n: T): T => {
    if (!n?.blank) return n;
    if (!names.has(n.blank)) names.set(n.blank, `_:${before}b${names.size + 1}`);
    return { blank: names.get(n.blank)! } as T;
  };
  return statements.map(st => (st.s.blank || st.o.blank || st.g?.blank ? { ...st, s: stable(st.s), o: stable(st.o), ...(st.g ? { g: stable(st.g) } : {}) } : st));
}
