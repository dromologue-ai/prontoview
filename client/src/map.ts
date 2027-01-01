// The map: one level of the hierarchy as a squarified treemap, each tile sized by how many terms lie under it, drawn on
// the GPU. Dragging or scrolling pans and a pinch zooms; opening a tile shows the level inside it (semantic zoom). Only tiles
// large enough to read get a label button; every tile is listed in the text twin, which is built from the same layout.

import { el, clear } from './dom';
import { gestures, ScrollBars } from './gestures';
import { isDark, lookColour, THEME_CHANGED } from './theme';

export interface Tile { iri: string; label: string; size: number; children: number }
interface Placed extends Tile { x: number; y: number; w: number; h: number }

// Light tints of the site's orange, plum and warm grey, so the tiles sit quietly on the white ground and the labels stay readable.
const PALETTE: [number, number, number][] = [[0.992, 0.906, 0.851], [0.937, 0.906, 0.953], [0.949, 0.937, 0.922], [0.98, 0.86, 0.78],
                                             [0.898, 0.859, 0.929], [0.918, 0.906, 0.89]];
// In the dark theme (change 069), deep tints of the same three, so the map is no light surface on a dark page.
const DARK_PALETTE: [number, number, number][] = [[0.24, 0.15, 0.11], [0.2, 0.15, 0.25], [0.19, 0.18, 0.2], [0.3, 0.17, 0.11],
                                                  [0.24, 0.18, 0.29], [0.22, 0.21, 0.23]];
// In a host's look (change 103) the six tints are its panel, tinted with its accent and its text.
export function mapPalette() {
  const tiles = PALETTE.map((_, i) => lookColour(`look-tile-${i + 1}`));
  return tiles.every(t => t) ? tiles as typeof PALETTE : isDark() ? DARK_PALETTE : PALETTE;
}

function squarify(items: Tile[], x: number, y: number, w: number, h: number): Placed[] {
  const total = items.reduce((sum, item) => sum + item.size, 0) || 1;
  const scaled = items.map(item => ({ item, area: (item.size / total) * w * h }));
  const placed: Placed[] = [];
  let row: typeof scaled = [];
  const worst = (row: typeof scaled, side: number) => {
    const sum = row.reduce((s, r) => s + r.area, 0);
    const max = Math.max(...row.map(r => r.area)), min = Math.min(...row.map(r => r.area));
    return Math.max((side * side * max) / (sum * sum), (sum * sum) / (side * side * min));
  };
  const layRow = () => {
    const sum = row.reduce((s, r) => s + r.area, 0);
    if (w >= h) {
      const width = sum / h; let top = y;
      for (const r of row) { const height = r.area / width; placed.push({ ...r.item, x, y: top, w: width, h: height }); top += height; }
      x += width; w -= width;
    } else {
      const height = sum / w; let left = x;
      for (const r of row) { const width = r.area / height; placed.push({ ...r.item, x: left, y, w: width, h: height }); left += width; }
      y += height; h -= height;
    }
    row = [];
  };
  for (const entry of scaled) {
    const side = Math.min(w, h);
    if (row.length && worst([...row, entry], side) > worst(row, side)) layRow();
    row.push(entry);
  }
  if (row.length) layRow();
  return placed;
}

export class MapView {
  private canvas: HTMLCanvasElement;
  private labels: HTMLElement;
  private gl: WebGLRenderingContext | null;
  private program: WebGLProgram | null = null;
  private placed: Placed[] = [];
  private zoom = 1; private panX = 0; private panY = 0;
  private bars: ScrollBars;
  frames = 0;

  constructor(private host: HTMLElement, private twin: HTMLElement, private open: (tile: Tile) => void,
              private focusOn: (tile: Tile) => void) {
    this.canvas = el('canvas', { class: 'map-canvas', 'aria-hidden': 'true' });
    this.labels = el('div', { class: 'map-labels', role: 'group', 'aria-label': 'Map' });
    host.append(this.canvas, this.labels);
    this.gl = this.canvas.getContext('webgl', { antialias: false });
    if (this.gl) this.program = this.compile(this.gl);
    host.dataset.renderer = this.gl ? 'webgl' : '2d';
    document.addEventListener(THEME_CHANGED, () => { if (this.placed.length) { this.upload(); this.draw(); } });
    new ResizeObserver(() => this.layout()).observe(host);
    this.bars = new ScrollBars(host, (dx, dy) => this.move(dx, dy));
    gestures(host, { pan: (dx, dy) => this.move(dx, dy), zoomAt: (times, x, y) => {
      const box = host.getBoundingClientRect();
      this.zoomAt(times, x - box.left, y - box.top);
    } }, target => !!target.closest('button'));
    host.addEventListener('keydown', event => {
      if (event.ctrlKey || event.metaKey) return;
      if (event.key === '+' || event.key === '=') { event.preventDefault(); this.zoomBy(1.5); }
      else if (event.key === '-' || event.key === '_') { event.preventDefault(); this.zoomBy(1 / 1.5); }
    });
  }

