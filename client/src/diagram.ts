// The VOWL and UML visualisations of a perspective (change 059): the same graph of nodes and edges, drawn either in the
// notation of VOWL 2 or as a UML class diagram after the profile for OWL of the OMG Ontology Definition Metamodel (ODM),
// with a text twin that says everything the picture shows, for the keyboard and for screen readers.

import type { Diagram, DiagramEdge, DiagramNode, Element } from './api';
import { el, clear } from './dom';
import { ELEMENT_WORDS } from './ring';

export type Notation = 'vowl' | 'uml';
const SVG = 'http://www.w3.org/2000/svg';
const FONT = '12px system-ui, sans-serif';
const STEP = 16;               // how far Alt and an arrow key move a shape, in screen pixels
const GAP = 14;                // the least space kept between two shapes or labels
const MAX_TEXT = 150;          // the widest a name is drawn; the full name stays in the title and the text twin

/** What each kind of line says, in the picture and in words. */
export const EDGE_WORDS: Record<DiagramEdge['kind'], string> = {
  property: 'link', subclass: 'Subclass of', disjoint: 'Disjoint with', set: 'member of the set', broader: 'broader',
  top: 'top concept of', member: 'member of', 'in-concept': 'in concept', related: 'related to', targets: 'targets',
  constraint: 'must have', parent: 'under',
};
const OPERATOR_SIGN = { union: '\u222A', intersection: '\u2229', complement: '\u00AC' } as const;
const QUANTIFIER = { some: 'some (\u2203)', all: 'only (\u2200)' } as const;
// The ODM stereotype of each kind of node and line (OMG ODM 1.1, the UML profile for OWL and RDFS). Concepts, schemes and
// shapes are not OWL; they take the names SKOS and SHACL give them.
const STEREOTYPE: Partial<Record<Element | 'union' | 'intersection' | 'complement', string>> = {
  class: 'owlClass', 'rdfs-class': 'rdfsClass', external: 'owlClass', thing: 'owlClass', deprecated: 'owlClass',
  datatype: 'rdfsDatatype', literal: 'rdfsLiteral', concept: 'skosConcept', scheme: 'skosConceptScheme', shape: 'nodeShape',
  union: 'unionClass', intersection: 'intersectionClass', complement: 'complementClass',
};
const EDGE_STEREOTYPE: Partial<Record<DiagramEdge['kind'], string>> = {
  disjoint: 'disjointWith', broader: 'broader', top: 'topConceptOf', member: 'member', 'in-concept': 'subject', related: 'related',
  targets: 'targetClass', parent: 'hierarchy',
};

interface Body { id: string; x: number; y: number; vx: number; vy: number; w: number; h: number; round: boolean; pinned: boolean;
                 node?: DiagramNode; edge?: DiagramEdge; lines: string[]; attributes?: string[] }

let measurer: CanvasRenderingContext2D | null = null;
function width(text: string, font = FONT): number {
  measurer ??= document.createElement('canvas').getContext('2d');
  if (!measurer) return text.length * 7;
  measurer.font = font;
  return measurer.measureText(text).width;
}
/** A name cut to fit, with an ellipsis; the full name stays in the title and the text twin. */
function fit(text: string, most = MAX_TEXT, font = FONT): string {
  if (width(text, font) <= most) return text;
  let cut = text;
  while (cut.length > 1 && width(cut + '\u2026', font) > most) cut = cut.slice(0, -1);
  return cut + '\u2026';
}
const named = (label: string | null, fallback = 'unnamed') => label || fallback;

/** The words for a node: its name, what it is, and the names it is the same as. */
export function nodeWords(node: DiagramNode): string {
  const kind = node.operator ? `${node.operator} of classes` : node.element ? ELEMENT_WORDS[node.element as Element] ?? node.element : 'term';
  const same = node.equivalent?.length ? `, the same as ${node.equivalent.map(q => named(q.label)).join(', ')}` : '';
  return `${named(node.label)}, ${kind}${node.copy ? ' (drawn again for this link)' : ''}${same}${node.focus ? ', in focus' : ''}`;
}

