// Whether an item of data meets the ontology's rules, for a draft kept in this browser. The same core of SHACL as the
// server's check (src/prontoview/conform.py), in the same words, so a draft and a source on the server are judged alike:
// a test holds the two to the same answers. A shape applies to an item when it targets one of the item's classes, or a
// class above one of them, or is itself such a class. Each problem carries its shape's severity: a violation means the
// item does not meet the rules; a warning or a note is said but does not. Rules outside this core are named as not checked.

import type { Node, RuleStatement } from './rules';

const RDF = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#', RDFS = 'http://www.w3.org/2000/01/rdf-schema#';
const OWL = 'http://www.w3.org/2002/07/owl#', SH = 'http://www.w3.org/ns/shacl#', XSD = 'http://www.w3.org/2001/XMLSchema#';
const TYPE = RDF + 'type';
const CHECKED = ['minCount', 'maxCount', 'class', 'datatype', 'nodeKind', 'in', 'hasValue', 'pattern', 'minLength', 'maxLength',
  'minInclusive', 'maxInclusive', 'minExclusive', 'maxExclusive', 'lessThan', 'lessThanOrEquals', 'equals', 'disjoint',
  'node', 'and', 'or', 'not', 'xone', 'closed'];
const LISTS = ['in', 'and', 'or', 'xone'], MANY = ['node', 'not'];
const SEVERITIES: Record<string, string> = { [`${'http://www.w3.org/ns/shacl#'}Violation`]: 'Violation',
  [`${'http://www.w3.org/ns/shacl#'}Warning`]: 'Warning', [`${'http://www.w3.org/ns/shacl#'}Info`]: 'Info' };
const DEPTH = 8;
const NOT_RULES = new Set([TYPE, SH + 'targetClass', SH + 'property', SH + 'path', SH + 'name', SH + 'description', SH + 'message',
  SH + 'severity', SH + 'order', SH + 'group', SH + 'deactivated', SH + 'flags', RDFS + 'label', RDFS + 'comment', SH + 'targetNode',
  SH + 'targetSubjectsOf', SH + 'targetObjectsOf', SH + 'defaultValue', SH + 'ignoredProperties']);
const NUMERIC = new Set(['integer', 'decimal', 'double', 'float', 'int', 'long', 'short', 'byte', 'nonNegativeInteger', 'positiveInteger',
  'negativeInteger', 'nonPositiveInteger', 'unsignedInt', 'unsignedLong'].map(t => XSD + t));
export const FAILED: Record<string, string> = {
  minCount: 'missing or too few values', maxCount: 'too many values', class: 'links to the wrong kind of thing',
  datatype: 'the wrong kind of value', nodeKind: 'the wrong kind of value', in: 'a value that is not allowed', hasValue: 'lacks a value it must have',
  pattern: 'text of the wrong form', minLength: 'text too short', maxLength: 'text too long', minInclusive: 'a number out of range',
  maxInclusive: 'a number out of range', minExclusive: 'a number out of range', maxExclusive: 'a number out of range',
  lessThan: 'a value not below another', lessThanOrEquals: 'a value above another',
  equals: 'values that differ from another property', disjoint: 'values shared with another property',
  node: 'a value that does not meet another rule', and: 'a value that does not meet all of its rules',
  or: 'a value that meets none of the choices', not: 'a value that meets a rule it must not',
  xone: 'a value that does not meet exactly one choice', closed: 'a property the rules do not allow' };

export interface Problem { shape: string; path: string | null; constraint: string; severity: string; message: string }
export interface Conformance { iri: string; shapes: string[]; rules: number; conforms: boolean; problems: Problem[]; warnings: number;
  unchecked: string[] }
// What the check reads: the statements about a node, and those that point at it.
export interface Statements { about(key: string): RuleStatement[]; pointing(key: string): RuleStatement[]; all: RuleStatement[] }
type Constraints = Record<string, Node | Node[] | string>;
interface Property { path: string | null; inverse: boolean; constraints: Constraints; unchecked: string[]; severity: string; message: string | null }
interface Shape { iri: string; own: Constraints; unchecked: string[]; properties: Property[]; severity: string; ignored: string[]; off: boolean;
  message: string | null }

const keyOf = (n: Node) => (n.iri !== undefined ? n.iri : n.blank !== undefined ? n.blank : n.value ?? '');
const local = (iri: string) => { for (const m of ['#', '/', ':']) { const c = iri.lastIndexOf(m); if (c > 0 && c < iri.length - 1) return iri.slice(c + 1); } return iri; };
const text = (n: Node) => (n.blank !== undefined ? n.blank : n.iri ?? n.value ?? '');
const int = (n: unknown) => { const v = parseInt(text(n as Node), 10); return Number.isNaN(v) ? 0 : v; };
const number = (n: Node) => (n.value === undefined || n.value.trim() === '' ? null : Number.isNaN(Number(n.value)) ? null : Number(n.value));

