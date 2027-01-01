// The focus view as a picture: the focus at the centre and the terms round it on a circle, parents from the top,
// outgoing relations to the right, children below and incoming relations to the left. Labels that would touch push
// each other apart, so no two overlap, and a person can drag any term to a new place while the others make room.
// Lines are drawn on the GPU with WebGL (with a 2D canvas when WebGL is unavailable); labels are ordinary buttons laid
// over the canvas, so every term can be reached by keyboard and is read as text. The text twin in main.ts is built
// from the same list of nodes, so the two never disagree.

import { el, clear } from './dom';
import { isDark, lookColour, THEME_CHANGED } from './theme';
import type { Element } from './api';

export interface RingNode {
  key: string; label: string; detail: string; side: 'centre' | 'up' | 'down' | 'left' | 'right';
  kind: 'focus' | 'term' | 'group' | 'more'; activate: () => void;
  /** The person's own colour for the term (change 053), as #rrggbb; the text twin says it in words. */
  colour?: string;
  /** An item the address names (change 100): outlined, and said to be marked. */
  named?: boolean;
  /** The VOWL 2 element the term is drawn as (change 056): its fill and shape come from the notation. */
  element?: Element | null;
  /** The link that joins the term to the focus (change 056), drawn as VOWL draws a property: a label on the line between them. */
  via?: Via;
  /** Drawn with a dashed line, as VOWL draws "Subclass of" (change 056). */
  dashed?: boolean;
}
export interface Via { label: string; detail: string; element?: Element | null; activate: () => void }

/** The key of the label a link is drawn with, the same in the picture and in the text twin. */
export const viaKey = (node: RingNode) => `${node.key}~via`;
/** What each VOWL element is called in words, so the colour is never the only sign of it (WCAG 1.4.1). */
export const ELEMENT_WORDS: Record<Element, string> = {
  class: 'class', 'rdfs-class': 'RDF Schema class', external: 'external class', thing: 'Thing, any class', deprecated: 'deprecated',
  datatype: 'datatype', literal: 'literal', 'object-property': 'object link', 'datatype-property': 'data link', 'rdf-property': 'RDF property',
  'annotation-property': 'annotation', concept: 'concept', scheme: 'concept scheme', shape: 'shape', item: 'item',
};

/** Where a node is kept when the person moves it: its side and what it shows, which stay the same when the page opens again. */
export const pinKey = (node: RingNode) => `${node.side} ${node.detail}`;

const COLOURS: Record<RingNode['kind'], [number, number, number]> = {
  focus: [0.761, 0.255, 0.047], term: [0.71, 0.69, 0.66], group: [0.29, 0.149, 0.376], more: [0.6, 0.58, 0.55],
};
// In the dark theme (change 069) the dots and lines are lighter, so each stays at 3:1 or more against the dark ground.
const DARK_COLOURS: Record<RingNode['kind'], [number, number, number]> = {
  focus: [0.761, 0.255, 0.047], term: [0.55, 0.52, 0.58], group: [0.83, 0.71, 0.92], more: [0.62, 0.59, 0.65],
};
const INK = [0.32, 0.3, 0.27, 1], DARK_INK = [0.62, 0.59, 0.66, 1];
export function ringColours() {
  // In a host's look (change 103) the focus and the groups wear its accent, and the rest the quietest text it can read.
  const accent = lookColour('gold'), quiet = lookColour('faint');
  if (accent && quiet) return { dots: { focus: accent, term: quiet, group: accent, more: quiet }, ink: [...quiet, 1] };
  return isDark() ? { dots: DARK_COLOURS, ink: DARK_INK } : { dots: COLOURS, ink: INK };
}

// Where each side's terms start around the circle: parents above, outgoing relations to the right, children below and
// incoming relations to the left, so the reading order of the text twin goes round the picture clockwise.
const ORDER: RingNode['side'][] = ['up', 'right', 'down', 'left'];
const GAP = 8;            // the least space kept between two labels, in pixels
const EDGE = 10;          // the least space kept between a label and the edge of the picture
const STEP = 16;          // how far Alt and an arrow key move a label