  // The whole map fills its pane, so it is never drawn smaller than that, nor moved past its own edge.
  private zoomAt(times: number, x: number, y: number) {
    const zoom = Math.max(1, this.zoom * times), k = zoom / this.zoom;
    this.panX = x - (x - this.panX) * k; this.panY = y - (y - this.panY) * k; this.zoom = zoom;
    this.move(0, 0);
  }
  /** Enlarge or shrink the map round its middle. */
  zoomBy(times: number) { this.zoomAt(times, this.host.clientWidth / 2, this.host.clientHeight / 2); }
  /** Draw the whole map again. */
  fit() { this.zoom = 1; this.panX = 0; this.panY = 0; this.draw(); }
  private move(dx: number, dy: number) {
    const w = this.host.clientWidth, h = this.host.clientHeight;
    this.panX = Math.min(0, Math.max(w - w * this.zoom, this.panX - dx));
    this.panY = Math.min(0, Math.max(h - h * this.zoom, this.panY - dy));
    this.draw();
  }

  private items: Tile[] = [];
  /** The items an address names (change 100): each of their tiles is outlined and said to be marked. */
  private named = new Set<string>();
  show(items: Tile[], named: Set<string> = new Set()) { this.items = items; this.named = named; this.zoom = 1; this.panX = 0; this.panY = 0; this.layout(); this.renderTwin(); }

  pan(dx: number, dy: number) { this.panX += dx; this.panY += dy; this.draw(); }

  private layout() {
    const w = this.host.clientWidth, h = this.host.clientHeight;
    if (!w || !h) return;
    this.placed = squarify(this.items.filter(i => i.size > 0), 0, 0, w, h);
    this.upload();
    this.move(0, 0);
  }

  private renderTwin() {
    clear(this.twin);
    const list = el('ol', { class: 'map-twin' });
    for (const tile of this.items) {
      const open = el('button', { type: 'button', 'data-iri': tile.iri }, tile.label);
      open.addEventListener('click', () => (tile.children ? this.open(tile) : this.focusOn(tile)));
      list.append(el('li', {}, open, ` ${tile.size.toLocaleString('en-GB')} term${tile.size === 1 ? '' : 's'}${this.named.has(tile.iri) ? ', marked' : ''}`));
    }
    this.twin.append(el('h3', {}, 'Map as text'), list);
  }

  private vertices: Float32Array = new Float32Array(0);
  private buffer: WebGLBuffer | null = null;

  // Tile corners in layout space, built once per layout; panning and zooming only change two uniforms.
  private upload() {
    const data = new Float32Array(this.placed.length * 6 * 5);
    let at = 0;
    this.placed.forEach((tile, index) => {
      const x0 = tile.x, y0 = tile.y, x1 = tile.x + Math.max(0.5, tile.w - 1.5), y1 = tile.y + Math.max(0.5, tile.h - 1.5);
      const palette = mapPalette();
      const [r, g, b] = palette[index % palette.length];
      for (const [px, py] of [[x0, y0], [x1, y0], [x0, y1], [x0, y1], [x1, y0], [x1, y1]]) {
        data[at++] = px; data[at++] = py; data[at++] = r; data[at++] = g; data[at++] = b;
      }
    });
    this.vertices = data;
    if (this.gl) {
      if (!this.buffer) this.buffer = this.gl.createBuffer();
      this.gl.bindBuffer(this.gl.ARRAY_BUFFER, this.buffer);
      this.gl.bufferData(this.gl.ARRAY_BUFFER, data, this.gl.STATIC_DRAW);
    }
  }

