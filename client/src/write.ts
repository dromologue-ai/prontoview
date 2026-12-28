// Writing a draft as a file (spec 017 GF-08): Turtle, TriG, N-Triples, N-Quads or JSON-LD, whole and in a plain layout.
// Every statement is kept, with its named graph and the thing with no name it is about; what the file it came from said
// only in its layout, its comments among them, is not. Turtle and N-Triples hold no named graphs.

import N3Writer from 'n3/src/N3Writer';
import F from 'n3/src/N3DataFactory';
import type { Node, RuleStatement } from './rules';

export type Format = 'Turtle' | 'TriG' | 'N-Triples' | 'N-Quads' | 'JSON-LD';
export const FORMATS: { name: Format; ending: string; type: string; graphs: boolean }[] = [
  { name: 'Turtle', ending: 'ttl', type: 'text/turtle', graphs: false }, { name: 'TriG', ending: 'trig', type: 'application/trig', graphs: true },
  { name: 'N-Triples', ending: 'nt', type: 'application/n-triples', graphs: false }, { name: 'N-Quads', ending: 'nq', type: 'application/n-quads', graphs: true },
  { name: 'JSON-LD', ending: 'jsonld', type: 'application/ld+json', graphs: true }];

const RDF = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#', STRING = 'http://www.w3.org/2001/XMLSchema#string';
const TYPE = RDF + 'type', FIRST = RDF + 'first', REST = RDF + 'rest', NIL = RDF + 'nil';
const keyOf = (n: Node) => n.iri ?? n.blank ?? '';

function term(n: Node) {
  if (n.iri !== undefined) return F.namedNode(n.iri);
  if (n.blank) return F.blankNode(n.blank.replace(/^_:/, ''));
  return F.literal(n.value ?? '', n.language || (n.datatype && n.datatype !== STRING ? F.namedNode(n.datatype) : undefined));
}
/** The statements of each named graph together, and in each those about one thing together, both in the order first met. */
function grouped(statements: RuleStatement[]): Map<string, { graph?: Node; about: Map<string, RuleStatement[]> }> {
  const graphs = new Map<string, { graph?: Node; about: Map<string, RuleStatement[]> }>([['', { about: new Map() }]]);
  for (const st of statements) {
    const g = st.g ? keyOf(st.g) : '', s = keyOf(st.s);
    if (!graphs.has(g)) graphs.set(g, { graph: st.g, about: new Map() });
    const { about } = graphs.get(g)!;
    if (!about.has(s)) about.set(s, []);
    about.get(s)!.push(st);
  }
  return graphs;
}

