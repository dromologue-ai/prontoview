// SHACL rules in plain words. A shape is read from its statements, as the server or a draft gives them, and each of its
// constraints becomes a short phrase: "Owner: is required; is a Person". Nested shapes (sh:or, sh:and, sh:not, sh:xone,
// sh:qualifiedValueShape) become nested lists. Every name in a phrase is a separate part, so the page can make it a link
// to the term; no part is ever put on the page as markup.

import { short } from './dom';

export interface Node { iri?: string; blank?: string; value?: string; language?: string | null; datatype?: string | null }
/** A statement; `g` is the named graph it is in, where its file has them. */
export interface RuleStatement { s: Node; p: string; o: Node; g?: Node }
export interface Rules { shapes: string[]; statements: RuleStatement[]; labels: Record<string, string>; complete: boolean }

export type Words = (string | { iri: string; label: string })[];
export interface RuleView { key: string; iri?: string; path: Words; words: Words[]; message?: string; warning?: string; nested: RuleView[];
                            sparql?: string }
export interface ShapeView { iri: string; title: string; targets: Words[]; notes: string[]; rules: RuleView[]; closed: boolean; off: boolean;
                             statements: RuleStatement[] }

export const SH = 'http://www.w3.org/ns/shacl#';
const RDF = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#', RDFS = 'http://www.w3.org/2000/01/rdf-schema#';
const XSD = 'http://www.w3.org/2001/XMLSchema#', OWL = 'http://www.w3.org/2002/07/owl#';
const DATATYPES: Record<string, string> = {
  string: 'is text', langString: 'is text in a language', normalizedString: 'is text', token: 'is text',
  integer: 'is a whole number', int: 'is a whole number', long: 'is a whole number', nonNegativeInteger: 'is a whole number, zero or more',
  positiveInteger: 'is a whole number above zero', decimal: 'is a number', double: 'is a number', float: 'is a number',
  boolean: 'is yes or no', date: 'is a date', dateTime: 'is a date and time', dateTimeStamp: 'is a date and time', time: 'is a time of day',
  gYear: 'is a year', anyURI: 'is a web address', duration: 'is a length of time',
};
const KINDS: Record<string, string> = {
  IRI: 'is a link to a named thing', Literal: 'is a value, not a link', BlankNode: 'is an unnamed node',
  BlankNodeOrIRI: 'is a thing, not a value', BlankNodeOrLiteral: 'is not a named thing', IRIOrLiteral: 'is a named thing or a value',
};
const COMPARE: Record<string, string> = { minInclusive: 'is at least', minExclusive: 'is more than', maxInclusive: 'is at most',
                                          maxExclusive: 'is less than' };
const PAIRS: Record<string, string> = { equals: 'equals the value of', disjoint: 'never shares a value with', lessThan: 'is less than',
                                        lessThanOrEquals: 'is at most' };
// The statements a rule's own constraints are not: they describe the shape or are read elsewhere.
const ABOUT = new Set([RDF + 'type', SH + 'path', SH + 'name', SH + 'description', SH + 'message', SH + 'severity', SH + 'order', SH + 'group',
  SH + 'property', SH + 'targetClass', SH + 'targetNode', SH + 'targetSubjectsOf', SH + 'targetObjectsOf', SH + 'deactivated', SH + 'closed',
  SH + 'ignoredProperties', SH + 'qualifiedMinCount', SH + 'qualifiedMaxCount', SH + 'qualifiedValueShapesDisjoint', SH + 'defaultValue',
  RDFS + 'label', RDFS + 'comment', SH + 'minCount', SH + 'maxCount', SH + 'flags', SH + 'prefixes', SH + 'declare']);

// The order constraints are said in, whatever order the source gives them: what a value is, then its limits, then the
// shapes it must or must not match. A constraint the reader has no words for comes last, by its name.
const ORDER = ['datatype', 'nodeKind', 'class', 'in', 'hasValue', 'languageIn', 'uniqueLang', 'minLength', 'maxLength', 'pattern',
  'minInclusive', 'minExclusive', 'maxInclusive', 'maxExclusive', 'equals', 'disjoint', 'lessThan', 'lessThanOrEquals', 'node', 'not', 'or',
  'and', 'xone', 'qualifiedValueShape', 'sparql'];
const key = (n: Node) => n.iri ?? n.blank ?? `"${n.value}"`;

export class RuleReader {
  private about = new Map<string, RuleStatement[]>();
  constructor(private rules: Rules) {
    for (const st of rules.statements) {
      const k = key(st.s);
      if (!this.about.has(k)) this.about.set(k, []);
      this.about.get(k)!.push(st);
    }
  }

  shapes(): ShapeView[] { return this.rules.shapes.map(iri => this.shape({ iri })); }