// A body is one label in the picture. A link's label (`end` set) sits on the line between the focus and the term it joins.
interface Body { node: RingNode; label: HTMLElement; w: number; h: number; x: number; y: number; tx: number; ty: number; pinned: boolean;
                 via?: Body; end?: Body }

export class RingView {
  private canvas: HTMLCanvasElement;
  private labels: HTMLElement;
  private gl: WebGLRenderingContext | null;
  private program: WebGLProgram | null = null;
  private bodies: Body[] = [];
  private size = { width: 0, height: 0 };
  private dragged = false;
  private saved: Record<string, [number, number]> = {};
  /** Told the terms the person has moved, as fractions of the picture, each time one moves (change 053). */
  onMoved: (pins: Record<string, [number, number]>) => void = () => undefined;

  constructor(private host: HTMLElement) {
    this.canvas = el('canvas', { class: 'ring-canvas', 'aria-hidden': 'true' });
    this.labels = el('div', { class: 'ring-labels', role: 'group', 'aria-label': 'Focus view', 'aria-describedby': 'ring-hint' });
    const hint = el('p', { id: 'ring-hint', class: 'visually-hidden' },
                    'Each term is a button. Drag a term, or press Alt with an arrow key, to move it; the others make room.');
    host.append(this.canvas, this.labels, hint);
    document.addEventListener(THEME_CHANGED, () => { if (this.bodies.length && this.size.width) this.paint(); });
    this.gl = this.canvas.getContext('webgl', { antialias: true, preserveDrawingBuffer: true });
    if (this.gl) this.program = this.compile(this.gl);
    host.dataset.renderer = this.gl ? 'webgl' : '2d';
    new ResizeObserver(() => this.draw()).observe(host);
  }

  show(nodes: RingNode[], saved: Record<string, [number, number]> = {}) {
    this.saved = saved;
    clear(this.labels);
    const make = (node: RingNode, key: string, extra = ''): Body => {
      // The element is said in the button's name, after the label it shows, so the colour is never the only sign of it.
      const label = el('button', { class: `ring-node ring-${node.kind} ring-${node.side}${node.element ? ` vowl vowl-${node.element}` : ''}${extra}`,
                                   type: 'button', title: node.detail, 'data-key': key,
                                   ...(node.element || node.named ? { 'aria-label': `${node.label}${node.element ? `, ${ELEMENT_WORDS[node.element]}` : ''}${node.named ? ', marked' : ''}` } : {}) }, node.label);
      if (node.named) label.classList.add('named');
      if (node.kind === 'focus') label.setAttribute('aria-current', 'true');
      if (node.colour) { label.classList.add('marked'); label.style.setProperty('--mark', node.colour); }
      this.labels.append(label);
      const body: Body = { node, label, w: 0, h: 0, x: 0, y: 0, tx: 0, ty: 0, pinned: false };
      this.wire(body);
      return body;
    };
    this.bodies = [];
    for (const node of nodes) {
      const body = make(node, node.key);
      this.bodies.push(body);
      if (node.via) {
        const v = node.via;
        const via = make({ key: viaKey(node), label: v.label, detail: v.detail, side: node.side, kind: 'term', activate: v.activate, element: v.element },
                         viaKey(node), ' ring-via');
        via.end = body; body.via = via;
        this.bodies.push(via);
      }
    }
    this.size = { width: 0, height: 0 };
    this.draw();
  }

  /** Put every term back where the layout first placed it. */
  reset() {
    for (const body of this.bodies) body.pinned = false;
    this.saved = {};
    this.size = { width: 0, height: 0 };
    this.draw();
  }

