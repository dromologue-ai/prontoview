// The focus view as a picture: the focus at the centre, parents above, children below, outgoing relations on the
// right and incoming on the left. Lines and discs are drawn on the GPU with WebGL (with a 2D canvas when WebGL is
// unavailable); labels are ordinary buttons laid over the canvas, so every node can be reached by keyboard and is
// read as text. The text twin in twin.ts is built from the same layout, so the two never disagree.

import { el, clear } from './dom';

export interface RingNode {
  key: string; label: string; detail: string; x: number; y: number; side: 'centre' | 'up' | 'down' | 'left' | 'right';
  kind: 'focus' | 'term' | 'group' | 'more'; activate: () => void;
}

const COLOURS: Record<RingNode['kind'], [number, number, number]> = {
  focus: [0.11, 0.32, 0.62], term: [0.25, 0.47, 0.35], group: [0.55, 0.36, 0.13], more: [0.45, 0.45, 0.45],
};

export class RingView {
  private canvas: HTMLCanvasElement;
  private labels: HTMLElement;
  private gl: WebGLRenderingContext | null;
  private program: WebGLProgram | null = null;
  private nodes: RingNode[] = [];

  constructor(private host: HTMLElement) {
    this.canvas = el('canvas', { class: 'ring-canvas', 'aria-hidden': 'true' });
    this.labels = el('div', { class: 'ring-labels', role: 'group', 'aria-label': 'Focus view' });
    host.append(this.canvas, this.labels);
    this.gl = this.canvas.getContext('webgl', { antialias: true, preserveDrawingBuffer: true });
    if (this.gl) this.program = this.compile(this.gl);
    host.dataset.renderer = this.gl ? 'webgl' : '2d';
    new ResizeObserver(() => this.draw()).observe(host);
  }

  show(nodes: RingNode[]) {
    this.nodes = nodes;
    clear(this.labels);
    for (const node of nodes) {
      const button = el('button', { class: `ring-node ring-${node.kind} ring-${node.side}`, type: 'button', title: node.detail,
                                    'data-key': node.key }, node.label);
      if (node.kind === 'focus') button.setAttribute('aria-current', 'true');
      button.addEventListener('click', node.activate);
      this.labels.append(button);
    }
    this.draw();
  }

  // Left and right labels hang outwards from their discs, so those sides keep room for them; rows above and below
  // use nearly the full width.
  private place(width: number, height: number, node: RingNode): [number, number] {
    const reach = node.side === 'up' || node.side === 'down' ? width / 2 - 70 : width / 2 - 220;
    return [width / 2 + node.x * Math.max(60, reach), height / 2 + node.y * (height / 2 - 40)];
  }

  // The width a label may take: the gap to its nearest neighbour in the same row, so that no two labels overlap.
  private room(width: number, height: number, node: RingNode): number {
    if (node.side !== 'up' && node.side !== 'down') return 190;
    const [x] = this.place(width, height, node);
    let gap = Infinity;
    for (const other of this.nodes) {
      if (other === node || other.side !== node.side || other.y !== node.y) continue;
      gap = Math.min(gap, Math.abs(this.place(width, height, other)[0] - x));
    }
    return Math.max(48, Math.min(190, gap - 8));
  }

  draw() {
    const width = this.host.clientWidth, height = this.host.clientHeight;
    if (!width || !height) return;
    const ratio = window.devicePixelRatio || 1;
    this.canvas.width = Math.round(width * ratio); this.canvas.height = Math.round(height * ratio);
    this.canvas.style.width = `${width}px`; this.canvas.style.height = `${height}px`;
    const centre = this.nodes.find(n => n.kind === 'focus');
    const points: number[] = [], lines: number[] = [];
    for (const node of this.nodes) {
      const [x, y] = this.place(width, height, node);
      const colour = COLOURS[node.kind];
      points.push(x * ratio, y * ratio, ...colour, node.kind === 'focus' ? 18 * ratio : 10 * ratio);
      if (centre && node !== centre) {
        const [cx, cy] = this.place(width, height, centre);
        lines.push(cx * ratio, cy * ratio, 0.7, 0.7, 0.7, 1, x * ratio, y * ratio, 0.7, 0.7, 0.7, 1);
      }
    }
    for (const [index, node] of this.nodes.entries()) {
      const label = this.labels.children[index] as HTMLElement | undefined;
      if (!label) continue;
      const [x, y] = this.place(width, height, node);
      label.style.left = `${x}px`; label.style.top = `${y}px`;
      label.style.maxWidth = `${this.room(width, height, node)}px`;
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
    context.strokeStyle = '#b3b3b3';
    for (let i = 0; i < lines.length; i += 12) {
      context.beginPath(); context.moveTo(lines[i], lines[i + 1]); context.lineTo(lines[i + 6], lines[i + 7]); context.stroke();
    }
    for (let i = 0; i < points.length; i += 6) {
      context.fillStyle = `rgb(${points[i + 2] * 255},${points[i + 3] * 255},${points[i + 4] * 255})`;
      context.beginPath(); context.arc(points[i], points[i + 1], points[i + 5] / 2, 0, Math.PI * 2); context.fill();
    }
  }
}

// The most labels one row above or below the focus holds before the row is staggered into more rows.
export const ROW_LIMIT = 4;

// Spread n items along one side of the picture. Above and below, more than ROW_LIMIT items are dealt in turn into
// staggered rows, so neighbours in reading order never share a row and their labels never overlap.
export function spread(count: number, index: number, side: RingNode['side']): [number, number] {
  const t = count <= 1 ? 0.5 : index / (count - 1);
  const across = -0.85 + 1.7 * t;
  const rows = Math.max(1, Math.ceil(count / ROW_LIMIT));
  const lift = (rows - 1 - (index % rows)) * 0.15;
  switch (side) {
    case 'up': return [across, -0.82 + lift];
    case 'down': return [across, 0.82 - lift];
    case 'left': return [-1, -0.8 + 1.6 * t];
    case 'right': return [1, -0.8 + 1.6 * t];
    default: return [0, 0];
  }
}
