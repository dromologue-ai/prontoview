// Whether an item of data meets the ontology's rules, for a draft kept in this browser. The same core of SHACL as the
// server's check (src/prontoview/conform.py), in the same words, so a draft and a source on the server are judged alike:
// a test holds the two to the same answers. A shape applies to an item when it targets one of the item's classes, or a
// class above one of them, or is itself such a class. Rules outside this core are named as not checked.

import type { Node, RuleStatement } from './rules';

const RDF = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#', RDFS = 'http://www.w3.org/2000/01/rdf-schema#';
const OWL = 'http://www.w3.org/2002/07/owl#', SH = 'http://www.w3.org/ns/shacl#', XSD = 'http://www.w3.org/2001/XMLSchema#';
const TYPE = RDF + 'type';
const CHECKED = ['minCount', 'maxCount', 'class', 'datatype', 'nodeKind', 'in', 'hasValue', 'pattern', 'minLength', 'maxLength',
  'minInclusive', 'maxInclusive', 'minExclusive', 'maxExclusive'];
const NOT_RULES = new Set([TYPE, SH + 'targetClass', SH + 'property', SH + 'path', SH + 'name', SH + 'description', SH + 'message',
  SH + 'severity', SH + 'order', SH + 'group', SH + 'deactivated', SH + 'flags', RDFS + 'label', RDFS + 'comment', SH + 'targetNode',
  SH + 'targetSubjectsOf', SH + 'targetObjectsOf', SH + 'defaultValue']);
const NUMERIC = new Set(['integer', 'decimal', 'double', 'float', 'int', 'long', 'short', 'byte', 'nonNegativeInteger', 'positiveInteger',
  'negativeInteger', 'nonPositiveInteger', 'unsignedInt', 'unsignedLong'].map(t => XSD + t));
export const FAILED: Record<string, string> = {
  minCount: 'missing or too few values', maxCount: 'too many values', class: 'links to the wrong kind of thing',
  datatype: 'the wrong kind of value', nodeKind: 'the wrong kind of value', in: 'a value that is not allowed', hasValue: 'lacks a value it must have',
  pattern: 'text of the wrong form', minLength: 'text too short', maxLength: 'text too long', minInclusive: 'a number out of range',
  maxInclusive: 'a number out of range', minExclusive: 'a number out of range', maxExclusive: 'a number out of range' };

export interface Problem { shape: string; path: string | null; constraint: string; message: string }
export interface Conformance { iri: string; shapes: string[]; rules: number; conforms: boolean; problems: Problem[]; unchecked: string[] }
// What the check reads: the statements about a node, and those that point at it.
export interface Statements { about(key: string): RuleStatement[]; pointing(key: string): RuleStatement[]; all: RuleStatement[] }
interface Property { path: string | null; inverse: boolean; constraints: Record<string, Node | Node[] | string>; unchecked: string[]; message: string | null }
interface Shape { iri: string; own: Record<string, Node | Node[] | string>; unchecked: string[]; properties: Property[]; off: boolean; message: string | null }

const keyOf = (n: Node) => (n.iri !== undefined ? n.iri : n.blank !== undefined ? n.blank : n.value ?? '');
const local = (iri: string) => { for (const m of ['#', '/', ':']) { const c = iri.lastIndexOf(m); if (c > 0 && c < iri.length - 1) return iri.slice(c + 1); } return iri; };
const text = (n: Node) => (n.blank !== undefined ? n.blank : n.iri ?? n.value ?? '');
const int = (n: unknown) => { const v = parseInt(text(n as Node), 10); return Number.isNaN(v) ? 0 : v; };
const number = (n: Node) => (n.value === undefined || n.value.trim() === '' ? null : Number.isNaN(Number(n.value)) ? null : Number(n.value));