  // Dragging with a pointer, or Alt and an arrow key: the moved term stays where it is put and the others make room.
  private wire(body: Body) {
    const label = body.label;
    let start: { x: number; y: number; bx: number; by: number } | null = null;
    label.addEventListener('pointerdown', event => {
      if (event.button !== 0) return;
      start = { x: event.clientX, y: event.clientY, bx: body.x, by: body.y };
      this.dragged = false;
      label.setPointerCapture(event.pointerId);
    });
    label.addEventListener('pointermove', event => {
      if (!start) return;
      const dx = event.clientX - start.x, dy = event.clientY - start.y;
      if (!this.dragged && Math.hypot(dx, dy) < 5) return;
      this.dragged = true;
      label.classList.add('dragging');
      this.moveTo(body, start.bx + dx, start.by + dy);
    });
    const end = () => { start = null; label.classList.remove('dragging'); };
    label.addEventListener('pointerup', end);
    label.addEventListener('pointercancel', end);
    label.addEventListener('click', event => {
      if (this.dragged) { event.preventDefault(); event.stopImmediatePropagation(); this.dragged = false; return; }
      body.node.activate();
    });
    label.addEventListener('keydown', event => {
      const moves: Record<string, [number, number]> = { ArrowLeft: [-STEP, 0], ArrowRight: [STEP, 0], ArrowUp: [0, -STEP], ArrowDown: [0, STEP] };
      const move = moves[event.key];
      if (!event.altKey || !move) return;
      event.preventDefault();
      this.moveTo(body, body.x + move[0], body.y + move[1]);
    });
  }

  private moveTo(body: Body, x: number, y: number) {
    const { width, height } = this.size;
    body.x = clamp(x, body.w / 2 + EDGE, width - body.w / 2 - EDGE);
    body.y = clamp(y, body.h / 2 + EDGE, height - body.h / 2 - EDGE);
    body.pinned = true;
    if (body.via && !body.via.pinned) this.onLine(body.via);
    this.settle(400);
    this.paint();
    const { width: w, height: h } = this.size, pins: Record<string, [number, number]> = {};
    for (const b of this.bodies) if (b.pinned && b.node.kind !== 'focus' && !b.end)
      pins[pinKey(b.node)] = [Math.round((b.x / w) * 1e4) / 1e4, Math.round((b.y / h) * 1e4) / 1e4];
    this.onMoved(pins);
  }

  draw() {
    const width = this.host.clientWidth, height = this.host.clientHeight;
    if (!width || !height) return;
    if (width !== this.size.width || height !== this.size.height) this.layout(width, height);
    this.paint();
  }