/** The words for a line, from one end to the other, with its characteristics, inverse, quantifier and cardinality. */
export function edgeWords(edge: DiagramEdge, nodes: Map<string, DiagramNode>): string {
  const from = named(nodes.get(edge.from)?.label ?? null), to = named(nodes.get(edge.to)?.label ?? null);
  if (edge.kind === 'set') return `${to} is a member of the ${edge.operator ?? 'set'} ${from}`;
  if (edge.kind === 'disjoint') return `${from} is disjoint with ${to}: nothing is both`;
  if (edge.kind === 'subclass') return `${from} is a subclass of ${to}`;
  const name = edge.kind === 'property' || edge.kind === 'constraint' ? named(edge.label, EDGE_WORDS[edge.kind])
    : edge.label ?? EDGE_WORDS[edge.kind];
  const extra = [
    edge.element && edge.kind === 'property' ? ELEMENT_WORDS[edge.element] : '',
    ...(edge.characteristics ?? []),
    edge.quantifier ? QUANTIFIER[edge.quantifier] : '',
    edge.cardinality ? `${edge.cardinality} ${edge.cardinality === '1' ? 'value' : 'values'}` : '',
  ].filter(Boolean);
  const inverse = edge.inverse ? `; back from ${to} to ${from} as ${named(edge.inverse.label)}${edge.inverse.cardinality ? `, ${edge.inverse.cardinality}` : ''}` : '';
  return `${from} ${name} ${to}${extra.length ? ` (${extra.join(', ')})` : ''}${inverse}`;
}

export interface DiagramOptions {
  activate: (iri: string) => void;
  colourOf?: (iri: string) => string | undefined;
  /** The person's own marks on a term in words, said after it in the text twin, so a colour is never the only sign. */
  wordsOf?: (iri: string) => string;
  /** Shapes the person moved, by id, as fractions of the width and height of the picture as first laid out. */
  saved?: Record<string, [number, number]>;
  moved?: (id: string, x: number, y: number) => void;
}

export class DiagramView {
  private svg: SVGSVGElement;
  private bodies: Body[] = [];
  private view = { x: 0, y: 0, w: 800, h: 560 };

  constructor(private host: HTMLElement, private twin: HTMLElement) {
    this.svg = document.createElementNS(SVG, 'svg');
    this.svg.setAttribute('class', 'diagram-svg');
    this.svg.setAttribute('role', 'group');
    host.append(this.svg);
    this.wirePanZoom();
  }

  /** Draw a perspective's graph in a notation, and write its text twin. */
  show(diagram: Diagram, notation: Notation, options: DiagramOptions) {
    const nodes = new Map(diagram.nodes.map(n => [n.id, n]));
    this.svg.setAttribute('aria-label', `${diagram.perspective} drawn ${notation === 'vowl' ? 'in VOWL' : 'in UML'}`);
    this.host.dataset.notation = notation;
    this.bodies = this.measure(diagram, notation, nodes);
    this.layout(diagram, notation, options.saved ?? {});
    this.paint(diagram, notation, nodes, options);
    this.writeTwin(diagram, notation, nodes, options);
  }

