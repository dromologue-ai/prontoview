// Reading RDF/XML and JSON-LD files in the browser (V-56, change 088). Built apart from the page's own script, as
// static/formats.js, and loaded from the page's own host only when such a file is opened, so nobody else waits for it.
// A file is data: nothing it names is fetched, and nothing in it is expanded beyond the short names it declares.

import { RdfXmlParser } from 'rdfxml-streaming-parser';
import { JsonLdParser } from 'jsonld-streaming-parser';
import { DataFactory } from 'rdf-data-factory';

interface Reading { on(event: 'data', then: (quad: N3Quad) => void): unknown; on(event: 'error', then: (error: Error) => void): unknown;
                    on(event: 'end', then: () => void): unknown; write(text: string): unknown; end(): unknown }
function collect(reading: Reading, text: string): Promise<N3Quad[]> {
  return new Promise((resolve, reject) => {
    const quads: N3Quad[] = [];
    reading.on('data', quad => quads.push(quad));
    reading.on('error', reject);
    reading.on('end', () => resolve(quads));
    reading.write(text);
    reading.end();
  });
}

const RDF = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#';
const PLAIN = new Set(['amp', 'lt', 'gt', 'quot', 'apos']);
// The parser takes a file cut short as whole, and leaves a short name inside another as it stands, so both are refused here.
export function xml(text: string, base: string): Promise<N3Quad[]> {
  const bare = text.replace(/<!--[\s\S]*?-->/g, '');
  const doctype = /<!DOCTYPE[^[>]*(?:\[([\s\S]*?)\]\s*)?>/.exec(bare);
  for (const [, name, double, single] of (doctype?.[1] || '').matchAll(/<!ENTITY\s+(\S+)\s+(?:"([^"]*)"|'([^']*)')/g)) {
    for (const [, inner] of (double ?? single ?? '').matchAll(/&([^#;\s][^;\s]*);/g)) {
      if (!PLAIN.has(inner)) throw new Error(`its short name ${name} is made from another, ${inner}, which is not read`);
    }
  }
  const body = (doctype ? bare.replace(doctype[0], '') : bare).replace(/<\?[\s\S]*?\?>/g, '').trim();
  const root = /^<((?:[^\s<>/:]+:)?([^\s<>/:]+))((?:\s+[^\s=]+\s*=\s*(?:"[^"]*"|'[^']*'))*)\s*(\/?)>/.exec(body);
  if (!root) throw new Error('it does not start as an XML file does');
  if (root[2] === 'Ontology' && !/:about\s*=/.test(root[3])) {
    throw new Error('it is OWL/XML, another form of OWL. Save it as Turtle or RDF/XML in the tool that made it, then open that');
  }
  if (!text.includes(RDF)) throw new Error('it is XML, but it does not describe RDF');
  if (!root[4] && !new RegExp(`</${root[1].replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*>$`).test(body)) throw new Error('it stops before its end');
  return collect(new RdfXmlParser({ baseIRI: base }) as unknown as Reading, text.replace(/^\uFEFF/, ''));
}

// The parser's time grows with the square of a file's length, so a long list of items is read a few at a time, each part
// with the file's own context. An item named only within the file (_:name) is a stranger to the next part, so while it is
// read such a name is put as an address of our own, and turned back after.
const PART = 50;
function parts(whole: unknown): unknown[] {
  const cut = (items: unknown[], wrap: (some: unknown[]) => unknown) =>
    Array.from({ length: Math.ceil(items.length / PART) }, (_, n) => wrap(items.slice(n * PART, (n + 1) * PART)));
  if (Array.isArray(whole)) return cut(whole, some => some);
  const { '@context': context, '@graph': graph, ...rest } = (whole ?? {}) as Record<string, unknown>;
  if (!Array.isArray(graph) || Object.keys(rest).length) return [whole];
  return cut(graph, some => (context === undefined ? { '@graph': some } : { '@context': context, '@graph': some }));
}
const OURS = 'urn:prontoview:within-the-file:';
const marked = (_: string, value: unknown) => (typeof value === 'string' && value.startsWith('_:') ? OURS + encodeURIComponent(value.slice(2)) : value);
export async function json(text: string, base: string): Promise<N3Quad[]> {
  const documentLoader = { load: (address: string): Promise<never> => Promise.reject(
    new Error(`it takes its words from ${address}, and ProntoView fetches nothing a file names. Save it with its context inside, or as Turtle`)) };
  const dataFactory = new DataFactory();  // one for the whole file, so no two unnamed items are given the same name
  const names = new Map<string, N3Term>();
  const back = (t: N3Term): N3Term => {
    if (!t.value.startsWith(OURS)) return t;
    const name = decodeURIComponent(t.value.slice(OURS.length));
    if (t.termType === 'Literal') return dataFactory.literal(`_:${name}`, t.language || (t.datatype as never)) as N3Term;
    if (!names.has(name)) names.set(name, dataFactory.blankNode(`n${names.size + 1}`) as N3Term);
    return names.get(name)!;
  };
  const quads: N3Quad[] = [];
  for (const part of parts(JSON.parse(text.replace(/^\uFEFF/, '')))) {
    const read = await collect(new JsonLdParser({ baseIRI: base, documentLoader, dataFactory }) as unknown as Reading, JSON.stringify(part, marked));
    // A link with no address of its own says nothing in RDF, so it is left out, as the format's rules have it.
    for (const q of read) if (!q.predicate.value.startsWith(OURS)) quads.push({ ...q, subject: back(q.subject), predicate: q.predicate, object: back(q.object), graph: back(q.graph) });
  }
  return quads;
}