  private all(n: Node, p: string): Node[] { return (this.about.get(key(n)) || []).filter(st => st.p === p).map(st => st.o); }
  private one(n: Node, p: string): Node | undefined { return this.all(n, p)[0]; }
  private text(n: Node, p: string): string | undefined {
    const found = this.all(n, p).filter(o => o.value !== undefined);
    return (found.find(o => !o.language || o.language.startsWith('en')) || found[0])?.value;
  }
  private name(iri: string): { iri: string; label: string } { return { iri, label: this.rules.labels[iri] || short(iri) }; }
  private value(n: Node): string | { iri: string; label: string } {
    return n.iri ? this.name(n.iri) : n.value !== undefined ? `“${n.value}”` : 'an unnamed node';
  }
  private list(n: Node | undefined): Node[] {
    const out: Node[] = [];
    for (let at = n, guard = 0; at && at.iri !== RDF + 'nil' && guard < 500; at = this.one(at, RDF + 'rest'), guard++) {
      const first = this.one(at, RDF + 'first');
      if (first) out.push(first);
    }
    return out;
  }

  private shape(n: Node): ShapeView {
    const self = this.about.get(key(n)) || [];
    const types = this.all(n, RDF + 'type').map(t => t.iri);
    const targets: Words[] = [];
    for (const c of this.all(n, SH + 'targetClass')) if (c.iri) targets.push(['every ', this.name(c.iri)]);
    if (types.includes(RDFS + 'Class') || types.includes(OWL + 'Class')) targets.push(['every ', this.name(n.iri!)]);
    for (const t of this.all(n, SH + 'targetNode')) targets.push([this.value(t)]);
    for (const p of this.all(n, SH + 'targetSubjectsOf')) if (p.iri) targets.push(['everything that has ', this.name(p.iri)]);
    for (const p of this.all(n, SH + 'targetObjectsOf')) if (p.iri) targets.push(['everything that is the ', this.name(p.iri), ' of something']);
    const notes = [this.text(n, SH + 'description') || this.text(n, RDFS + 'comment')].filter((x): x is string => !!x);
    const rules: RuleView[] = [];
    const own = this.constraints(n, 'v');
    // Rules on the thing itself rather than on one of its properties: "Each one meets at least one of these".
    if (own.words.length === 0 && own.nested.length === 1 && !own.message)
      rules.push({ ...own.nested[0], key: 'v', path: ['Each one ', ...own.nested[0].path] });
    else if (own.words.length || own.nested.length) rules.push({ ...own, path: ['Each one'] });
    const properties = this.all(n, SH + 'property').map(p => ({ p, order: Number(this.text(p, SH + 'order') ?? 1e9) }));
    properties.sort((a, b) => a.order - b.order);
    properties.forEach(({ p }, i) => rules.push(this.property(p, `p${i}`)));
    return { iri: n.iri || '', title: this.text(n, SH + 'name') || this.text(n, RDFS + 'label') || this.rules.labels[n.iri || ''] || short(n.iri || 'shape'),
             targets, notes, rules, closed: this.text(n, SH + 'closed') === 'true', off: this.text(n, SH + 'deactivated') === 'true',
             statements: self };
  }

  private property(p: Node, k: string): RuleView {
    const view = this.constraints(p, k);
    const name = this.text(p, SH + 'name');
    const path = this.path(this.one(p, SH + 'path'));
    return { ...view, iri: p.iri, path: name ? [name] : path };
  }

  path(n: Node | undefined): Words {
    if (!n) return ['the value'];
    if (n.iri) return [this.name(n.iri)];
    const inverse = this.one(n, SH + 'inversePath');
    if (inverse) return ['the things whose ', ...this.path(inverse), ' it is'];
    const alternative = this.one(n, SH + 'alternativePath');
    if (alternative) return this.join(this.list(alternative).map(x => this.path(x)), ' or ');
    for (const [p, words] of [['zeroOrMorePath', ' (any number of steps)'], ['oneOrMorePath', ' (one or more steps)'], ['zeroOrOnePath', ' (optional step)']]) {
      const inner = this.one(n, SH + p);
      if (inner) return [...this.path(inner), words];
    }
    const steps = this.list(n);
    return steps.length ? this.join(steps.map(x => this.path(x)), ', then ') : ['a path'];
  }
  private join(parts: Words[], by: string): Words { return parts.flatMap((part, i) => (i ? [by, ...part] : part)); }