  // The size of every shape: a VOWL class is a circle round its name; a UML class is a box with its stereotype, its name
  // and its attributes. A line's label is a body of its own, so the layout keeps it clear of everything else, as WebVOWL does.
  private measure(diagram: Diagram, notation: Notation, nodes: Map<string, DiagramNode>): Body[] {
    const bodies: Body[] = [];
    const attributes = new Map<string, string[]>();
    const asAttribute = (e: DiagramEdge) => notation === 'uml' && (e.kind === 'property' || e.kind === 'constraint')
      && ['datatype', 'literal'].includes(String(nodes.get(e.to)?.element));
    for (const e of diagram.edges) if (asAttribute(e)) {
      const type = nodes.get(e.to)?.label ?? 'Literal';
      (attributes.get(e.from) ?? attributes.set(e.from, []).get(e.from)!)
        .push(`${named(e.label)} : ${type}${e.cardinality ? ` [${e.cardinality}]` : ''}`);
    }
    for (const node of diagram.nodes) {
      if (notation === 'uml' && node.copy && ['datatype', 'literal'].includes(String(node.element))) continue;
      const name = fit(named(node.label));
      const lines = [name];
      if (node.operator && notation === 'vowl') lines.unshift(OPERATOR_SIGN[node.operator]);
      if (node.equivalent?.length) lines.push(fit(`[${node.equivalent.map(q => named(q.label)).join(', ')}]`));
      if (notation === 'vowl') {
        const across = Math.max(...lines.map(l => width(l)));
        const round = !['datatype', 'literal', 'shape', 'scheme'].includes(String(node.element));
        const r = round ? Math.max(30, Math.min(MAX_TEXT / 2 + 10, across / 2 + 12)) * (node.focus ? 1.15 : 1) : 0;
        bodies.push(body(node.id, round ? r * 2 : across + 20, round ? r * 2 : 16 * lines.length + 12, round, lines, { node }));
      } else {
        const stereo = `\u00AB${STEREOTYPE[(node.operator ?? node.element ?? 'class') as Element] ?? 'owlClass'}\u00BB`;
        const own = attributes.get(node.id) ?? [];
        const head = [stereo, name, ...(node.equivalent?.length ? [fit(`{equivalentClass ${node.equivalent.map(q => named(q.label)).join(', ')}}`)] : [])];
        const across = Math.max(80, ...head.map(l => width(l) * 1.12), ...own.map(l => width(fit(l, 220), '11px ui-monospace, monospace'))) + 20;
        bodies.push(body(node.id, across, 16 * head.length + 10 + (own.length ? 16 * own.length + 8 : 8), false, head,
                         { node, attributes: own.map(l => fit(l, 220)) }));
      }
    }
    const present = new Set(bodies.map(b => b.id));
    for (const edge of diagram.edges) {
      if (!present.has(edge.from) || !present.has(edge.to)) continue;
      const lines = this.edgeLines(edge, notation);
      if (!lines.length) continue;
      const across = Math.max(...lines.map(l => width(l)));
      bodies.push(body(`edge:${edge.id}`, across + 12, 14 * lines.length + 6, false, lines, { edge }));
    }
    return bodies;
  }

  // The words a line's label shows: VOWL's names its link, with characteristics, inverse and quantifier; UML's names the
  // stereotype of a dependency, or the association's name, with the role and multiplicity drawn at its ends.
  private edgeLines(edge: DiagramEdge, notation: Notation): string[] {
    if (edge.kind === 'set') return [];
    if (notation === 'uml') {
      if (edge.kind === 'subclass') return [];
      const stereo = EDGE_STEREOTYPE[edge.kind];
      if (stereo) return [`\u00AB${stereo}\u00BB${edge.label && edge.kind === 'parent' ? ` ${fit(edge.label, 120)}` : ''}`];
      const lines = [fit(`+${named(edge.label)}${edge.cardinality ? ` [${edge.cardinality}]` : ''}`, 160)];
      if (edge.inverse) lines.push(fit(`\u2194 +${named(edge.inverse.label)}${edge.inverse.cardinality ? ` [${edge.inverse.cardinality}]` : ''}`, 160));
      const extra = [...(edge.characteristics ?? []), edge.quantifier ? QUANTIFIER[edge.quantifier] : ''].filter(Boolean);
      if (extra.length) lines.push(`{${extra.join(', ')}}`);
      return lines;
    }
    if (edge.kind === 'subclass' || edge.kind === 'disjoint') return [EDGE_WORDS[edge.kind]];
    if (edge.kind !== 'property' && edge.kind !== 'constraint') return [fit(edge.label ?? EDGE_WORDS[edge.kind], 140)];
    // The cardinality is written beside the link's name, inside its label, so it never lands on a shape.
    const lines = [fit(`${named(edge.label)}${edge.cardinality ? ` ${edge.cardinality}` : ''}`, 160)];
    if (edge.inverse) lines.push(fit(`${named(edge.inverse.label)}${edge.inverse.cardinality ? ` ${edge.inverse.cardinality}` : ''}`, 160));
    const extra = [...(edge.characteristics ?? []), edge.quantifier ? QUANTIFIER[edge.quantifier] : ''].filter(Boolean);
    if (extra.length) lines.push(`(${extra.join(', ')})`);
    return lines;
  }