  // The radial layout: the focus at the centre and every other term on a circle round it, in one ring or, when the
  // labels need more room than one ring has, two rings taken in turn; then labels that still touch push each other apart.
  private layout(width: number, height: number) {
    const old = this.size;
    this.size = { width, height };
    for (const body of this.bodies) {
      body.label.style.maxWidth = `${Math.min(220, Math.max(90, width / 4))}px`;
      body.w = body.label.offsetWidth; body.h = body.label.offsetHeight;
    }
    const cx = width / 2, cy = height / 2;
    const around = ORDER.flatMap(side => this.bodies.filter(b => b.node.side === side && !b.end));
    const centre = this.bodies.find(b => b.node.side === 'centre');
    if (centre) { centre.x = centre.tx = cx; centre.y = centre.ty = cy; centre.pinned = true; }
    const count = around.length;
    const step = (Math.PI * 2) / Math.max(1, count);
    // Evenly round the circle in reading order, turned so that each side's terms sit as near as they can to their own
    // direction: the turn is the mean, weighted by how many terms each side has, of how far each side is from its own.
    const ideal: Record<string, number> = { up: -Math.PI / 2, right: 0, down: Math.PI / 2, left: Math.PI };
    let sx = 0, sy = 0, at = 0;
    for (const side of ORDER) {
      const own = around.filter(b => b.node.side === side).length;
      if (!own) continue;
      const middle = (at + (own - 1) / 2) * step;
      sx += own * Math.cos(ideal[side] - middle); sy += own * Math.sin(ideal[side] - middle);
      at += own;
    }
    const turn = count ? Math.atan2(sy, sx) : 0;
    const angles = around.map((_, i) => turn + i * step);
    // The room each label needs along the circle, at its own angle: its width where the circle runs across, its height where it runs down.
    const need = around.reduce((sum, b, i) => sum + Math.abs(Math.sin(angles[i])) * (b.w + GAP) + Math.abs(Math.cos(angles[i])) * (b.h + GAP), 0);
    const widest = Math.max(0, ...around.map(b => b.w)), tallest = Math.max(0, ...around.map(b => b.h));
    const rx = Math.max(60, width / 2 - widest / 2 - EDGE), ry = Math.max(60, height / 2 - tallest / 2 - EDGE);
    const fits = need / (Math.PI * 2) <= Math.min(rx, ry) * 0.92;
    around.forEach((body, i) => {
      const scale = fits || i % 2 === 0 ? 1 : 0.6;
      const reach = fits ? Math.max(0.55, Math.min(0.92, need / (Math.PI * 2) / Math.min(rx, ry))) : 1;
      body.tx = cx + Math.cos(angles[i]) * rx * reach * scale;
      body.ty = cy + Math.sin(angles[i]) * ry * reach * scale;
      if (body.pinned && old.width) {
        body.x = clamp(cx + (body.x - old.width / 2), body.w / 2 + EDGE, width - body.w / 2 - EDGE);
        body.y = clamp(cy + (body.y - old.height / 2), body.h / 2 + EDGE, height - body.h / 2 - EDGE);
      } else if (!old.width && this.saved[pinKey(body.node)]) {
        // A term the person moved before stays where they put it, in a window of any size.
        const [fx, fy] = this.saved[pinKey(body.node)];
        body.x = clamp(fx * width, body.w / 2 + EDGE, width - body.w / 2 - EDGE);
        body.y = clamp(fy * height, body.h / 2 + EDGE, height - body.h / 2 - EDGE);
        body.pinned = true;
      } else { body.x = body.tx; body.y = body.ty; body.pinned = false; }
    });
    for (const via of this.bodies) if (via.end) { via.pinned = false; this.onLine(via); }
    this.settle(400);
  }

  // A link's label goes half way along the line from the focus to the term it joins, as VOWL draws a property.
  private onLine(via: Body) {
    const centre = this.bodies.find(b => b.node.side === 'centre'), end = via.end!;
    const cx = centre ? centre.x : this.size.width / 2, cy = centre ? centre.y : this.size.height / 2;
    via.x = via.tx = (cx + end.x) / 2; via.y = via.ty = (cy + end.y) / 2;
  }

  // Relax, and where the picture is too small for the labels to stand apart, narrow them a step at a time and relax
  // again, so that labels are cut shorter (their full text stays in the title and the text twin) rather than overlap.
  private settle(rounds: number) {
    this.relax(rounds);
    for (let tries = 0; tries < 8; tries++) {
      const touching = this.touching();
      if (!touching.size) break;
      for (const body of touching) {
        if (body.node.kind === 'focus') continue;
        body.label.style.maxWidth = `${Math.max(56, Math.floor(body.w * 0.88))}px`;
        body.w = body.label.offsetWidth; body.h = body.label.offsetHeight;
      }
      this.relax(rounds);
    }
  }

  // The labels that still overlap another.
  private touching(): Set<Body> {
    const all = this.bodies, found = new Set<Body>();
    for (let i = 0; i < all.length; i++) for (let j = i + 1; j < all.length; j++) {
      const a = all[i], b = all[j];
      if ((a.w + b.w) / 2 - Math.abs(a.x - b.x) > 1 && (a.h + b.h) / 2 - Math.abs(a.y - b.y) > 1) { found.add(a); found.add(b); }
    }
    return found;
  }