  // Every constraint on a node, as phrases, with the nested shapes of sh:or, sh:and, sh:xone, sh:not and qualified shapes.
  private constraints(n: Node, k: string): Omit<RuleView, 'path'> {
    const words: Words[] = [], nested: RuleView[] = [];
    const count = (p: string) => { const v = this.text(n, SH + p); return v === undefined ? undefined : Number(v); };
    const min = count('minCount'), max = count('maxCount');
    if (min !== undefined && max !== undefined && min === max) words.push([min === 1 ? 'is required, exactly one value' : `has exactly ${min} values`]);
    else {
      if (min !== undefined && min > 0) words.push([min === 1 ? 'is required' : `has at least ${min} values`]);
      if (max === 0) words.push(['must not be given']);
      else if (max !== undefined) words.push([max === 1 ? 'has at most one value' : `has at most ${max} values`]);
    }
    const rank = (p: string) => { const at = ORDER.indexOf(p.slice(SH.length)); return at < 0 ? ORDER.length : at; };
    const own = (this.about.get(key(n)) || []).filter(st => st.p.startsWith(SH) && !ABOUT.has(st.p));
    own.sort((a, b) => rank(a.p) - rank(b.p) || a.p.localeCompare(b.p));
    for (const st of own) {
      const local = st.p.slice(SH.length), o = st.o;
      if (local === 'datatype' && o.iri) words.push([o.iri.startsWith(XSD) && DATATYPES[o.iri.slice(XSD.length)] || `is of type ${short(o.iri)}`]);
      else if (local === 'class' && o.iri) words.push(['is a ', this.name(o.iri)]);
      else if (local === 'nodeKind' && o.iri) words.push([KINDS[short(o.iri)] || `is of kind ${short(o.iri)}`]);
      else if (local === 'in') words.push(['is one of ', ...this.join(this.list(o).map(x => [this.value(x)]), ', ')]);
      else if (local === 'hasValue') words.push(['includes ', this.value(o)]);
      else if (local === 'pattern') {
        const flags = this.text(n, SH + 'flags');
        words.push([`matches the pattern ${o.value}${flags ? ` (${flags})` : ''}`]);
      } else if (local === 'minLength') words.push([`is at least ${o.value} characters long`]);
      else if (local === 'maxLength') words.push([`is at most ${o.value} characters long`]);
      else if (COMPARE[local]) words.push([`${COMPARE[local]} ${o.value ?? ''}`]);
      else if (PAIRS[local] && o.iri) words.push([`${PAIRS[local]} `, this.name(o.iri)]);
      else if (local === 'uniqueLang' && o.value === 'true') words.push(['has at most one value in each language']);
      else if (local === 'languageIn') words.push(['is in ', ...this.join(this.list(o).map(x => [x.value || '']), ', ')]);
      else if (local === 'node') {
        if (o.iri) words.push(['matches the shape ', this.name(o.iri)]);
        else nested.push(this.inner(o, `${k}n`, 'matches all of these'));
      } else if (local === 'not') nested.push(this.inner(o, `${k}x`, 'does not match this'));
      else if (local === 'or' || local === 'and' || local === 'xone') {
        const heading = { or: 'meets at least one of these', and: 'meets all of these', xone: 'meets exactly one of these' }[local];
        const items = this.list(o).map((x, i) => this.inner(x, `${k}${local}${i}`));
        nested.push({ key: `${k}${local}`, path: [heading], words: [], nested: items });
      } else if (local === 'qualifiedValueShape') {
        const qmin = count('qualifiedMinCount'), qmax = count('qualifiedMaxCount');
        const how = [qmin !== undefined ? `at least ${qmin}` : '', qmax !== undefined ? `at most ${qmax}` : ''].filter(Boolean).join(' and ');
        nested.push(this.inner(o, `${k}q`, `${how || 'some'} of its values meet this`));
      } else if (local === 'sparql') {
        const query = this.one(o, SH + 'select') || this.one(o, SH + 'ask');
        const message = this.text(o, SH + 'message');
        nested.push({ key: `${k}s${nested.length}`, path: ['passes a query check'], words: [], nested: [], message, sparql: query?.value });
      } else words.push([`${local}: `, this.value(o)]);
    }
    if (this.text(n, SH + 'closed') === 'true') words.push(['allows no properties other than those listed']);
    const severity = this.one(n, SH + 'severity')?.iri;
    const warning = severity && severity !== SH + 'Violation' ? (severity === SH + 'Warning' ? 'a warning only' : 'for information only') : undefined;
    return { key: k, iri: n.iri, words, nested, message: this.text(n, SH + 'message') || this.text(n, SH + 'description'), warning };
  }

  // A nested shape: one with a path is a rule about that path; one without is a rule about the value itself.
  private inner(n: Node, k: string, heading?: string): RuleView {
    if (n.iri && !(this.about.get(key(n)) || []).length) return { key: k, path: ['matches the shape ', this.name(n.iri)], words: [], nested: [] };
    if (this.one(n, SH + 'path')) {
      const rule = this.property(n, k);
      return heading ? { key: `${k}h`, path: [heading], words: [], nested: [rule] } : rule;
    }
    const own = this.constraints(n, k);
    // A nested shape may set rules on properties of its own.
    own.nested.push(...this.all(n, SH + 'property').map((p, i) => this.property(p, `${k}p${i}`)));
    if (!heading && own.words.length === 0 && own.nested.length === 1) return own.nested[0];
    return { ...own, path: heading ? [heading] : [] };
  }
}

// A rule as one line of text, for the text twin and for tests.
export function sentence(rule: RuleView): string {
  const say = (words: Words) => words.map(w => (typeof w === 'string' ? w : w.label)).join('');
  const own = [say(rule.path), rule.words.map(say).join('; ')].filter(Boolean).join(': ');
  return rule.nested.length ? `${own} (${rule.nested.map(sentence).join('; ')})` : own;
}