  // A force layout: every body pushes every other away, each line pulls its two ends and its label together, a gentle pull
  // holds the whole near the middle, and UML's subclasses sink below their superclasses. It starts from the same places
  // every time, so the same graph is drawn the same way; then no two bodies are left overlapping.
  private layout(diagram: Diagram, notation: Notation, saved: Record<string, [number, number]>) {
    const bodies = this.bodies, byId = new Map(bodies.map(b => [b.id, b]));
    bodies.forEach((b, i) => {
      const angle = i * 2.399963, radius = 40 * Math.sqrt(i);
      b.x = Math.cos(angle) * radius; b.y = Math.sin(angle) * radius;
    });
    const springs: [Body, Body, number][] = [];
    const ranks: [Body, Body][] = [];
    for (const edge of diagram.edges) {
      const a = byId.get(edge.from), b = byId.get(edge.to), label = byId.get(`edge:${edge.id}`);
      if (!a || !b) continue;
      const length = (a.w + b.w) / 2 + 90;
      if (label) {
        // Place the label between its ends to begin with, and tie it to both.
        if (!label.pinned) { label.x = (a.x + b.x) / 2 + (a === b ? 0 : 1); label.y = (a.y + b.y) / 2 - (a === b ? a.h : 0); }
        springs.push([a, label, length / 2], [label, b, length / 2]);
      } else springs.push([a, b, length]);
      if (notation === 'uml' && edge.kind === 'subclass') ranks.push([b, a]);
    }
    const rounds = 320;
    for (let round = 0; round < rounds; round++) {
      const heat = 1 - round / rounds;
      for (let i = 0; i < bodies.length; i++) for (let j = i + 1; j < bodies.length; j++) {
        const a = bodies[i], b = bodies[j];
        let dx = b.x - a.x, dy = b.y - a.y;
        if (!dx && !dy) { dx = (j - i) * 0.1; dy = 0.1; }
        const d2 = Math.max(dx * dx + dy * dy, 25), d = Math.sqrt(d2);
        const push = 9000 / d2 * heat;
        a.vx -= dx / d * push; a.vy -= dy / d * push; b.vx += dx / d * push; b.vy += dy / d * push;
      }
      for (const [a, b, length] of springs) {
        const dx = b.x - a.x, dy = b.y - a.y, d = Math.max(Math.hypot(dx, dy), 1);
        const pull = (d - length) * 0.04;
        a.vx += dx / d * pull; a.vy += dy / d * pull; b.vx -= dx / d * pull; b.vy -= dy / d * pull;
      }
      for (const [upper, lower] of ranks) {
        const want = upper.y + (upper.h + lower.h) / 2 + 70;
        if (lower.y < want) { lower.vy += (want - lower.y) * 0.05; upper.vy -= (want - lower.y) * 0.02; }
      }
      for (const b of bodies) {
        b.vx -= b.x * 0.004; b.vy -= b.y * 0.004;
        if (!b.pinned) { b.x += clamp(b.vx, -30, 30); b.y += clamp(b.vy, -30, 30); }
        b.vx *= 0.6; b.vy *= 0.6;
      }
    }
    separate(bodies);
    // The shapes the person moved go back where they put them, measured on the picture as first laid out, which is the
    // same each time the same graph is drawn; anything they now cover steps aside.
    // The view is fitted to the picture as first laid out, so a moved shape is shown where it was put after a reload too.
    this.extent = bodies.length ? {
      left: Math.min(...bodies.map(b => b.x - b.w / 2)) - 40, right: Math.max(...bodies.map(b => b.x + b.w / 2)) + 40,
      top: Math.min(...bodies.map(b => b.y - b.h / 2)) - 40, bottom: Math.max(...bodies.map(b => b.y + b.h / 2)) + 40 } : null;
    // Places are kept as fractions of that first view, so any place a shape can be seen in is kept exactly.
    const e = this.extent ?? { left: 0, right: 1, top: 0, bottom: 1 };
    this.base = { x: e.left, y: e.top, w: Math.max(e.right - e.left, 1), h: Math.max(e.bottom - e.top, 1) };
    let kept = false;
    for (const b of bodies) {
      const at = saved[b.id];
      if (at) { b.x = this.base.x + at[0] * this.base.w; b.y = this.base.y + at[1] * this.base.h; b.pinned = kept = true; }
    }
    if (kept) separate(bodies);
  }
  private base = { x: 0, y: 0, w: 1, h: 1 };
  private extent: { left: number; right: number; top: number; bottom: number } | null = null;

  private paint(diagram: Diagram, notation: Notation, nodes: Map<string, DiagramNode>, options: DiagramOptions, refit = true) {
    const svg = this.svg;
    clear(svg);
    svg.append(defs());
    const byId = new Map(this.bodies.map(b => [b.id, b]));
    const lines = make('g', { class: 'dg-lines' }), shapes = make('g', { class: 'dg-shapes' });
    svg.append(lines, shapes);
    for (const edge of diagram.edges) {
      const a = byId.get(edge.from), b = byId.get(edge.to);
      if (!a || !b) continue;
      const label = byId.get(`edge:${edge.id}`);
      lines.append(this.line(edge, a, b, label, notation));
      if (label) shapes.append(this.edgeLabel(edge, label, notation, nodes, options));
    }
    for (const b of this.bodies) if (b.node) shapes.append(this.nodeShape(b, notation, options));
    if (refit) this.fitView();
  }

