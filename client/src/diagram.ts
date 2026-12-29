// The VOWL and UML visualisations of a perspective (change 060): the same graph of nodes and edges, drawn either in the
// notation of VOWL 2 or as a UML class diagram after the profile for OWL of the OMG Ontology Definition Metamodel (ODM),
// with a text twin that says everything the picture shows, for the keyboard and for screen readers.

import type { Diagram, DiagramEdge, DiagramNode, Element } from './api';
import { el, clear, plural } from './dom';
import { gestures, pinching, ScrollBars } from './gestures';
import { ELEMENT_WORDS } from './ring';

/** The two notations for an ontology, and the plain one for data (spec 017): each thing a box with its name and its class. */
export type Notation = 'vowl' | 'uml' | 'graph';
const NOTATION_WORDS: Record<Notation, string> = { vowl: 'in VOWL', uml: 'in UML', graph: 'as a graph' };
const SVG = 'http://www.w3.org/2000/svg';
const FONT = '12px system-ui, sans-serif';
const STEP = 16;               // how far Alt and an arrow key move a shape, in screen pixels
const GAP = 30;                // the least space kept between two shapes or labels
const ROW = 1600;              // the widest a row of children is drawn before it wraps
const LEVEL = 110;             // the space between a parent and its children, which holds the labels of their lines
const TRUNK = 44;              // the gap left under a parent for the trunk of lines to its lower rows
const TREE_GAP = 40;           // the space between two subtrees side by side
const WRAP = 96;               // the widest line of a name inside a VOWL circle
const READABLE = 0.9;           // the smallest a picture is first drawn, against life size, so its names can be read
const BUTTONS = 80;             // the width of the zoom buttons over its right edge
const FOOT = 56;                // the height of the strip over the foot of the drawing that says what it shows, in screen pixels
const MAX_TEXT = 150;           // the widest a name is drawn; the full name stays in the title and the text twin
const ZOOM = 1.5;               // how much one press of zoom enlarges or shrinks the picture
/** The lines that make one term the child of another: these fold away under their parent. */
const HIERARCHY = new Set<DiagramEdge['kind']>(['subclass', 'parent', 'broader', 'top', 'member', 'in-concept', 'in-scheme']);
/** The perspectives that are trees, drawn a level at a time from the top down. */
const TREES = new Set(['concepts', 'vocabulary', 'hierarchy']);

/** What each kind of line says, in the picture and in words. */
export const EDGE_WORDS: Record<DiagramEdge['kind'], string> = {
  property: 'link', subclass: 'Subclass of', disjoint: 'Disjoint with', set: 'member of the set', broader: 'broader',
  top: 'top concept of', member: 'member of', 'in-concept': 'in concept', 'in-scheme': 'in scheme', related: 'related to', targets: 'targets',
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
  disjoint: 'disjointWith', broader: 'broader', top: 'topConceptOf', member: 'member', 'in-concept': 'subject', 'in-scheme': 'inScheme', related: 'related',
  targets: 'targetClass', parent: 'hierarchy',
};

interface Body { id: string; x: number; y: number; vx: number; vy: number; w: number; h: number; round: boolean; pinned: boolean;
                 node?: DiagramNode; edge?: DiagramEdge; lines: string[]; attributes?: string[]; small?: number }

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

/** What is said after the name of an item the address names (change 100), so its outline is never the only sign. */
export const MARKED = ', marked';
/** The words for a node: its name, what it is, and the names it is the same as. */
export function nodeWords(node: DiagramNode): string {
  if (node.element === 'item') return `${named(node.label)}, ${node.classes?.length ? node.classes.map(c => c.label).join(' and ') : 'of no class'}${node.focus ? ', in focus' : ''}${node.named ? MARKED : ''}`;
  const kind = node.operator ? `${node.operator} of classes` : node.element ? ELEMENT_WORDS[node.element as Element] ?? node.element : 'term of the ontology';
  const same = node.equivalent?.length ? `, the same as ${node.equivalent.map(q => named(q.label)).join(', ')}` : '';
  return `${named(node.label)}, ${kind}${node.copy ? ' (drawn again for this link)' : ''}${same}${node.focus ? ', in focus' : ''}${node.named ? MARKED : ''}`;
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
    edge.element && edge.kind === 'property' && ![edge.from, edge.to].some(id => nodes.get(id)?.element === 'item') ? ELEMENT_WORDS[edge.element] : '',
    ...(edge.characteristics ?? []),
    edge.quantifier ? QUANTIFIER[edge.quantifier] : '',
    edge.cardinality ? `${edge.cardinality} ${edge.cardinality === '1' ? 'value' : 'values'}` : '',
  ].filter(Boolean);
  const inverse = edge.inverse ? `; back from ${to} to ${from} as ${named(edge.inverse.label)}${edge.inverse.cardinality ? `, ${edge.inverse.cardinality}` : ''}` : '';
  return `${from} ${name} ${to}${extra.length ? ` (${extra.join(', ')})` : ''}${inverse}${edge.named ? MARKED : ''}`;
}

export interface DiagramOptions {
  activate: (iri: string) => void;
  colourOf?: (iri: string) => string | undefined;
  /** The person's own marks on a term in words, said after it in the text twin, so a colour is never the only sign. */
  wordsOf?: (iri: string) => string;
  /** Shapes the person moved, by id, as fractions of the width and height of the picture as first laid out. */
  saved?: Record<string, [number, number]>;
  moved?: (id: string, x: number, y: number) => void;
  /** What opening a line does, where it is not to open the term that names it. */
  follow?: (edge: DiagramEdge) => void;
}

export class DiagramView {
  private svg: SVGSVGElement;
  private bodies: Body[] = [];
  private view = { x: 0, y: 0, w: 800, h: 560 };
  private bars: ScrollBars;
  private box = { width: 0, height: 0 };