  draw() {
    const w = this.host.clientWidth, h = this.host.clientHeight;
    if (!w || !h) return;
    const ratio = window.devicePixelRatio || 1;
    if (this.canvas.width !== Math.round(w * ratio) || this.canvas.height !== Math.round(h * ratio)) {
      this.canvas.width = Math.round(w * ratio); this.canvas.height = Math.round(h * ratio);
      this.canvas.style.width = `${w}px`; this.canvas.style.height = `${h}px`;
    }
    const z = this.zoom;
    this.bars.show({ left: this.panX, right: this.panX + w * z, top: this.panY, bottom: this.panY + h * z }, { left: 0, right: w, top: 0, bottom: h });
    if (this.gl && this.program) {
      const gl = this.gl;
      gl.viewport(0, 0, this.canvas.width, this.canvas.height);
      gl.clearColor(1, 1, 1, 0); gl.clear(gl.COLOR_BUFFER_BIT);
      gl.useProgram(this.program);
      gl.uniform2f(gl.getUniformLocation(this.program, 'size'), w, h);
      gl.uniform3f(gl.getUniformLocation(this.program, 'view'), z, this.panX, this.panY);
      gl.bindBuffer(gl.ARRAY_BUFFER, this.buffer);
      const p = gl.getAttribLocation(this.program, 'p'), c = gl.getAttribLocation(this.program, 'c');
      gl.enableVertexAttribArray(p); gl.vertexAttribPointer(p, 2, gl.FLOAT, false, 20, 0);
      gl.enableVertexAttribArray(c); gl.vertexAttribPointer(c, 3, gl.FLOAT, false, 20, 8);
      gl.drawArrays(gl.TRIANGLES, 0, this.placed.length * 6);
    } else {
      const context = this.canvas.getContext('2d');
      if (context) {
        const data = this.vertices;
        context.setTransform(ratio * z, 0, 0, ratio * z, ratio * this.panX, ratio * this.panY);
        context.clearRect(-this.panX / z, -this.panY / z, w / z, h / z);
        for (let i = 0; i < data.length; i += 30) {
          context.fillStyle = `rgb(${data[i + 2] * 255},${data[i + 3] * 255},${data[i + 4] * 255})`;
          context.fillRect(data[i], data[i + 1], data[i + 25] - data[i], data[i + 26] - data[i + 1]);
        }
        context.setTransform(1, 0, 0, 1, 0, 0);
      }
    }
    this.frames++;
    this.placeLabels(z);
  }

  // Labels only where a tile is wide and tall enough to read one: semantic zoom shows more as you zoom in.
  private placeLabels(z: number) {
    clear(this.labels);
    let shown = 0;
    for (const tile of this.placed) {
      const w = tile.w * z, h = tile.h * z, x = tile.x * z + this.panX, y = tile.y * z + this.panY;
      if (this.named.has(tile.iri)) {
        const ring = el('div', { class: 'map-named', 'aria-hidden': 'true' });
        ring.style.left = `${x}px`; ring.style.top = `${y}px`; ring.style.width = `${Math.max(w, 8)}px`; ring.style.height = `${Math.max(h, 8)}px`;
        this.labels.append(ring);
      }
      if (w < 70 || h < 22 || x + w < 0 || y + h < 0 || x > this.host.clientWidth || y > this.host.clientHeight) continue;
      const button = el('button', { type: 'button', class: 'map-label', title: `${tile.label}: ${tile.size.toLocaleString('en-GB')} terms`,
                                    'data-iri': tile.iri, ...(this.named.has(tile.iri) ? { 'aria-label': `${tile.label}, marked` } : {}) }, tile.label);
      button.style.left = `${Math.max(x, 0) + 4}px`; button.style.top = `${Math.max(y, 0) + 4}px`;
      button.style.maxWidth = `${w - 8}px`;
      button.addEventListener('click', () => (tile.children ? this.open(tile) : this.focusOn(tile)));
      this.labels.append(button);
      if (++shown >= 150) break;
    }
  }

  private compile(gl: WebGLRenderingContext): WebGLProgram | null {
    const shader = (type: number, source: string) => { const s = gl.createShader(type)!; gl.shaderSource(s, source); gl.compileShader(s); return s; };
    const program = gl.createProgram()!;
    gl.attachShader(program, shader(gl.VERTEX_SHADER, `attribute vec2 p; attribute vec3 c; uniform vec2 size; uniform vec3 view; varying vec3 v;
      void main() { vec2 q = (p * view.x + view.yz) / size * 2.0 - 1.0; gl_Position = vec4(q.x, -q.y, 0.0, 1.0); v = c; }`));
    gl.attachShader(program, shader(gl.FRAGMENT_SHADER, `precision mediump float; varying vec3 v; void main() { gl_FragColor = vec4(v, 1.0); }`));
    gl.linkProgram(program);
    return gl.getProgramParameter(program, gl.LINK_STATUS) ? program : null;
  }
}