export class Checker {
  private supers = new Map<string, Set<string>>();
  private byClass = new Map<string, Shape[]>();
  constructor(private store: Statements) {
    const targets: [string, string][] = [];
    for (const st of store.all) {
      if (st.p === RDFS + 'subClassOf' && st.s.iri && st.o.iri) {
        if (!this.supers.has(st.s.iri)) this.supers.set(st.s.iri, new Set());
        this.supers.get(st.s.iri)!.add(st.o.iri);
      }
      if (st.p === SH + 'targetClass' && st.s.iri && st.o.iri) targets.push([st.s.iri, st.o.iri]);
      if (st.p === TYPE && st.o.iri === SH + 'NodeShape' && st.s.iri && this.isClass(st.s.iri)) targets.push([st.s.iri, st.s.iri]);
    }
    const made = new Map<string, Shape>();
    for (const [shape, target] of [...new Set(targets.map(t => t.join('\n')))].sort().map(t => t.split('\n') as [string, string])) {
      if (!made.has(shape)) made.set(shape, this.shape(shape));
      const read = made.get(shape)!;
      if (read.off) continue;
      if (!this.byClass.has(target)) this.byClass.set(target, []);
      this.byClass.get(target)!.push(read);
    }
  }
  private objects(key: string, p: string): Node[] { return this.store.about(key).filter(st => st.p === p).map(st => st.o); }
  private one(key: string, p: string): Node | undefined { return this.objects(key, p)[0]; }
  private isClass(iri: string): boolean { return this.objects(iri, TYPE).some(o => o.iri === RDFS + 'Class' || o.iri === OWL + 'Class'); }
  private list(head: Node | undefined): Node[] {
    const items: Node[] = [], seen = new Set<string>();
    while (head && head.iri !== RDF + 'nil' && !seen.has(keyOf(head))) {
      seen.add(keyOf(head));
      const first = this.one(keyOf(head), RDF + 'first');
      if (first) items.push(first);
      head = this.one(keyOf(head), RDF + 'rest');
    }
    return items;
  }
  private constraints(key: string): [Record<string, Node | Node[] | string>, string[]] {
    const found: Record<string, Node | Node[] | string> = {}, other: string[] = [];
    for (const st of this.store.about(key)) {
      if (st.p === SH + 'flags') found.flags = text(st.o);
      if (NOT_RULES.has(st.p)) continue;
      const name = st.p.startsWith(SH) ? st.p.slice(SH.length) : local(st.p);
      if (st.p.startsWith(SH) && CHECKED.includes(name)) found[name] = name === 'in' ? this.list(st.o) : st.o;
      else if (st.p.startsWith(SH) && !other.includes(name)) other.push(name);
    }
    return [found, other];
  }
  private shape(iri: string): Shape {
    const [own, other] = this.constraints(iri);
    const properties: Property[] = this.objects(iri, SH + 'property').map(prop => {
      let path = this.one(keyOf(prop), SH + 'path'), inverse = false;
      if (path && path.iri === undefined) {
        const inner = this.one(keyOf(path), SH + 'inversePath');
        if (inner?.iri) { path = inner; inverse = true; } else path = undefined;
      }
      const [constraints, unknown] = this.constraints(keyOf(prop));
      const message = this.one(keyOf(prop), SH + 'message');
      return { path: path?.iri ?? null, inverse, constraints, unchecked: path ? unknown : ['path', ...unknown],
               message: message?.value !== undefined ? message.value : null };
    });
    const off = this.one(iri, SH + 'deactivated'), message = this.one(iri, SH + 'message');
    return { iri, own, unchecked: other, properties, off: off?.value === 'true' || off?.value === '1',
             message: message?.value !== undefined ? message.value : null };
  }
  above(classes: Iterable<string>): Set<string> {
    const out = new Set<string>(), queue = [...classes];
    while (queue.length) { const c = queue.pop()!; if (!out.has(c)) { out.add(c); queue.push(...(this.supers.get(c) || [])); } }
    return out;
  }
  types(key: string): string[] { return this.objects(key, TYPE).filter(o => o.iri).map(o => o.iri!); }

  check(iri: string, label: (iri: string) => string): Conformance {
    const classes = [...this.above(this.types(iri))].sort();
    const shapes: Shape[] = [];
    for (const c of classes) for (const s of this.byClass.get(c) || []) if (!shapes.includes(s)) shapes.push(s);
    const problems: Problem[] = [], unchecked = new Set<string>();
    let rules = 0;
    for (const shape of shapes) {
      shape.unchecked.forEach(u => unchecked.add(u));
      if (Object.keys(shape.own).length) {
        rules++;
        for (const [constraint, words] of this.fails(shape.own, [{ iri }], label))
          problems.push({ shape: shape.iri, path: null, constraint, message: shape.message || words });
      }
      for (const prop of shape.properties) {
        prop.unchecked.forEach(u => unchecked.add(u));
        if (!prop.path) continue;
        rules++;
        const values = prop.inverse ? this.store.pointing(iri).filter(st => st.p === prop.path).map(st => st.s) : this.objects(iri, prop.path);
        for (const [constraint, words] of this.fails(prop.constraints, values, label))
          problems.push({ shape: shape.iri, path: prop.path, constraint, message: prop.message || `${label(prop.path)}: ${words}` });
      }
    }
    return { iri, shapes: shapes.map(s => s.iri), rules, conforms: !problems.length, problems, unchecked: [...unchecked].sort() };
  }