  // One line, from the edge of one shape to the edge of the other, through its label when it has one, with the ends
  // its notation gives it.
  private line(edge: DiagramEdge, a: Body, b: Body, label: Body | undefined, notation: Notation): SVGElement {
    const group = make('g', { class: `dg-edge dg-${edge.kind}`, 'data-edge': edge.id });
    const via = label ?? { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 } as Body;
    let d: string;
    if (a === b) {
      const top = a.y - a.h / 2;
      d = `M ${a.x - 12} ${top + 2} C ${a.x - 40} ${via.y - 30}, ${a.x + 40} ${via.y - 30}, ${a.x + 12} ${top + 2}`;
    } else {
      const start = boundary(a, via.x, via.y), end = boundary(b, via.x, via.y);
      d = label ? `M ${start[0]} ${start[1]} L ${label.x} ${label.y} L ${end[0]} ${end[1]}` : `M ${start[0]} ${start[1]} L ${end[0]} ${end[1]}`;
    }
    const path = make('path', { d, class: 'dg-path' });
    const dashed = notation === 'vowl'
      ? ['subclass', 'set', 'targets', 'in-concept'].includes(edge.kind) || edge.element === 'annotation-property'
      : !['property', 'constraint', 'subclass'].includes(edge.kind);
    if (dashed) path.setAttribute('stroke-dasharray', '6 4');
    const end = notation === 'vowl'
      ? (edge.kind === 'subclass' ? 'dg-arrow-open' : ['disjoint', 'set', 'related'].includes(edge.kind) ? '' : 'dg-arrow')
      : (edge.kind === 'subclass' ? 'dg-triangle' : edge.kind === 'disjoint' || edge.kind === 'set' || edge.kind === 'related' ? '' : 'dg-open');
    if (end) path.setAttribute('marker-end', `url(#${end})`);
    if (edge.inverse) path.setAttribute('marker-start', `url(#${notation === 'vowl' ? 'dg-arrow' : 'dg-open'})`);
    group.append(path);
    return group;
  }

  private edgeLabel(edge: DiagramEdge, body: Body, notation: Notation, nodes: Map<string, DiagramNode>, options: DiagramOptions): SVGElement {
    const element = edge.kind === 'property' || edge.kind === 'constraint' ? edge.element ?? 'object-property' : null;
    const group = make('g', { class: `dg-label ${notation === 'vowl' && element ? `vowl-${element}` : 'dg-plain'}${edge.focus ? ' dg-focus' : ''}`,
                              'data-id': body.id, transform: `translate(${body.x - body.w / 2} ${body.y - body.h / 2})` });
    group.append(make('rect', { width: body.w, height: body.h, class: 'dg-label-box' }));
    body.lines.forEach((line, i) => group.append(text_(body.w / 2, 13 + i * 14, line, i ? 'dg-small' : '')));
    group.append(titled(edgeWords(edge, nodes)));
    if (edge.iri) this.focusable(group, edge.iri, edgeWords(edge, nodes), options);
    return group;
  }