  constructor(private host: HTMLElement, private twin: HTMLElement) {
    this.svg = document.createElementNS(SVG, 'svg');
    this.svg.setAttribute('class', 'diagram-svg');
    this.svg.setAttribute('role', 'group');
    host.append(this.svg);
    this.bars = new ScrollBars(host, (dx, dy) => this.pan(dx, dy));
    this.wirePanZoom();
    // The pane can settle to its size after the first drawing; until the person moves the view, it is fitted again.
    if (typeof ResizeObserver !== 'undefined') new ResizeObserver(() => this.resized()).observe(this.svg);
  }

  // A view the person moved keeps its size and its middle when the pane changes, as when the details open beside it.
  private resized() {
    const { width, height } = this.svg.getBoundingClientRect(), before = this.box;
    if (!width || !height) return;
    if (this.untouched || !before.width) { this.fitView(this.fittedWhole); return; }
    const scale = Math.max(this.view.w / before.width, this.view.h / before.height);
    const cx = this.view.x + this.view.w / 2, cy = this.view.y + this.view.h / 2, w = width * scale, h = height * scale;
    this.view = { x: cx - w / 2, y: cy - h / 2, w, h };
    this.applyView();
  }

  /** Draw a perspective's graph in a notation, and write its text twin. A parent's children are folded away until the person
   * opens it with its + sign, save along the way from the top to the focus, so a large ontology is drawn a level at a time. */
  show(diagram: Diagram, notation: Notation, options: DiagramOptions) {
    const key = `${diagram.perspective} ${diagram.focus ?? ''}`;
    if (key !== this.drawn) { this.open.clear(); this.drawn = key; this.selected = null; }
    this.whole = diagram;
    const held = this.held();
    const shown = this.fold(diagram);
    const nodes = new Map(shown.nodes.map(n => [n.id, n]));
    this.svg.setAttribute('aria-label', `${diagram.perspective} drawn ${NOTATION_WORDS[notation]}`);
    this.host.dataset.notation = notation;
    this.bodies = this.measure(shown, notation, nodes);
    this.layout(shown, options.saved ?? {});
    if (!this.selected || !this.bodies.some(b => b.id === this.selected)) this.selected = shown.nodes.find(n => n.focus)?.id ?? null;
    this.paint(shown, notation, nodes, options);
    this.writeTwin(shown, notation, nodes, options);
    held?.();
  }
  /** Where the keyboard is in the picture or its words, to go back to once they are drawn again; on the focus where that
   * is no longer drawn. Without it a press of a key just after a drawing is lost, and so is the person's place. */
  private held(): (() => void) | null {
    const at = document.activeElement, pane = at && [this.svg, this.twin].find(p => p !== at && p.contains(at));
    const id = pane && at.closest('[data-id]')?.getAttribute('data-id');
    if (!pane || !id) return null;
    const find = (key: string | null) => {
      const shape = key && pane.querySelector(`[data-id="${CSS.escape(key)}"]`);
      return (shape && (pane === this.svg ? shape : shape.querySelector('button'))) as SVGElement | HTMLElement | null;
    };
    return () => (find(id) ?? find(this.selected))?.focus({ preventScroll: true });
  }
  private drawn = '';
  private whole?: Diagram;
  /** Which parents the person opened (true) or closed (false); any other parent is open only on the way to the focus. */
  private open = new Map<string, boolean>();
  private children = new Map<string, string[]>();
  private parents = new Map<string, string[]>();
  /** In a tree: each child's parent as drawn, and the height of the bar its line joins on the way up to that parent. */
  private placed = new Map<string, string>();
  private bus = new Map<string, number>();
  /** The shape the zoom centres on: the one last pointed at or reached by the keyboard, else the focus. */
  private selected: string | null = null;

  // The part of the graph in sight: a term under a parent is drawn only when one of its parents is drawn and open; a term
  // that hangs from no parent is drawn only when something it is joined to is drawn, or when it is joined to nothing.
  private fold(diagram: Diagram): Diagram {
    const parents = new Map<string, string[]>();
    this.children = new Map();
    // Only the concepts, the vocabulary and the hierarchy are trees; a link is never a parent of anything, so the links and the rules are
    // drawn whole.
    const join = (child: string, parent: string) => {
      (parents.get(child) ?? parents.set(child, []).get(child)!).push(parent);
      (this.children.get(parent) ?? this.children.set(parent, []).get(parent)!).push(child);
    };
    const focus = diagram.nodes.find(n => n.focus)?.id;
    const neighbours = new Map<string, string[]>();
    for (const e of diagram.edges) if (e.from !== e.to) {
      (neighbours.get(e.from) ?? neighbours.set(e.from, []).get(e.from)!).push(e.to);
      (neighbours.get(e.to) ?? neighbours.set(e.to, []).get(e.to)!).push(e.from);
    }
    const path = new Set<string>();
    if (TREES.has(diagram.perspective)) {
      for (const e of diagram.edges) if (HIERARCHY.has(e.kind) && e.from !== e.to) join(e.from, e.to);
    } else {
      // The links and the rules are no tree, so they unfold outward from the focus: a term's + shows the terms joined to it
      // that are not yet in sight. Each other group of joined terms starts folded under its busiest term.
      // Where the focus is a link, the terms at its two ends are where it unfolds from, and both start open.
      const ends = new Set(diagram.edges.filter(e => e.focus || e.named).flatMap(e => [e.from, e.to]));
      const first = (id: string) => id === focus || ends.has(id);
      const order = diagram.nodes.map(n => n.id).sort((x, y) => Number(first(y)) - Number(first(x))
        || (neighbours.get(y)?.length ?? 0) - (neighbours.get(x)?.length ?? 0));
      for (const id of ends) path.add(id);
      // A focus joined to nothing here would leave the picture empty, so the busiest term opens in its place.
      if (!ends.size && !(focus && (neighbours.get(focus) ?? []).length)) {
        const busiest = order.find(id => (neighbours.get(id) ?? []).length);
        if (busiest) path.add(busiest);
      }
      const reached = new Set<string>();
      for (const root of order) {
        if (reached.has(root)) continue;
        reached.add(root);
        for (let queue = [root]; queue.length;) {
          const next: string[] = [];
          for (const id of queue) for (const o of neighbours.get(id) ?? []) if (!reached.has(o)) { reached.add(o); join(o, id); next.push(o); }
          queue = next;
        }
      }
    }
    this.parents = parents;
    const climb = (id: string) => { if (path.has(id)) return; path.add(id); for (const p of parents.get(id) ?? []) climb(p); };
    if (focus) climb(focus);
    // The way to each item the address names starts open too, so none is folded out of sight.
    const named = diagram.nodes.filter(n => n.named).map(n => n.id);
    for (const id of named) for (const p of parents.get(id) ?? []) climb(p);
    const isOpen = (id: string) => this.open.get(id) ?? (this.unfolded || path.has(id));
    const shown = new Set<string>();
    for (const n of diagram.nodes) if (!parents.has(n.id)) shown.add(n.id);
    // A ring of terms, each under the next, hangs from no top: it is entered at its first term, or it would never be drawn.
    const under = new Set<string>();
    const reach = (id: string) => { for (const queue = [id]; queue.length;) { const at = queue.pop()!; if (!under.has(at)) { under.add(at); queue.push(...this.children.get(at) ?? []); } } };
    shown.forEach(reach);
    for (const n of diagram.nodes) if (!under.has(n.id)) { shown.add(n.id); reach(n.id); }
    for (let grew = true; grew;) {
      grew = false;
      for (const [child, ps] of parents) if (!shown.has(child) && ps.some(p => shown.has(p) && isOpen(p))) { shown.add(child); grew = true; }
    }
    if (focus) shown.add(focus);
    for (const id of named) if (![...parents.get(id) ?? []].some(p => this.open.get(p) === false)) shown.add(id);
    // A loose term is folded away with the last of the terms it is joined to, and kept while any of them is in sight.
    const loose = [...shown].filter(id => !parents.has(id) && !this.children.has(id) && id !== focus && !named.includes(id) && (neighbours.get(id) ?? []).length);
    const kept = new Set(shown);
    for (let shrank = true; shrank;) {
      shrank = false;
      for (const id of loose) if (kept.has(id) && !(neighbours.get(id) ?? []).some(o => o !== id && kept.has(o))) { kept.delete(id); shrank = true; }
    }
    this.folded = diagram.nodes.length - kept.size;
    this.isOpen = isOpen;
    return { ...diagram, nodes: diagram.nodes.filter(n => kept.has(n.id)),
             edges: diagram.edges.filter(e => kept.has(e.from) && kept.has(e.to)) };
  }
  private folded = 0;
  private isOpen: (id: string) => boolean = () => true;