export class Checker {
  private supers = new Map<string, Set<string>>();
  private byClass = new Map<string, Shape[]>();
  private read = new Map<string, { property?: Property; shape?: Shape }>();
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
      if (st.p.startsWith(SH) && CHECKED.includes(name)) {
        if (LISTS.includes(name)) found[name] = this.list(st.o);
        else if (MANY.includes(name)) found[name] = [...((found[name] as Node[] | undefined) || []), st.o];
        else found[name] = st.o;
      }
      else if (st.p.startsWith(SH) && !other.includes(name)) other.push(name);
    }
    return [found, other];
  }
  private severity(key: string): string { const s = this.one(key, SH + 'severity'); return (s?.iri && SEVERITIES[s.iri]) || 'Violation'; }
  private property(key: string): Property {
    let path = this.one(key, SH + 'path'), inverse = false;
    if (path && path.iri === undefined) {
      const inner = this.one(keyOf(path), SH + 'inversePath');
      if (inner?.iri) { path = inner; inverse = true; } else path = undefined;
    }
    const [constraints, unknown] = this.constraints(key);
    const message = this.one(key, SH + 'message');
    return { path: path?.iri ?? null, inverse, constraints, unchecked: path ? unknown : ['path', ...unknown], severity: this.severity(key),
             message: message?.value !== undefined ? message.value : null };
  }
  // Any shape, named or nested, read once: a property shape when it has a path, else a node shape.
  private any(node: Node): { property?: Property; shape?: Shape } {
    const key = keyOf(node);
    if (!this.read.has(key)) this.read.set(key, this.one(key, SH + 'path') ? { property: this.property(key) } : { shape: this.shape(key) });
    return this.read.get(key)!;
  }
  private shape(iri: string): Shape {
    const [own, other] = this.constraints(iri);
    const properties: Property[] = this.objects(iri, SH + 'property').map(prop => this.property(keyOf(prop)));
    const off = this.one(iri, SH + 'deactivated'), message = this.one(iri, SH + 'message');
    const ignored = this.list(this.one(iri, SH + 'ignoredProperties')).filter(n => n.iri).map(n => n.iri!);
    return { iri, own, unchecked: other, properties, severity: this.severity(iri), ignored, off: off?.value === 'true' || off?.value === '1',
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
    const focus: Node = { iri };
    let rules = 0;
    for (const shape of shapes) {
      shape.unchecked.forEach(u => unchecked.add(u));
      if (Object.keys(shape.own).length) {
        rules++;
        for (const [constraint, words] of this.fails(shape.own, [focus], focus, label, 0, shape))
          problems.push({ shape: shape.iri, path: null, constraint, severity: shape.severity, message: shape.message || words });
      }
      for (const prop of shape.properties) {
        prop.unchecked.forEach(u => unchecked.add(u));
        if (!prop.path) continue;
        rules++;
        for (const [constraint, words] of this.fails(prop.constraints, this.values(focus, prop), focus, label, 0))
          problems.push({ shape: shape.iri, path: prop.path, constraint, severity: prop.severity,
                          message: prop.message || `${label(prop.path)}: ${words}` });
      }
    }
    const violations = problems.filter(p => p.severity === 'Violation').length;
    return { iri, shapes: shapes.map(s => s.iri), rules, conforms: !violations, problems, warnings: problems.length - violations,
             unchecked: [...unchecked].sort() };
  }

  private values(focus: Node, prop: Property): Node[] {
    const key = keyOf(focus);
    return prop.inverse ? this.store.pointing(key).filter(st => st.p === prop.path).map(st => st.s) : this.objects(key, prop.path!);
  }

  // Whether a focus meets a shape, named or nested, whatever the shape's severity.
  private meets(node: Node, focus: Node, depth: number): boolean {
    if (depth > DEPTH) return true;
    const read = this.any(node), quiet = (iri: string) => local(iri);
    if (read.property) {
      const prop = read.property;
      return !prop.path || !this.fails(prop.constraints, this.values(focus, prop), focus, quiet, depth + 1).length;
    }
    const shape = read.shape!;
    if (this.fails(shape.own, [focus], focus, quiet, depth + 1, shape).length) return false;
    return shape.properties.every(p => !p.path || !this.fails(p.constraints, this.values(focus, p), focus, quiet, depth + 1).length);
  }
  private name(node: Node, label: (iri: string) => string): string { return node.iri !== undefined ? label(node.iri) : 'a nested rule'; }

  private fails(c: Constraints, values: Node[], focus: Node, label: (iri: string) => string, depth: number, shape?: Shape): [string, string][] {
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
    for (const value of values) out.push(...this.valueFails(c, value, label, depth));
    if (c.hasValue !== undefined && !values.some(v => keyOf(v) === keyOf(c.hasValue as Node)))
      out.push(['hasValue', `must include ${shown(c.hasValue as Node, label)}`]);
    for (const name of ['equals', 'disjoint', 'lessThan', 'lessThanOrEquals']) {
      const other = c[name] as Node | undefined;
      if (!other?.iri) continue;
      const theirs = this.objects(keyOf(focus), other.iri), called = label(other.iri);
      if (name === 'equals') {
        const mine = new Set(values.map(keyOf)), yours = new Set(theirs.map(keyOf));
        if (mine.size !== yours.size || [...mine].some(k => !yours.has(k))) out.push(['equals', `does not have the same values as ${called}`]);
      }
      if (name === 'disjoint')
        for (const v of values) if (theirs.some(w => keyOf(w) === keyOf(v))) out.push(['disjoint', `${shown(v, label)} is also a value of ${called}`]);
      if (name === 'lessThan' || name === 'lessThanOrEquals')
        for (const v of values) for (const w of theirs)
          if (!below(v, w, name === 'lessThanOrEquals'))
            out.push([name, `${shown(v, label)} is not ${name === 'lessThan' ? 'less than' : 'at most'} ${shown(w, label)}, the ${called}`]);
    }
    const closed = c.closed as Node | undefined;
    if (shape && closed && (closed.value === 'true' || closed.value === '1')) {
      const allowed = new Set([...shape.properties.filter(p => p.path && !p.inverse).map(p => p.path!), ...shape.ignored]), seen = new Set<string>();
      for (const st of this.store.about(keyOf(focus)))
        if (!allowed.has(st.p) && !seen.has(st.p)) { seen.add(st.p); out.push(['closed', `${label(st.p)} is not allowed by the rules`]); }
    }
    return out;
  }

  private valueFails(c: Constraints, value: Node, label: (iri: string) => string, depth = 0): [string, string][] {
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
      const name = kind.iri.slice(SH.length), isBlank = value.blank !== undefined || !!value.iri?.startsWith('_:'), isIri = value.iri !== undefined && !isBlank, isLiteral = value.value !== undefined;
      const allowed: Record<string, boolean> = { IRI: isIri, BlankNode: isBlank, Literal: isLiteral, BlankNodeOrIRI: isIri || isBlank,
        BlankNodeOrLiteral: isBlank || isLiteral, IRIOrLiteral: isIri || isLiteral };
      if (allowed[name] === false) out.push(['nodeKind', `${said} is not ${KIND_WORDS[name] || name}`]);
    }
    if (c.in !== undefined && !(c.in as Node[]).some(v => keyOf(v) === keyOf(value)))
      out.push(['in', `${said} is not one of ${(c.in as Node[]).map(v => shown(v, label)).join(', ')}`]);
    const words = value.blank === undefined && !value.iri?.startsWith('_:') ? text(value) : null;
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
    for (const node of (c.node as Node[] | undefined) || [])
      if (!this.meets(node, value, depth)) out.push(['node', `${said} does not meet ${this.name(node, label)}`]);
    if (c.and !== undefined && !(c.and as Node[]).every(n => this.meets(n, value, depth))) out.push(['and', `${said} does not meet all of its rules`]);
    if (c.or !== undefined && !(c.or as Node[]).some(n => this.meets(n, value, depth))) out.push(['or', `${said} meets none of the choices`]);
    for (const node of (c.not as Node[] | undefined) || [])
      if (this.meets(node, value, depth)) out.push(['not', `${said} meets ${this.name(node, label)}, which it must not`]);
    if (c.xone !== undefined) {
      const met = (c.xone as Node[]).filter(n => this.meets(n, value, depth)).length;
      if (met !== 1) out.push(['xone', `${said} meets ${met} of the choices, not exactly one`]);
    }
    return out;
  }
}

// Whether v is less than w (or equal, when allowed). Numbers compare as numbers; other values of one datatype as text,
// which orders dates and times written in the same form; anything else cannot be compared, which fails.
function below(v: Node, w: Node, equal: boolean): boolean {
  if (v.value === undefined || w.value === undefined) return false;
  let a: number | string | null = number(v), b: number | string | null = number(w);
  if (a === null || b === null) {
    const kind = (n: Node) => (n.language ? RDF + 'langString' : n.datatype || XSD + 'string');
    if (kind(v) !== kind(w)) return false;
    a = v.value; b = w.value;
  }
  return equal ? a <= b : a < b;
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