  private nodeShape(b: Body, notation: Notation, options: DiagramOptions): SVGElement {
    const node = b.node!;
    const element = node.operator ?? node.element ?? 'class';
    const group = make('g', { class: `dg-node ${notation === 'vowl' ? `vowl vowl-${element}` : 'uml'}${node.focus ? ' dg-focus' : ''}${node.copy ? ' dg-copy' : ''}`,
                              'data-id': node.id, 'data-element': String(element), transform: `translate(${b.x} ${b.y})` });
    const mark = node.iri ? options.colourOf?.(node.iri) : undefined;
    if (notation === 'vowl') {
      if (b.round) {
        group.append(make('circle', { r: b.w / 2, class: 'dg-shape' }));
        if (node.equivalent?.length) group.append(make('circle', { r: b.w / 2 - 4, class: 'dg-inner' }));
      } else group.append(make('rect', { x: -b.w / 2, y: -b.h / 2, width: b.w, height: b.h, rx: node.element === 'shape' ? 8 : 0, class: 'dg-shape' }));
      b.lines.forEach((line, i) => group.append(text_(0, (i - (b.lines.length - 1) / 2) * 15 + 4, line, i && !node.operator ? 'dg-small' : '')));
    } else {
      group.append(make('rect', { x: -b.w / 2, y: -b.h / 2, width: b.w, height: b.h, class: 'dg-shape' }));
      const top = -b.h / 2;
      b.lines.forEach((line, i) => group.append(text_(0, top + 15 + i * 16, line, i === 1 ? 'dg-name' : 'dg-small')));
      const split = top + 16 * b.lines.length + 6;
      group.append(make('line', { x1: -b.w / 2, x2: b.w / 2, y1: split, y2: split, class: 'dg-rule' }));
      (b.attributes ?? []).forEach((line, i) => {
        const t = text_(-b.w / 2 + 8, split + 15 + i * 16, line, 'dg-attribute'); t.setAttribute('text-anchor', 'start'); group.append(t);
      });
    }
    if (mark) group.append(make(b.round && notation === 'vowl' ? 'circle' : 'rect', b.round && notation === 'vowl'
      ? { r: b.w / 2 + 4, class: 'dg-mark', stroke: mark } : { x: -b.w / 2 - 4, y: -b.h / 2 - 4, width: b.w + 8, height: b.h + 8, class: 'dg-mark', stroke: mark }));
    group.append(titled(nodeWords(node)));
    if (node.iri) this.focusable(group, node.iri, nodeWords(node), options);
    this.draggable(group, b, options);
    return group;
  }

  private focusable(group: SVGElement, iri: string, words: string, options: DiagramOptions) {
    group.setAttribute('tabindex', '0'); group.setAttribute('role', 'button'); group.setAttribute('aria-label', words);
    group.dataset.iri = iri;
    group.addEventListener('keydown', event => {
      if ((event as KeyboardEvent).key === 'Enter' || (event as KeyboardEvent).key === ' ') { event.preventDefault(); options.activate(iri); }
    });
    group.addEventListener('click', () => { if (!this.dragging) options.activate(iri); });
  }

  private dragging = false;
  private draggable(group: SVGElement, b: Body, options: DiagramOptions) {
    group.addEventListener('pointerdown', down => {
      down.stopPropagation();
      const start = this.toPicture(down.clientX, down.clientY), from = [b.x, b.y];
      let moved = false;
      const move = (event: PointerEvent) => {
        const at = this.toPicture(event.clientX, event.clientY);
        if (!moved && Math.hypot(at[0] - start[0], at[1] - start[1]) < 4) return;
        moved = true; this.dragging = true;
        b.x = from[0] + at[0] - start[0]; b.y = from[1] + at[1] - start[1];
        group.setAttribute('transform', `translate(${b.x} ${b.y})`);
      };
      const up = () => {
        window.removeEventListener('pointermove', move); window.removeEventListener('pointerup', up);
        if (moved) this.dropped(b, options);
        setTimeout(() => { this.dragging = false; }, 0);
      };
      window.addEventListener('pointermove', move); window.addEventListener('pointerup', up);
    });
    // Alt and an arrow key move a shape a step, as a drag does, so the keyboard can arrange the picture too.
    group.addEventListener('keydown', event => {
      const key = (event as KeyboardEvent);
      const steps: Record<string, [number, number]> = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
      const step = steps[key.key];
      if (!key.altKey || !step) return;
      event.preventDefault();
      const unit = STEP * this.scale();
      b.x += step[0] * unit; b.y += step[1] * unit;
      this.dropped(b, options);
      (this.svg.querySelector(`[data-id="${CSS.escape(b.id)}"]`) as SVGElement | null)?.focus();
    });
  }

  // A shape put down stays where it was put; anything it now covers steps aside, and the lines are drawn again.
  private dropped(b: Body, options: DiagramOptions) {
    b.pinned = true;
    separate(this.bodies);
    const fraction = (v: number) => Math.round(Math.max(0, Math.min(1, v)) * 10000) / 10000;
    options.moved?.(b.id, fraction((b.x - this.base.x) / this.base.w), fraction((b.y - this.base.y) / this.base.h));
    this.redrawLines();
  }
  private scale(): number {
    const box = this.svg.getBoundingClientRect();
    return Math.max(this.view.w / Math.max(box.width, 1), this.view.h / Math.max(box.height, 1));
  }