  private fails(c: Record<string, Node | Node[] | string>, values: Node[], label: (iri: string) => string): [string, string][] {
    const out: [string, string][] = [];
    const count = new Set(values.map(v => (v.value !== undefined ? `${v.value}|${v.language || ''}` : keyOf(v)))).size;
    if (c.minCount !== undefined && count < int(c.minCount)) {
      const low = int(c.minCount);
      out.push(['minCount', low === 1 ? 'is required' : `needs at least ${low} values, has ${count}`]);
    }
    if (c.maxCount !== undefined && count > int(c.maxCount)) {
      const high = int(c.maxCount);
      out.push(['maxCount', high !== 1 ? `has ${count} values, at most ${high} allowed` : `has ${count} values, only one allowed`]);
    }
    for (const value of values) out.push(...this.valueFails(c, value, label));
    if (c.hasValue !== undefined && !values.some(v => keyOf(v) === keyOf(c.hasValue as Node)))
      out.push(['hasValue', `must include ${shown(c.hasValue as Node, label)}`]);
    return out;
  }

  private valueFails(c: Record<string, Node | Node[] | string>, value: Node, label: (iri: string) => string): [string, string][] {
    const out: [string, string][] = [], said = shown(value, label);
    const cls = c.class as Node | undefined;
    if (cls?.iri && (value.value !== undefined || !this.above(this.types(keyOf(value))).has(cls.iri)))
      out.push(['class', `${said} is not a ${label(cls.iri)}`]);
    const datatype = c.datatype as Node | undefined;
    if (datatype?.iri) {
      const have = value.value !== undefined ? (value.language ? RDF + 'langString' : value.datatype || XSD + 'string') : null;
      if (have !== datatype.iri || !wellFormed(value, datatype.iri)) out.push(['datatype', `${said} is not a ${local(datatype.iri)}`]);
    }
    const kind = c.nodeKind as Node | undefined;
    if (kind?.iri) {
      const name = kind.iri.slice(SH.length), isIri = value.iri !== undefined, isBlank = value.blank !== undefined, isLiteral = value.value !== undefined;
      const allowed: Record<string, boolean> = { IRI: isIri, BlankNode: isBlank, Literal: isLiteral, BlankNodeOrIRI: isIri || isBlank,
        BlankNodeOrLiteral: isBlank || isLiteral, IRIOrLiteral: isIri || isLiteral };
      if (allowed[name] === false) out.push(['nodeKind', `${said} is not ${KIND_WORDS[name] || name}`]);
    }
    if (c.in !== undefined && !(c.in as Node[]).some(v => keyOf(v) === keyOf(value)))
      out.push(['in', `${said} is not one of ${(c.in as Node[]).map(v => shown(v, label)).join(', ')}`]);
    const words = value.blank === undefined ? text(value) : null;
    if (c.pattern !== undefined && words !== null) {
      try {
        if (!new RegExp(text(c.pattern as Node), String(c.flags || '').includes('i') ? 'iu' : 'u').test(words))
          out.push(['pattern', `${said} does not match ${text(c.pattern as Node)}`]);
      } catch { /* a pattern this browser cannot read is not checked */ }
    }
    if (c.minLength !== undefined && words !== null && [...words].length < int(c.minLength))
      out.push(['minLength', `${said} is shorter than ${int(c.minLength)} characters`]);
    if (c.maxLength !== undefined && words !== null && [...words].length > int(c.maxLength))
      out.push(['maxLength', `${said} is longer than ${int(c.maxLength)} characters`]);
    const bounds: [string, (v: number, b: number) => boolean, string][] = [['minInclusive', (v, b) => v >= b, 'at least'],
      ['maxInclusive', (v, b) => v <= b, 'at most'], ['minExclusive', (v, b) => v > b, 'more than'], ['maxExclusive', (v, b) => v < b, 'less than']];
    for (const [name, test, phrase] of bounds) {
      if (c[name] === undefined) continue;
      const bound = number(c[name] as Node), have = number(value);
      if (bound !== null && (have === null || !test(have, bound))) out.push([name, `${said} is not ${phrase} ${text(c[name] as Node)}`]);
    }
    return out;
  }
}

const KIND_WORDS: Record<string, string> = { IRI: 'a link', BlankNode: 'a nested description', Literal: 'a value',
  BlankNodeOrIRI: 'a link or a nested description', BlankNodeOrLiteral: 'a value or a nested description', IRIOrLiteral: 'a link or a value' };

function shown(node: Node, label: (iri: string) => string): string {
  if (node.iri !== undefined) return label(node.iri);
  if (node.value !== undefined) return `"${node.value}"`;
  return 'a nested description';
}

function wellFormed(value: Node, datatype: string): boolean {
  if (value.value === undefined) return false;
  const t = value.value;
  if (NUMERIC.has(datatype)) return number(value) !== null && (![XSD + 'integer', XSD + 'int', XSD + 'long'].includes(datatype) || /^[+-]?\d+$/.test(t));
  if (datatype === XSD + 'boolean') return ['true', 'false', '1', '0'].includes(t);
  if (datatype === XSD + 'date') return /^-?\d{4,}-\d{2}-\d{2}(Z|[+-]\d{2}:\d{2})?$/.test(t);
  if (datatype === XSD + 'dateTime') return /^-?\d{4,}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})?$/.test(t);
  return true;
}