  // Push apart every pair of labels that overlap, along the axis where they overlap least, and draw each free label
  // gently back towards its place on the circle; pinned labels do not move.
  private relax(rounds: number) {
    const all = this.bodies;
    for (let round = 0; round < rounds; round++) {
      let moved = false;
      for (let i = 0; i < all.length; i++) for (let j = i + 1; j < all.length; j++) {
        const a = all[i], b = all[j];
        const ox = (a.w + b.w) / 2 + GAP - Math.abs(a.x - b.x), oy = (a.h + b.h) / 2 + GAP - Math.abs(a.y - b.y);
        if (ox <= 0 || oy <= 0 || (a.pinned && b.pinned)) continue;
        moved = true;
        const share = a.pinned ? [0, 1] : b.pinned ? [1, 0] : [0.5, 0.5];
        const axis = ox < oy ? 'x' : 'y', size = axis === 'x' ? 'w' : 'h', overlap = Math.min(ox, oy);
        const d = (a[axis] < b[axis] || (a[axis] === b[axis] && i < j) ? -1 : 1) * overlap;
        a[axis] += d * share[0]; b[axis] -= d * share[1];
        this.keepInside(a); this.keepInside(b);
        // When the edge of the picture stops one of the two, the other takes the whole step.
        const left = (a[size] + b[size]) / 2 + GAP - Math.abs(a[axis] - b[axis]);
        if (left > 0.5) {
          const mover = !b.pinned ? b : a, sign = mover === b ? (b[axis] >= a[axis] ? 1 : -1) : (a[axis] >= b[axis] ? 1 : -1);
          mover[axis] += sign * left; this.keepInside(mover);
          // Still stopped by the edge: step aside the other way instead.
          const other = axis === 'x' ? 'y' : 'x', otherSize = axis === 'x' ? 'h' : 'w';
          const across = (a[otherSize] + b[otherSize]) / 2 + GAP - Math.abs(a[other] - b[other]);
          const still = (a[size] + b[size]) / 2 + GAP - Math.abs(a[axis] - b[axis]);
          if (still > 0.5 && across > 0) {
            const away = mover === b ? (b[other] >= a[other] ? 1 : -1) : (a[other] >= b[other] ? 1 : -1);
            mover[other] += away * across; this.keepInside(mover);
          }
        }
      }
      for (const body of all) {
        if (!body.pinned && round < rounds / 2) { body.x += (body.tx - body.x) * 0.02; body.y += (body.ty - body.y) * 0.02; }
        this.keepInside(body);
      }
      if (!moved && round >= rounds / 2) break;
    }
  }

  private keepInside(body: Body) {
    const { width, height } = this.size;
    body.x = clamp(body.x, body.w / 2 + EDGE, width - body.w / 2 - EDGE);
    body.y = clamp(body.y, body.h / 2 + EDGE, height - body.h / 2 - EDGE);
  }

  private paint() {
    const { width, height } = this.size;
    const ratio = window.devicePixelRatio || 1;
    this.canvas.width = Math.round(width * ratio); this.canvas.height = Math.round(height * ratio);
    this.canvas.style.width = `${width}px`; this.canvas.style.height = `${height}px`;
    const centre = this.bodies.find(b => b.node.kind === 'focus');
    const points: number[] = [], lines: number[] = [];
    const { dots, ink } = ringColours();
    for (const body of this.bodies) {
      body.label.style.left = `${body.x - body.w / 2}px`; body.label.style.top = `${body.y - body.h / 2}px`;
      points.push(body.x * ratio, body.y * ratio, ...(body.node.colour ? rgb(body.node.colour) : dots[body.node.kind]),
                  body.node.kind === 'focus' ? 16 * ratio : 8 * ratio);
      if (!centre || body === centre || body.end) continue;
      // A term joined by a link is drawn through the link's label; a subclass line is dashed, as VOWL draws it.
      const stops = body.via ? [centre, body.via, body] : [centre, body];
      for (let i = 1; i < stops.length; i++)
        line(lines, stops[i - 1].x * ratio, stops[i - 1].y * ratio, stops[i].x * ratio, stops[i].y * ratio, body.node.dashed ? 8 * ratio : 0, ink);
    }
    if (this.gl && this.program) this.drawGL(this.gl, this.program, points, lines);
    else this.draw2d(points, lines);
  }