  private last?: { diagram: Diagram; notation: Notation; options: DiagramOptions };
  private redrawLines() { if (this.last) this.paint(this.last.diagram, this.last.notation, new Map(this.last.diagram.nodes.map(n => [n.id, n])), this.last.options, false); }

  private fitView() {
    if (!this.bodies.length || !this.extent) { this.view = { x: -200, y: -100, w: 400, h: 200 }; this.applyView(); return; }
    const { left, right, top, bottom } = this.extent;
    // Never drawn much larger than life: a small diagram grows at most by half again, in the middle of the pane.
    const box = this.svg.getBoundingClientRect();
    const w = Math.max(right - left, (box.width || 0) / 1.4), h = Math.max(bottom - top, (box.height || 0) / 1.4);
    this.view = { x: (left + right) / 2 - w / 2, y: (top + bottom) / 2 - h / 2, w, h };
    this.applyView();
  }
  private applyView() { this.svg.setAttribute('viewBox', `${this.view.x} ${this.view.y} ${this.view.w} ${this.view.h}`); }
  private toPicture(cx: number, cy: number): [number, number] {
    const box = this.svg.getBoundingClientRect();
    const scale = Math.max(this.view.w / Math.max(box.width, 1), this.view.h / Math.max(box.height, 1));
    const ox = this.view.x - (box.width * scale - this.view.w) / 2, oy = this.view.y - (box.height * scale - this.view.h) / 2;
    return [ox + (cx - box.left) * scale, oy + (cy - box.top) * scale];
  }

  // The wheel zooms round the pointer and a drag on the background moves the picture; Fit draws it whole again.
  private wirePanZoom() {
    this.svg.addEventListener('wheel', event => {
      event.preventDefault();
      const [px, py] = this.toPicture(event.clientX, event.clientY), k = event.deltaY > 0 ? 1.15 : 1 / 1.15;
      this.view = { x: px - (px - this.view.x) * k, y: py - (py - this.view.y) * k, w: this.view.w * k, h: this.view.h * k };
      this.applyView();
    }, { passive: false });
    this.svg.addEventListener('pointerdown', down => {
      const start = this.toPicture(down.clientX, down.clientY);
      const move = (event: PointerEvent) => {
        const at = this.toPicture(event.clientX, event.clientY);
        this.view.x -= at[0] - start[0]; this.view.y -= at[1] - start[1]; this.applyView();
      };
      const up = () => { window.removeEventListener('pointermove', move); window.removeEventListener('pointerup', up); };
      window.addEventListener('pointermove', move); window.addEventListener('pointerup', up);
    });
  }

  /** Draw the whole picture in view again. */
  fit() { this.fitView(); }

  // The text twin: every term and every line of the picture, in words, each term a button that opens it.
  private writeTwin(diagram: Diagram, notation: Notation, nodes: Map<string, DiagramNode>, options: DiagramOptions) {
    this.last = { diagram, notation, options };
    clear(this.twin);
    const terms = el('ul', { class: 'dg-terms' });
    for (const node of diagram.nodes) {
      // In UML a datatype at the end of a data link is not a box but the type of an attribute, said with its line.
      if (notation === 'uml' && node.copy && ['datatype', 'literal'].includes(String(node.element))) continue;
      const words = notation === 'uml'
        ? `${nodeWords(node)}, \u00AB${STEREOTYPE[(node.operator ?? node.element ?? 'class') as Element] ?? 'owlClass'}\u00BB`
        : nodeWords(node);
      const iri = node.iri;
      const marked = iri ? options.wordsOf?.(iri) ?? '' : '';
      terms.append(el('li', { 'data-id': node.id, class: node.focus ? 'dg-twin-focus' : '' }, iri ? opener(words + marked, () => options.activate(iri)) : words));
    }
    const lines = el('ul', { class: 'dg-lines-text' });
    for (const edge of diagram.edges) {
      const words = edgeWords(edge, nodes) + (notation === 'uml' && EDGE_STEREOTYPE[edge.kind] ? `, \u00AB${EDGE_STEREOTYPE[edge.kind]}\u00BB` : '');
      const iri = edge.iri;
      lines.append(el('li', { 'data-edge': edge.id }, iri ? opener(words, () => options.activate(iri)) : words));
    }
    this.twin.append(
      el('h3', {}, `${diagram.nodes.length} ${diagram.nodes.length === 1 ? 'term' : 'terms'}`), terms,
      el('h3', {}, `${diagram.edges.length} ${diagram.edges.length === 1 ? 'line' : 'lines'}`), lines,
      ...(diagram.complete ? [] : [el('p', { class: 'note' }, `Only the ${diagram.limit} terms nearest the focus are drawn. Open a term to draw round it.`)]));
  }
}