  /** Unfold every parent, or fold them all again to the way to the focus, and draw the picture whole. */
  unfoldAll(open: boolean) {
    this.everything = open; this.open.clear();
    if (this.whole && this.last) { this.show(this.whole, this.last.notation, this.last.options); this.fitView(true); }
  }
  /** Until the person folds or unfolds them all, the concepts are drawn open and every other perspective a level at a time. */
  get unfolded() { return this.everything ?? this.whole?.perspective === 'concepts'; }
  private everything: boolean | null = null;

  /** Open a parent's children, or fold them away, and draw again centred where that parent is. */
  toggle(id: string) {
    if (!this.whole || !this.last) return;
    this.open.set(id, !this.isOpen(id));
    this.selected = id;
    const scale = this.view.w;
    this.show(this.whole, this.last.notation, this.last.options);
    this.centreOn(id, scale / this.view.w);
    (this.svg.querySelector(`[data-fold="${CSS.escape(id)}"]`) as SVGElement | null)?.focus();
  }

  /** Zoom in (factor below 1) or out, centred on the shape last pointed at, or the focus. */
  zoom(factor: number) { this.centreOn(this.selected, factor); }
  private centreOn(id: string | null, factor: number) {
    const b = id ? this.bodies.find(x => x.id === id) : undefined;
    const cx = b ? b.x : this.view.x + this.view.w / 2, cy = b ? b.y : this.view.y + this.view.h / 2;
    this.untouched = false;
    const w = this.view.w * factor, h = this.view.h * factor;
    this.view = { x: cx - w / 2, y: cy - h / 2, w, h };
    this.applyView();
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
      if (notation === 'graph') {
        if (node.classes?.length) lines.push(fit(node.classes.map(c => c.label).join(', ')));
        bodies.push(body(node.id, Math.max(56, ...lines.map(l => width(l))) + 24, 16 * lines.length + 14, false, lines, { node }));
        continue;
      }
      if (node.operator && notation === 'vowl') lines.unshift(OPERATOR_SIGN[node.operator]);
      if (node.equivalent?.length) lines.push(fit(`[${node.equivalent.map(q => named(q.label)).join(', ')}]`));
      if (notation === 'vowl') {
        const round = !['datatype', 'literal', 'shape', 'scheme'].includes(String(node.element));
        // A long name is broken over up to three lines inside its circle, so the circle stays small and the name large.
        if (round) {
          const wrapped = wrap(named(node.label), WRAP, 3);
          lines.splice(lines.indexOf(name), 1, ...wrapped);
        }
        const small = node.operator ? lines.length : lines.length - (node.equivalent?.length ? 1 : 0);
        const across = Math.max(...lines.map(l => width(l)));
        const r = round ? Math.max(30, Math.min(MAX_TEXT / 2 + 10, across / 2 + 12)) * (node.focus ? 1.15 : 1) : 0;
        const tall = lines.length * 15 + 10;
        const r2 = round ? Math.max(r, tall / 2 + 6) : 0;
        bodies.push(body(node.id, round ? r2 * 2 : across + 20, round ? r2 * 2 : 16 * lines.length + 12, round, lines, { node, small }));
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
    if (notation === 'graph') return [fit(named(edge.label), 160)];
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

  // The layout: the concepts, the vocabulary and the hierarchy as trees from the top down, the links and the rules outward from where they
  // unfold; it starts from nothing each time, so the same graph is drawn the same way, and no two bodies are left overlapping.
  private layout(diagram: Diagram, saved: Record<string, [number, number]>) {
    const bodies = this.bodies, byId = new Map(bodies.map(b => [b.id, b]));
    if (TREES.has(diagram.perspective)) this.arrange(diagram, byId);
    else { this.placed = new Map(); this.bus = new Map(); this.radiate(diagram, byId); }
    separate(bodies);
    this.keep(saved);
  }

  // A tree drawn from the top down: each parent above its children, a long row of children wrapped onto further rows, and
  // the label of the line to a child just above that child, so no two labels meet. Terms outside the tree sit beside the
  // first term they are joined to.
  private arrange(diagram: Diagram, byId: Map<string, Body>) {
    const kids = new Map<string, string[]>(), placed = this.placed = new Map<string, string>();
    this.bus = new Map();
    const nodes = this.bodies.filter(b => b.node);
    for (const b of nodes) {
      const parent = (this.parents.get(b.id) ?? []).find(p => p !== b.id && byId.has(p) && this.isOpen(p));
      if (parent) { placed.set(b.id, parent); (kids.get(parent) ?? kids.set(parent, []).get(parent)!).push(b.id); }
    }
    const inTree = (id: string) => placed.has(id) || kids.has(id) || this.parents.has(id) || this.children.has(id);
    // A term joined to nothing at all stands as a tree of one, packed among the others rather than left in a row apart.
    const joined = new Set(diagram.edges.flatMap(e => [e.from, e.to]));
    const roots = nodes.filter(b => !placed.has(b.id) && (inTree(b.id) || !joined.has(b.id))).map(b => b.id);
    type Box = { w: number; h: number; rows: { ids: string[]; w: number; h: number }[] };
    const boxes = new Map<string, Box>(), seen = new Set<string>();
    const pack = (ids: string[], across: number) => {
      const rows: Box['rows'] = [];
      for (const id of ids) {
        const box = boxes.get(id)!, row = rows[rows.length - 1];
        if (row && row.w + TREE_GAP + box.w <= across) { row.ids.push(id); row.w += TREE_GAP + box.w; row.h = Math.max(row.h, box.h); }
        else rows.push({ ids: [id], w: box.w, h: box.h });
      }
      return rows;
    };
    const measure = (id: string): Box => {
      if (boxes.has(id)) return boxes.get(id)!;
      seen.add(id);
      const own = byId.get(id)!, under = (kids.get(id) ?? []).filter(k => !seen.has(k));
      under.forEach(measure);
      const rows = pack(under, Math.max(ROW, own.w));
      // Where the children take more than one row, each row leaves a gap under the parent for the trunk of lines to the
      // rows below, so no line crosses a child.
      const across = rows.length > 1 ? rows.map(r => { const [, , lw, rw] = halves(r.ids); return 2 * Math.max(lw, rw) + TRUNK; }) : rows.map(r => r.w);
      const box = { w: Math.max(own.w, ...across), rows,
                    h: own.h + rows.reduce((sum, r) => sum + LEVEL + r.h, 0) };
      boxes.set(id, box);
      return box;
    };
    const put = (id: string, left: number, top: number) => {
      const own = byId.get(id)!, box = boxes.get(id)!;
      own.x = left + box.w / 2; own.y = top + own.h / 2;
      let y = top + own.h;
      for (const row of box.rows) {
        y += LEVEL;
        for (const kid of row.ids) this.bus.set(kid, y - LEVEL * 0.7);
        if (box.rows.length > 1) {
          const [left_, right_, lw] = halves(row.ids);
          let x = own.x - TRUNK / 2 - lw;
          for (const kid of left_) { put(kid, x, y); x += boxes.get(kid)!.w + TREE_GAP; }
          x = own.x + TRUNK / 2;
          for (const kid of right_) { put(kid, x, y); x += boxes.get(kid)!.w + TREE_GAP; }
        } else {
          let x = left + (box.w - row.w) / 2;
          for (const kid of row.ids) { put(kid, x, y); x += boxes.get(kid)!.w + TREE_GAP; }
        }
        y += row.h;
      }
    };
    // A row split in two about its middle, with the width of each half.
    const halves = (ids: string[]): [string[], string[], number, number] => {
      const half = Math.ceil(ids.length / 2), l = ids.slice(0, half), r = ids.slice(half);
      const span = (xs: string[]) => xs.reduce((sum, k, i) => sum + boxes.get(k)!.w + (i ? TREE_GAP : 0), 0);
      return [l, r, span(l), span(r)];
    };
    roots.forEach(measure);
    // The tree that holds the focus first, then the larger trees, then the terms on their own; packed into rows about as
    // wide as the whole is tall, so the picture fills a pane rather than running off to one side.
    const rootOf = (id: string): string => { const p = placed.get(id); return p && p !== id ? rootOf(p) : id; };
    const focus = nodes.find(b => b.node?.focus)?.id;
    const home = focus ? rootOf(focus) : null;
    const area = (id: string) => boxes.get(id)!.w * boxes.get(id)!.h;
    roots.sort((p, q) => Number(q === home) - Number(p === home) || area(q) - area(p));
    const widest = Math.max(0, ...roots.map(id => boxes.get(id)!.w));
    const across = clamp(Math.sqrt(roots.reduce((sum, id) => sum + area(id), 0)) * 1.6, widest, ROW * 1.6);
    let y = 0;
    for (const row of pack(roots, across)) {
      let x = -row.w / 2;
      for (const id of row.ids) { put(id, x, y); x += boxes.get(id)!.w + TREE_GAP; }
      y += row.h + LEVEL * 0.6;
    }
    // Terms outside the tree: beside the first placed term they are joined to, or in a row below.
    const done = new Set(boxes.keys());
    let spare = -ROW / 2;
    for (const b of nodes) if (!done.has(b.id)) {
      const near = diagram.edges.map(e => e.from === b.id ? e.to : e.to === b.id ? e.from : null).find(o => o && done.has(o));
      const n = near ? byId.get(near)! : null;
      if (n) { b.x = n.x + n.w / 2 + b.w / 2 + 70; b.y = n.y + 20; }
      else { b.x = spare + b.w / 2; b.y = y + b.h / 2; spare += b.w + TREE_GAP; }
      done.add(b.id);
    }
    for (const edge of diagram.edges) {
      const label = byId.get(`edge:${edge.id}`), a = byId.get(edge.from), b = byId.get(edge.to);
      if (!label || !a || !b) continue;
      if (placed.get(edge.from) === edge.to) { label.x = a.x; label.y = a.y - a.h / 2 - LEVEL * 0.32; }
      else if (placed.get(edge.to) === edge.from) { label.x = b.x; label.y = b.y - b.h / 2 - LEVEL * 0.32; }
      else { label.x = (a.x + b.x) / 2; label.y = (a.y + b.y) / 2 + (a === b ? -a.h : 0); }
    }
  }

  // Links drawn outward from where they unfold: the terms an open term shows go round it in rings, the full circle round the
  // first and the half facing away for any further out, each line's label just inside the term it reaches.
  private radiate(diagram: Diagram, byId: Map<string, Body>) {
    const nodes = this.bodies.filter(b => b.node), done = new Set<string>();
    const kids = new Map<string, string[]>();
    for (const b of nodes) {
      const parent = (this.parents.get(b.id) ?? []).find(p => p !== b.id && byId.has(p) && this.isOpen(p));
      if (parent) (kids.get(parent) ?? kids.set(parent, []).get(parent)!).push(b.id);
    }
    // Every label of a line between an open term and a term it shows is stacked just inside that term, one behind another.
    const labelsOf = new Map<string, Body[]>();
    for (const e of diagram.edges) {
      const label = byId.get(`edge:${e.id}`);
      if (!label) continue;
      const end = (kids.get(e.from) ?? []).includes(e.to) ? e.to : (kids.get(e.to) ?? []).includes(e.from) ? e.from : null;
      if (end) (labelsOf.get(end) ?? labelsOf.set(end, []).get(end)!).push(label);
    }
    const labelOf = new Map([...labelsOf].map(([k, v]) => [k, v.reduce((w, l) => (l.w > w.w ? l : w))]));
    const stacked = new Set([...labelsOf.values()].flat());
    const around = (id: string, facing: number, spread: number) => {
      const own = byId.get(id)!, under = (kids.get(id) ?? []).filter(k => !done.has(k));
      under.forEach(k => done.add(k));
      if (!under.length) return;
      const slot = Math.max(...under.map(k => Math.max(byId.get(k)!.w, labelOf.get(k)?.w ?? 0))) + GAP;
      const deepest = Math.max(0, ...under.map(k => (labelsOf.get(k) ?? []).reduce((sum, l) => sum + l.h + 8, 0)));
      let r = own.w / 2 + 160 + deepest, ring = 0, i = 0;
      while (i < under.length) {
        const room = Math.max(1, Math.floor((r - 60) * spread / slot));
        const here = under.slice(i, i + room);
        here.forEach((k, j) => {
          const turn = here.length === 1 && spread < Math.PI * 2 ? 0 : (j + (ring % 2 ? 0.5 : 0)) / (spread < Math.PI * 2 ? Math.max(here.length - 1, 1) : here.length) - (spread < Math.PI * 2 ? 0.5 : 0);
          const angle = facing + turn * spread;
          const b = byId.get(k)!;
          b.x = own.x + Math.cos(angle) * r; b.y = own.y + Math.sin(angle) * r;
          let back = b.w / 2 + 26;
          for (const label of labelsOf.get(k) ?? []) {
            back += label.h / 2; label.x = b.x - Math.cos(angle) * back; label.y = b.y - Math.sin(angle) * back; back += label.h / 2 + 8;
          }
        });
        i += here.length; ring++; r += 170 + deepest;
      }
      for (const k of under) {
        const b = byId.get(k)!;
        around(k, Math.atan2(b.y - own.y, b.x - own.x), Math.PI);
      }
    };
    const roots = nodes.filter(b => !nodes.some(o => (kids.get(o.id) ?? []).includes(b.id)));
    let x = 0;
    roots.sort((p, q) => (kids.get(q.id)?.length ?? 0) - (kids.get(p.id)?.length ?? 0) || (q.node?.focus ? 1 : 0) - (p.node?.focus ? 1 : 0));
    for (const root of roots) {
      if (done.has(root.id)) continue;
      done.add(root.id);
      root.x = x; root.y = 0;
      around(root.id, -Math.PI / 2, Math.PI * 2);
      const mine = nodes.filter(b => done.has(b.id));
      x = Math.max(...mine.map(b => b.x + b.w / 2)) + 120;
    }
    // Labels of lines outside the tree sit halfway along them.
    for (const e of diagram.edges) {
      const label = byId.get(`edge:${e.id}`), a = byId.get(e.from), b = byId.get(e.to);
      if (!label || !a || !b || stacked.has(label)) continue;
      label.x = (a.x + b.x) / 2; label.y = (a.y + b.y) / 2 - (a === b ? a.h : 0);
    }
  }

  private keep(saved: Record<string, [number, number]>) {
    const bodies = this.bodies;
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
    for (const b of this.bodies) if (b.node) {
      shapes.append(this.nodeShape(b, notation, options));
      const sign = this.foldSign(b, notation);
      if (sign) shapes.append(sign);
    }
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
    } else if (this.placed.get(edge.from) === edge.to || this.placed.get(edge.to) === edge.from) {
      // A line in a tree runs up from the child, through its label, to the bar over its row, along the bar to the parent's
      // trunk and up the trunk, so the lines of one family share one trunk and never cross a shape.
      const [child, parent] = this.placed.get(edge.from) === edge.to ? [a, b] : [b, a];
      const bar = this.bus.get(child.id) ?? (child.y + parent.y) / 2;
      const up: [number, number][] = [[child.x, child.y - child.h / 2], [child.x, bar], [parent.x, bar], [parent.x, parent.y + parent.h / 2]];
      if (child !== a) up.reverse();
      d = 'M ' + up.map(p => `${p[0]} ${p[1]}`).join(' L ');
    } else {
      const start = boundary(a, via.x, via.y), end = boundary(b, via.x, via.y);
      d = label ? `M ${start[0]} ${start[1]} L ${label.x} ${label.y} L ${end[0]} ${end[1]}` : `M ${start[0]} ${start[1]} L ${end[0]} ${end[1]}`;
    }
    const path = make('path', { d, class: 'dg-path' });
    const dashed = notation !== 'uml'
      ? ['subclass', 'set', 'targets', 'in-concept'].includes(edge.kind) || edge.element === 'annotation-property'
      : !['property', 'constraint', 'subclass'].includes(edge.kind);
    if (dashed) path.setAttribute('stroke-dasharray', '6 4');
    const end = notation !== 'uml'
      ? (edge.kind === 'subclass' ? 'dg-arrow-open' : ['disjoint', 'set', 'related'].includes(edge.kind) ? '' : 'dg-arrow')
      : (edge.kind === 'subclass' ? 'dg-triangle' : edge.kind === 'disjoint' || edge.kind === 'set' || edge.kind === 'related' ? '' : 'dg-open');
    if (end) path.setAttribute('marker-end', `url(#${end})`);
    if (edge.inverse) path.setAttribute('marker-start', `url(#${notation === 'vowl' ? 'dg-arrow' : 'dg-open'})`);
    group.append(path);
    return group;
  }

  private edgeLabel(edge: DiagramEdge, body: Body, notation: Notation, nodes: Map<string, DiagramNode>, options: DiagramOptions): SVGElement {
    const element = edge.kind === 'property' || edge.kind === 'constraint' ? edge.element ?? 'object-property' : null;
    const group = make('g', { class: `dg-label ${notation === 'vowl' && element ? `vowl-${element}` : 'dg-plain'}${edge.focus ? ' dg-focus' : ''}${edge.named ? ' dg-named' : ''}`,
                              'data-id': body.id, transform: `translate(${body.x - body.w / 2} ${body.y - body.h / 2})` });
    if (edge.named) group.append(make('rect', { x: -5, y: -5, width: body.w + 10, height: body.h + 10, class: 'dg-named-ring' }));
    group.append(make('rect', { width: body.w, height: body.h, class: 'dg-label-box' }));
    body.lines.forEach((line, i) => group.append(text_(body.w / 2, 13 + i * 14, line, i ? 'dg-small' : '')));
    group.append(titled(edgeWords(edge, nodes)));
    if (edge.iri) this.focusable(group, edge.iri, edgeWords(edge, nodes), options, options.follow && (() => options.follow!(edge)));
    return group;
  }

  private nodeShape(b: Body, notation: Notation, options: DiagramOptions): SVGElement {
    const node = b.node!;
    const element = node.operator ?? node.element ?? 'class';
    const group = make('g', { class: `dg-node ${notation === 'vowl' ? `vowl vowl-${element}` : notation === 'graph' ? `item${element === 'item' ? '' : ' item-other'}` : 'uml'}${node.focus ? ' dg-focus' : ''}${node.copy ? ' dg-copy' : ''}${node.named ? ' dg-named' : ''}`,
                              'data-id': node.id, 'data-element': String(element), transform: `translate(${b.x} ${b.y})` });
    // An item the address names has a second outline, set apart from it, outside any colour of the person's own.
    if (node.named) group.append(b.round && notation === 'vowl' ? make('circle', { r: b.w / 2 + 9, class: 'dg-named-ring' })
      : make('rect', { x: -b.w / 2 - 9, y: -b.h / 2 - 9, width: b.w + 18, height: b.h + 18, rx: 8, class: 'dg-named-ring' }));
    const mark = node.iri ? options.colourOf?.(node.iri) : undefined;
    if (notation === 'vowl') {
      if (b.round) {
        group.append(make('circle', { r: b.w / 2, class: 'dg-shape' }));
        if (node.equivalent?.length) group.append(make('circle', { r: b.w / 2 - 4, class: 'dg-inner' }));
      } else group.append(make('rect', { x: -b.w / 2, y: -b.h / 2, width: b.w, height: b.h, rx: node.element === 'shape' ? 8 : 0, class: 'dg-shape' }));
      b.lines.forEach((line, i) => group.append(text_(0, (i - (b.lines.length - 1) / 2) * 15 + 4, line, b.small !== undefined ? (i >= b.small ? 'dg-small' : '') : (i && !node.operator ? 'dg-small' : ''))));
    } else if (notation === 'graph') {
      group.append(make('rect', { x: -b.w / 2, y: -b.h / 2, width: b.w, height: b.h, rx: 10, class: 'dg-shape' }));
      b.lines.forEach((line, i) => group.append(text_(0, (i - (b.lines.length - 1) / 2) * 16 + 4, line, i ? 'dg-small' : 'dg-name')));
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

  // The + or − on a parent: + shows the terms under it, − folds them away. It is a button of its own, beside the shape.
  private foldSign(b: Body, notation: Notation): SVGElement | null {
    const under = this.children.get(b.id)?.length ?? 0;
    if (!under) return null;
    const open = this.isOpen(b.id), name = named(b.node!.label);
    const words = `${open ? 'Fold away' : 'Show'} the ${under} ${notation === 'graph' ? `${under === 1 ? 'thing' : 'things'} joined to` : `${under === 1 ? 'term' : 'terms'} under`} ${name}`;
    const [dx, dy] = signPlace(b, notation);
    const group = make('g', { class: `dg-fold${open ? ' dg-open' : ''}`, 'data-fold': b.id, tabindex: 0, role: 'button',
                              'aria-label': words, 'aria-expanded': String(open), transform: `translate(${b.x + dx} ${b.y + dy})` });
    group.append(make('circle', { r: 10, class: 'dg-fold-circle' }), text_(0, 4.5, open ? '\u2212' : '+', 'dg-fold-sign'), titled(words));
    const act = (event: Event) => { event.preventDefault(); event.stopPropagation(); this.toggle(b.id); };
    group.addEventListener('pointerdown', event => event.stopPropagation());
    group.addEventListener('click', act);
    group.addEventListener('keydown', event => { const k = (event as KeyboardEvent).key; if (k === 'Enter' || k === ' ') act(event); });
    return group;
  }

  private focusable(group: SVGElement, iri: string, words: string, options: DiagramOptions, open = () => options.activate(iri)) {
    group.setAttribute('tabindex', '0'); group.setAttribute('role', 'button'); group.setAttribute('aria-label', words);
    group.dataset.iri = iri;
    group.addEventListener('keydown', event => {
      if ((event as KeyboardEvent).key === 'Enter' || (event as KeyboardEvent).key === ' ') { event.preventDefault(); open(); }
    });
    group.addEventListener('click', () => { if (!this.dragging) open(); });
  }

  private dragging = false;
  private draggable(group: SVGElement, b: Body, options: DiagramOptions) {
    group.addEventListener('pointerdown', down => {
      down.stopPropagation();
      this.selected = b.id;
      const start = this.toPicture(down.clientX, down.clientY), from = [b.x, b.y];
      let moved = false;
      const move = (event: PointerEvent) => {
        if (event.pointerId !== down.pointerId || pinching(this.host)) return;
        const at = this.toPicture(event.clientX, event.clientY);
        if (!moved && Math.hypot(at[0] - start[0], at[1] - start[1]) < 4) return;
        moved = true; this.dragging = true;
        b.x = from[0] + at[0] - start[0]; b.y = from[1] + at[1] - start[1];
        group.setAttribute('transform', `translate(${b.x} ${b.y})`);
        const sign = this.svg.querySelector(`[data-fold="${CSS.escape(b.id)}"]`);
        if (sign && this.last) { const [dx, dy] = signPlace(b, this.last.notation); sign.setAttribute('transform', `translate(${b.x + dx} ${b.y + dy})`); }
      };
      const up = () => {
        window.removeEventListener('pointermove', move); window.removeEventListener('pointerup', up); window.removeEventListener('pointercancel', up);
        if (moved) this.dropped(b, options);
        setTimeout(() => { this.dragging = false; }, 0);
      };
      window.addEventListener('pointermove', move); window.addEventListener('pointerup', up); window.addEventListener('pointercancel', up);
    });
    group.addEventListener('focus', () => { this.selected = b.id; });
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

  // The first view: the whole picture when its names can be read at that size, else the part round the focus at the least
  // readable size, so a large ontology opens legible and Fit, or zooming out, shows the rest.
  private untouched = false;
  private fittedWhole = false;
  private fitView(whole = false) {
    this.untouched = true; this.fittedWhole = whole;
    if (!this.bodies.length || !this.extent) { this.view = { x: -200, y: -100, w: 400, h: 200 }; this.applyView(); return; }
    const { left, right, top, bottom } = this.extent;
    // Never drawn much larger than life: a small diagram grows at most by half again, in the middle of the pane.
    const box = this.svg.getBoundingClientRect();
    let w = Math.max(right - left, (box.width || 0) / 1.4), h = Math.max(bottom - top, (box.height || 0) / 1.4);
    let cx = (left + right) / 2, cy = (top + bottom) / 2;
    if (!whole && box.width && this.fitNamed(box)) return;
    const most = (box.width || 0) / READABLE, scale = Math.max(w / Math.max(box.width, 1), h / Math.max(box.height, 1));
    if (!whole && box.width && scale > 1 / READABLE) {
      // Centred between the focus and the terms drawn round it, so its children are in the first view as well as itself.
      const centre = this.bodies.find(b => b.node?.focus);
      w = most; h = (box.height || 0) / READABLE;
      if (centre) {
        const near = this.bodies.filter(b => b.node && b !== centre && (this.placed.get(b.id) === centre.id || (this.parents.get(b.id) ?? []).includes(centre.id)));
        cx = centre.x; cy = centre.y;
        if (near.length) {
          const my = near.reduce((sum, b) => sum + b.y, 0) / near.length;
          cy = clamp((centre.y + my) / 2, centre.y - h / 2 + centre.h, centre.y + h / 2 - centre.h);
        }
      }
    }
    // A picture larger than the pane fills it, and one that is smaller stands in its middle.
    cx = w < right - left ? clamp(cx, left + w / 2, right - w / 2) : (left + right) / 2;
    cy = h < bottom - top ? clamp(cy, top + h / 2, bottom - h / 2) : (top + bottom) / 2;
    this.view = { x: cx - w / 2, y: cy - h / 2, w, h };
    this.applyView();
  }
  // Items an address names together are all in the first view (change 100), clear of what lies over the drawing: the zoom
  // buttons at its right and, at its foot, the strip that says what it shows. The whole picture is shown where its names can
  // be read at that size; else the part that holds the items, drawn smaller where they stand far apart.
  private fitNamed(box: DOMRect): boolean {
    const together = this.bodies.filter(b => b.node?.named || b.edge?.named), centre = this.bodies.find(b => b.node?.focus);
    if (together.length < 2 || (centre && !centre.node!.named)) return false;
    const across = Math.max(box.width - BUTTONS, box.width / 2), down = Math.max(box.height - FOOT, box.height / 2);
    const around = { left: Math.min(...together.map(b => b.x - b.w / 2)) - GAP, right: Math.max(...together.map(b => b.x + b.w / 2)) + GAP,
                     top: Math.min(...together.map(b => b.y - b.h / 2)) - GAP, bottom: Math.max(...together.map(b => b.y + b.h / 2)) + GAP };
    const need = (part: typeof around) => Math.max((part.right - part.left) / across, (part.bottom - part.top) / down, 1 / 1.4);
    const all = need(this.extent!) <= 1 / READABLE, part = all ? this.extent! : around;
    const scale = all ? need(part) : Math.max(need(part), 1 / READABLE);
    this.view = { x: (part.left + part.right) / 2 - across * scale / 2, y: (part.top + part.bottom) / 2 - down * scale / 2, w: box.width * scale, h: box.height * scale };
    this.applyView();
    return true;
  }
  private applyView() {
    this.svg.setAttribute('viewBox', `${this.view.x} ${this.view.y} ${this.view.w} ${this.view.h}`);
    const { width, height } = this.svg.getBoundingClientRect();
    if (!width || !height || !this.extent) return;
    this.box = { width, height };
    const scale = this.scale(), px = (v: number) => v / scale, { left, right, top, bottom } = this.extent;
    const cx = this.view.x + this.view.w / 2, cy = this.view.y + this.view.h / 2;
    this.bars.show({ left: px(left), right: px(right), top: px(top), bottom: px(bottom) },
                   { left: px(cx) - width / 2, right: px(cx) + width / 2, top: px(cy) - height / 2, bottom: px(cy) + height / 2 });
  }
  /** Move the window over the picture by so many screen pixels; its middle never leaves the picture, so it is never lost. */
  pan(dx: number, dy: number) {
    const scale = this.scale(), { w, h } = this.view, e = this.extent;
    let cx = this.view.x + w / 2, cy = this.view.y + h / 2;
    const within = (v: number, by: number, low: number, high: number) => clamp(v + by, Math.min(low, v), Math.max(high, v));
    cx = e ? within(cx, dx * scale, e.left, e.right) : cx + dx * scale;
    cy = e ? within(cy, dy * scale, e.top, e.bottom) : cy + dy * scale;
    this.untouched = false;
    this.view = { x: cx - w / 2, y: cy - h / 2, w, h };
    this.applyView();
  }
  private toPicture(cx: number, cy: number): [number, number] {
    const box = this.svg.getBoundingClientRect();
    const scale = Math.max(this.view.w / Math.max(box.width, 1), this.view.h / Math.max(box.height, 1));
    const ox = this.view.x - (box.width * scale - this.view.w) / 2, oy = this.view.y - (box.height * scale - this.view.h) / 2;
    return [ox + (cx - box.left) * scale, oy + (cy - box.top) * scale];
  }

  // Scrolling moves the picture and a pinch zooms round the pointer (gestures.ts); + and − zoom round the shape last pointed at.
  private wirePanZoom() {
    gestures(this.host, {
      pan: (dx, dy) => this.pan(dx, dy),
      zoomAt: (times, clientX, clientY) => {
        const [px, py] = this.toPicture(clientX, clientY), k = 1 / times;
        this.untouched = false;
        this.view = { x: px - (px - this.view.x) * k, y: py - (py - this.view.y) * k, w: this.view.w * k, h: this.view.h * k };
        this.applyView();
      },
    }, target => !this.svg.contains(target));
    this.host.addEventListener('keydown', event => {
      if (event.ctrlKey || event.metaKey) return;
      if (event.key === '+' || event.key === '=') { event.preventDefault(); this.zoom(1 / ZOOM); }
      else if (event.key === '-' || event.key === '_') { event.preventDefault(); this.zoom(ZOOM); }
    });
  }

  /** Draw the whole picture in view again. */
  fit() { this.fitView(true); }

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
      const item = el('li', { 'data-id': node.id, class: node.focus ? 'dg-twin-focus' : '' }, iri ? opener(words + marked, () => options.activate(iri)) : words);
      const under = this.children.get(node.id)?.length ?? 0;
      if (under) {
        const open = this.isOpen(node.id);
        const fold = el('button', { type: 'button', class: 'linklike dg-twin-fold', 'data-fold': node.id, 'aria-expanded': String(open) },
                        `${open ? 'Fold away' : 'Show'} the ${under} ${notation === 'graph' ? `${under === 1 ? 'thing' : 'things'} joined to` : `${under === 1 ? 'term' : 'terms'} under`} it`);
        fold.addEventListener('click', () => { this.toggle(node.id); (this.twin.querySelector(`[data-fold="${CSS.escape(node.id)}"]`) as HTMLElement | null)?.focus(); });
        item.append(' ', fold);
      }
      terms.append(item);
    }
    const lines = el('ul', { class: 'dg-lines-text' });
    for (const edge of diagram.edges) {
      const words = edgeWords(edge, nodes) + (notation === 'uml' && EDGE_STEREOTYPE[edge.kind] ? `, \u00AB${EDGE_STEREOTYPE[edge.kind]}\u00BB` : '');
      const iri = edge.iri;
      lines.append(el('li', { 'data-edge': edge.id }, iri ? opener(words, () => (options.follow ? options.follow(edge) : options.activate(iri))) : words));
    }
    this.twin.append(
      el('h3', {}, plural(diagram.nodes.length, notation === 'graph' ? 'thing' : 'term')), terms,
      el('h3', {}, plural(diagram.edges.length, notation === 'graph' ? 'relationship' : 'line')), lines,
      ...(this.folded ? [el('p', { class: 'note dg-folded' }, notation === 'graph'
        ? `${plural(this.folded, 'more thing')} ${this.folded === 1 ? 'is' : 'are'} folded away behind a thing ${this.folded === 1 ? 'it is' : 'they are'} joined to; show them with its button.`
        : `${this.folded} more ${this.folded === 1 ? 'term is' : 'terms are'} folded away under a parent; show them with its button.`)] : []),
      ...(diagram.complete ? [] : [el('p', { class: 'note' }, `Only the ${diagram.limit} ${notation === 'graph' ? 'things' : 'terms'} nearest the focus are drawn. Open one to draw round it.`)]));
  }
}

function opener(words: string, open: () => void): HTMLButtonElement {
  const button = el('button', { type: 'button', class: 'linklike' }, words);
  button.addEventListener('click', open);
  return button;
}

// Where a parent's + or − sits: on the rim of a VOWL circle, up and to the right, or on the top right corner of a box.
// Break a name into lines no wider than most, at spaces, keeping at most a number of lines; the last is cut short if it must be.
function wrap(text: string, most: number, count: number): string[] {
  const words = text.split(/\s+/).filter(Boolean), lines: string[] = [];
  for (const word of words) {
    const last = lines[lines.length - 1];
    if (last !== undefined && width(`${last} ${word}`) <= most) lines[lines.length - 1] = `${last} ${word}`;
    else lines.push(word);
  }
  if (!lines.length) return [text];
  if (lines.length > count) lines.splice(count - 1, lines.length, lines.slice(count - 1).join(' '));
  return lines.map(l => fit(l, most + 30));
}

function signPlace(b: Body, notation: Notation): [number, number] {
  if (notation === 'vowl' && b.round) { const r = b.w / 2; return [r * 0.72, -r * 0.72]; }
  return [b.w / 2, -b.h / 2];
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