export async function write(statements: RuleStatement[], format: Format, prefixes: Record<string, string>, base = ''): Promise<string> {
  if (statements.some(st => st.g) && !FORMATS.find(f => f.name === format)!.graphs) throw new Error(`${format} holds no named graphs, and this has some: choose TriG, N-Quads or JSON-LD`);
  // An address made from the file's own name, as <> or <#ada> is, is written as it was, so the file means the same wherever
  // it lies; the formats of a statement to a line can hold only whole addresses.
  const folder = base.startsWith('file:') && !/^N-/.test(format) ? base.slice(0, base.lastIndexOf('/') + 1) : null;
  const near = (n: Node): Node => {
    if (!folder || !n.iri?.startsWith(folder)) return n;
    if (n.iri === base || n.iri.startsWith(`${base}#`)) return { iri: n.iri.slice(base.length) };
    return /^[\w%.-]*\w(#|$)/.test(n.iri.slice(folder.length)) ? { iri: n.iri.slice(folder.length) } : n;
  };
  if (folder) statements = statements.map(st => ({ ...st, s: near(st.s), o: near(st.o), ...(st.g ? { g: near(st.g) } : {}) }));
  if (format === 'JSON-LD') return jsonld(statements, prefixes);
  const writer = new N3Writer(format === 'Turtle' || format === 'TriG' ? { format, prefixes } : { format });
  for (const { graph, about } of grouped(statements).values()) for (const said of about.values()) {
    // The same property is said once, with all its values after it.
    const order = [...new Set(said.map(st => st.p))];
    for (const st of [...said].sort((a, b) => order.indexOf(a.p) - order.indexOf(b.p)))
      writer.addQuad(F.quad(term(st.s), F.namedNode(st.p), term(st.o), graph ? term(graph) : undefined));
  }
  return new Promise((resolve, reject) => writer.end((error, text) => (error ? reject(error) : resolve(text))));
}

/** A change as SPARQL 1.1 Update, each graph's statements together, for whoever holds the graph (spec 017 GF-16). The server
 * writes the same in src/prontoview/handover.py. */
export async function asUpdate(add: RuleStatement[], remove: RuleStatement[], notes: string[]): Promise<string> {
  const block = async (statements: RuleStatement[]) => {
    const parts: string[] = [];
    for (const { graph, about } of grouped(statements).values()) if (about.size) {
      const lines = (await write([...about.values()].flat().map(st => ({ ...st, g: undefined })), 'N-Triples', {})).trim().split('\n');
      parts.push(graph ? `  GRAPH <${graph.iri}> {\n${lines.map(l => `    ${l}`).join('\n')}\n  }` : lines.map(l => `  ${l}`).join('\n'));
    }
    return `{\n${parts.join('\n')}\n}`;
  };
  const parts = [...(remove.length ? [`DELETE DATA ${await block(remove)}`] : []), ...(add.length ? [`INSERT DATA ${await block(add)}`] : [])];
  return `${notes.map(n => `# ${n.split(/\s+/).join(' ')}\n`).join('')}${parts.join(' ;\n')}\n`;
}

type Json = string | { [key: string]: Json | Json[] };
function jsonld(statements: RuleStatement[], prefixes: Record<string, string>): string {
  // A short name is used only where it cannot be read as anything else: no address here may start with it as its scheme.
  const schemes = new Set(statements.flatMap(st => [st.s.iri, st.p, st.o.iri, st.o.datatype, st.g?.iri]).map(i => i?.split(':')[0]));
  const short = Object.entries(prefixes).filter(([name, space]) => /^[a-z][\w-]*$/i.test(name) && /[#/:?]$/.test(space) && !schemes.has(name))
    .sort((a, b) => b[1].length - a[1].length);
  const used = new Set<string>();
  const iri = (address: string) => {
    const found = short.find(([, space]) => address.startsWith(space) && /^[\p{L}\p{N}_][\p{L}\p{N}_.-]*$/u.test(address.slice(space.length)));
    if (!found) return address;
    used.add(found[0]);
    return `${found[0]}:${address.slice(found[1].length)}`;
  };
  const graphs = grouped(statements), whole: Json[] = [];
  // A list is written as one where nothing would be lost: each part of it is led to once and says only its member and the rest.
  const led = new Map<string, number>(), homes = new Map<string, Set<string>>();
  for (const st of statements) {
    if (st.o.blank) led.set(st.o.blank, (led.get(st.o.blank) || 0) + 1);
    if (st.s.blank) (homes.get(st.s.blank) ?? homes.set(st.s.blank, new Set()).get(st.s.blank)!).add(st.g ? keyOf(st.g) : '');
    if (st.g?.blank) led.set(st.g.blank, 2);
  }
  for (const [name, { graph, about }] of graphs) {
    const inside = new Set<string>();
    const list = (head: Node): Node[] | null => {
      const members: Node[] = [], cells: string[] = [];
      for (let at = head; at.iri !== NIL;) {
        const said = at.blank ? about.get(at.blank) : undefined;
        if (!said || said.length !== 2 || led.get(at.blank!) !== 1 || homes.get(at.blank!)!.size !== 1 || cells.includes(at.blank!)) return null;
        const first = said.find(st => st.p === FIRST), rest = said.find(st => st.p === REST);
        if (!first || !rest || rest.o.value !== undefined) return null;
        members.push(first.o); cells.push(at.blank!); at = rest.o;
      }
      cells.forEach(c => inside.add(c));
      return members;
    };
    const value = (n: Node, of: string): Json => {
      if (n.value !== undefined) return n.language ? { '@value': n.value, '@language': n.language } : n.datatype && n.datatype !== STRING ? { '@value': n.value, '@type': iri(n.datatype) } : n.value;
      const members = n.iri === NIL || (n.blank && of !== FIRST && of !== REST) ? list(n) : null;
      if (members) return { '@list': members.map(m => value(m, '')) };
      return { '@id': n.iri !== undefined ? iri(n.iri) : n.blank! };
    };
    const nodes: { key: string; node: { [key: string]: Json | Json[] } }[] = [];
    for (const [s, said] of about) {
      const node: { [key: string]: Json | Json[] } = { '@id': said[0].s.iri !== undefined ? iri(s) : s };
      const typed = said.filter(st => st.p === TYPE && st.o.value === undefined);
      if (typed.length) node['@type'] = typed.map(st => (st.o.iri !== undefined ? iri(st.o.iri) : st.o.blank!));
      for (const p of new Set(said.filter(st => !typed.includes(st)).map(st => st.p))) {
        const values = said.filter(st => st.p === p && !typed.includes(st)).map(st => value(st.o, p));
        node[iri(p)] = values.length === 1 ? values[0] : values;
      }
      nodes.push({ key: s, node });
    }
    const kept = nodes.filter(n => !inside.has(n.key)).map(n => n.node);
    if (graph) whole.push({ '@id': graph.iri !== undefined ? iri(graph.iri) : graph.blank!, '@graph': kept }); else whole.push(...kept);
    void name;
  }
  const context = Object.fromEntries(short.filter(([name]) => used.has(name)).sort(([a], [b]) => (a < b ? -1 : 1)));
  return `${JSON.stringify({ '@context': context, '@graph': whole }, null, 2)}\n`;
}