function opener(words: string, open: () => void): HTMLButtonElement {
  const button = el('button', { type: 'button', class: 'linklike' }, words);
  button.addEventListener('click', open);
  return button;
}

function body(id: string, w: number, h: number, round: boolean, lines: string[], extra: Partial<Body>): Body {
  return { id, x: 0, y: 0, vx: 0, vy: 0, w, h, round, pinned: false, lines, ...extra };
}

/** Push apart every pair of bodies that overlap, along the axis where they overlap least, until none do. */
export function separate(bodies: { x: number; y: number; w: number; h: number; pinned?: boolean }[], gap = GAP) {
  for (let round = 0; round < 400; round++) {
    let moved = false;
    for (let i = 0; i < bodies.length; i++) for (let j = i + 1; j < bodies.length; j++) {
      const a = bodies[i], b = bodies[j];
      const ox = (a.w + b.w) / 2 + gap - Math.abs(a.x - b.x), oy = (a.h + b.h) / 2 + gap - Math.abs(a.y - b.y);
      if (ox <= 0 || oy <= 0) continue;
      moved = true;
      const share = a.pinned && !b.pinned ? [0, 1] : b.pinned && !a.pinned ? [1, 0] : [0.5, 0.5];
      if (ox < oy) { const d = (a.x < b.x || (a.x === b.x && i < j) ? -1 : 1) * (ox + 0.5); a.x += d * share[0]; b.x -= d * share[1]; }
      else { const d = (a.y < b.y || (a.y === b.y && i < j) ? -1 : 1) * (oy + 0.5); a.y += d * share[0]; b.y -= d * share[1]; }
    }
    if (!moved) return;
  }
}

// Where a line towards (x, y) leaves a shape: on the circle for a round one, on the box for any other.
function boundary(b: Body, x: number, y: number): [number, number] {
  const dx = x - b.x, dy = y - b.y, d = Math.hypot(dx, dy) || 1;
  if (b.round) return [b.x + (dx / d) * (b.w / 2), b.y + (dy / d) * (b.w / 2)];
  const sx = Math.abs(dx) / (b.w / 2 || 1), sy = Math.abs(dy) / (b.h / 2 || 1), s = Math.max(sx, sy) || 1;
  return [b.x + dx / s, b.y + dy / s];
}

function make(tag: string, attributes: Record<string, string | number> = {}): SVGElement {
  const made = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attributes)) made.setAttribute(k, String(v));
  return made;
}
function text_(x: number, y: number, words: string, cls: string): SVGElement {
  const t = make('text', { x, y, 'text-anchor': 'middle', class: cls ? `dg-text ${cls}` : 'dg-text' });
  t.textContent = words;
  return t;
}
function titled(words: string): SVGElement { const t = make('title'); t.textContent = words; return t; }

// The ends of lines: VOWL's filled arrow and its open arrow for "Subclass of"; UML's hollow triangle for generalisation
// and its open arrowhead for the direction an association is read.
function defs(): SVGElement {
  const d = make('defs');
  const marker = (id: string, path: string, fill: string, size = 10) => {
    const m = make('marker', { id, viewBox: '0 0 10 10', refX: 10, refY: 5, markerWidth: size, markerHeight: size, orient: 'auto-start-reverse',
                               markerUnits: 'userSpaceOnUse' });
    m.append(make('path', { d: path, fill, stroke: '#1d1b19', 'stroke-width': 1 }));
    d.append(m);
  };
  marker('dg-arrow', 'M 0 0 L 10 5 L 0 10 z', '#1d1b19', 11);
  marker('dg-arrow-open', 'M 0 0 L 10 5 L 0 10 z', '#ffffff', 12);
  marker('dg-triangle', 'M 0 0 L 10 5 L 0 10 z', '#ffffff', 16);
  marker('dg-open', 'M 0 0 L 10 5 L 0 10', 'none', 11);
  return d;
}

function clamp(value: number, low: number, high: number): number { return Math.max(low, Math.min(high, value)); }