  private compile(gl: WebGLRenderingContext): WebGLProgram | null {
    const vertex = `attribute vec2 p; attribute vec3 c; attribute float s; uniform vec2 size; varying vec3 v;
      void main() { gl_Position = vec4(p / size * 2.0 - 1.0, 0.0, 1.0); gl_Position.y = -gl_Position.y; gl_PointSize = s; v = c; }`;
    const fragment = `precision mediump float; varying vec3 v; uniform float round;
      void main() { if (round > 0.5) { vec2 d = gl_PointCoord - 0.5; if (dot(d, d) > 0.25) discard; } gl_FragColor = vec4(v, 1.0); }`;
    const shader = (type: number, source: string) => {
      const made = gl.createShader(type)!; gl.shaderSource(made, source); gl.compileShader(made); return made;
    };
    const program = gl.createProgram()!;
    gl.attachShader(program, shader(gl.VERTEX_SHADER, vertex));
    gl.attachShader(program, shader(gl.FRAGMENT_SHADER, fragment));
    gl.linkProgram(program);
    return gl.getProgramParameter(program, gl.LINK_STATUS) ? program : null;
  }

  private drawGL(gl: WebGLRenderingContext, program: WebGLProgram, points: number[], lines: number[]) {
    gl.viewport(0, 0, this.canvas.width, this.canvas.height);
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.useProgram(program);
    gl.uniform2f(gl.getUniformLocation(program, 'size'), this.canvas.width, this.canvas.height);
    const buffer = gl.createBuffer();
    const bind = (data: number[]) => {
      gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STREAM_DRAW);
      const stride = 6 * 4;
      for (const [name, size, offset] of [['p', 2, 0], ['c', 3, 8], ['s', 1, 20]] as const) {
        const at = gl.getAttribLocation(program, name);
        gl.enableVertexAttribArray(at); gl.vertexAttribPointer(at, size, gl.FLOAT, false, stride, offset);
      }
    };
    gl.uniform1f(gl.getUniformLocation(program, 'round'), 0);
    bind(lines); gl.drawArrays(gl.LINES, 0, lines.length / 6);
    gl.uniform1f(gl.getUniformLocation(program, 'round'), 1);
    bind(points); gl.drawArrays(gl.POINTS, 0, points.length / 6);
    gl.deleteBuffer(buffer);
  }

  private draw2d(points: number[], lines: number[]) {
    const context = this.canvas.getContext('2d');
    if (!context) return;
    context.clearRect(0, 0, this.canvas.width, this.canvas.height);
    for (let i = 0; i < lines.length; i += 12) {
      context.strokeStyle = `rgb(${lines[i + 2] * 255},${lines[i + 3] * 255},${lines[i + 4] * 255})`;
      context.beginPath(); context.moveTo(lines[i], lines[i + 1]); context.lineTo(lines[i + 6], lines[i + 7]); context.stroke();
    }
    for (let i = 0; i < points.length; i += 6) {
      context.fillStyle = `rgb(${points[i + 2] * 255},${points[i + 3] * 255},${points[i + 4] * 255})`;
      context.beginPath(); context.arc(points[i], points[i + 1], points[i + 5] / 2, 0, Math.PI * 2); context.fill();
    }
  }
}

// A line from one point to another as pairs of points for gl.LINES, broken into dashes as long as `dash` when it is not 0.
function line(out: number[], x1: number, y1: number, x2: number, y2: number, dash: number, ink: number[]) {
  const length = Math.hypot(x2 - x1, y2 - y1);
  if (!dash || length < dash * 2) { out.push(x1, y1, ...ink, x2, y2, ...ink); return; }
  for (let at = 0; at < length; at += dash * 2) {
    const to = Math.min(length, at + dash);
    out.push(x1 + ((x2 - x1) * at) / length, y1 + ((y2 - y1) * at) / length, ...ink,
             x1 + ((x2 - x1) * to) / length, y1 + ((y2 - y1) * to) / length, ...ink);
  }
}

function clamp(value: number, low: number, high: number): number {
  return high < low ? (low + high) / 2 : Math.max(low, Math.min(high, value));
}

function rgb(hex: string): [number, number, number] {
  const n = parseInt(hex.slice(1), 16);
  return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
}
