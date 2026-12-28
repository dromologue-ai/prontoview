// Moving about a drawing larger than its pane (change 093), the same way in the diagram and the map. A scroll, from a wheel
// or two fingers on a touchpad, moves the drawing; a pinch, or a scroll with Ctrl or Command held, zooms round the pointer; a
// drag on the background moves it. The arrow keys, + and − do the same from the keyboard, and the scroll bars show how much
// of the drawing is out of sight and are dragged or pressed as any scroll bar is.
import { el } from './dom';

export interface Movable {
  /** Move the window over the drawing by so many screen pixels. */
  pan: (dx: number, dy: number) => void;
  /** Enlarge (above 1) or shrink the drawing, keeping what lies at this point of the screen where it is. */
  zoomAt: (times: number, clientX: number, clientY: number) => void;
}
const NOTCH = 1.5;      // how much one notch of a mouse wheel zooms
const LINE = 33;        // the pixels of one line, for a wheel that counts in lines
const ARROW = 60;       // the pixels one press of an arrow key moves

const pinches = new WeakSet<Element>();
/** Whether two fingers are on this drawing, so nothing on it is being dragged. */
export const pinching = (host: Element) => pinches.has(host);

export function gestures(host: HTMLElement, drawing: Movable, still: (target: Element) => boolean = () => false) {
  host.addEventListener('wheel', event => {
    event.preventDefault();
    const unit = event.deltaMode === 1 ? LINE : event.deltaMode === 2 ? host.clientHeight : 1;
    let dx = event.deltaX * unit, dy = event.deltaY * unit;
    if (event.ctrlKey || event.metaKey) {
      // A pinch arrives as many small turns, a wheel as a few large ones.
      drawing.zoomAt(Math.abs(dy) < 50 ? Math.exp(-dy * 0.01) : Math.pow(NOTCH, -Math.max(-3, Math.min(3, dy / 100))), event.clientX, event.clientY);
      return;
    }
    if (event.shiftKey && !dx) { dx = dy; dy = 0; }
    drawing.pan(dx, dy);
  }, { passive: false });
  // Safari tells a pinch on a touchpad by events of its own.
  let scale = 1;
  host.addEventListener('gesturestart', event => { event.preventDefault(); scale = 1; });
  host.addEventListener('gesturechange', event => {
    event.preventDefault();
    if (fingers.size) return;   // on a touch screen the fingers below say the same
    const told = event as unknown as { scale: number; clientX: number; clientY: number };
    drawing.zoomAt(told.scale / scale, told.clientX, told.clientY);
    scale = told.scale;
  });

  // One pointer on the background drags the drawing; two fingers anywhere on it move and pinch it.
  const fingers = new Map<number, { x: number; y: number }>();
  let dragged: number | null = null;
  const middle = () => { const [a, b] = [...fingers.values()]; return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, apart: Math.hypot(a.x - b.x, a.y - b.y) || 1 }; };
  const move = (event: PointerEvent) => {
    const at = fingers.get(event.pointerId);
    if (!at) return;
    if (fingers.size === 2) {
      const before = middle();
      at.x = event.clientX; at.y = event.clientY;
      const after = middle();
      drawing.pan(before.x - after.x, before.y - after.y);
      drawing.zoomAt(after.apart / before.apart, after.x, after.y);
      return;
    }
    if (dragged === event.pointerId) drawing.pan(at.x - event.clientX, at.y - event.clientY);
    at.x = event.clientX; at.y = event.clientY;
  };
  const lift = (event: PointerEvent) => {
    fingers.delete(event.pointerId);
    if (dragged === event.pointerId) dragged = null;
    if (fingers.size) return;
    pinches.delete(host);
    window.removeEventListener('pointermove', move); window.removeEventListener('pointerup', lift); window.removeEventListener('pointercancel', lift);
  };
  host.addEventListener('pointerdown', event => {
    if (fingers.size === 2 || still(event.target as Element)) return;
    if (!fingers.size) { window.addEventListener('pointermove', move); window.addEventListener('pointerup', lift); window.addEventListener('pointercancel', lift); }
    fingers.set(event.pointerId, { x: event.clientX, y: event.clientY });
    if (fingers.size === 2) { pinches.add(host); event.stopPropagation(); }
  }, { capture: true });
  // Reached only from the background: a shape keeps the press to itself, to be dragged.
  host.addEventListener('pointerdown', event => { if (event.button === 0 && fingers.size === 1 && fingers.has(event.pointerId)) dragged = event.pointerId; });

  host.addEventListener('keydown', event => {
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    const steps: Record<string, [number, number]> = { ArrowLeft: [-ARROW, 0], ArrowRight: [ARROW, 0], ArrowUp: [0, -ARROW], ArrowDown: [0, ARROW],
      PageUp: [0, -host.clientHeight * 0.8], PageDown: [0, host.clientHeight * 0.8] };
    const step = steps[event.key];
    if (step) { event.preventDefault(); drawing.pan(...step); }
  });
}

export interface Extent { left: number; right: number; top: number; bottom: number }

/** The scroll bars of a drawing: shown only along a side the drawing runs past. Each is worked by a pointer alone, since the
 * arrow keys do the same from the keyboard. */
export class ScrollBars {
  private bars: Record<'x' | 'y', { track: HTMLElement; thumb: HTMLElement; perPixel: number }>;

  constructor(host: HTMLElement, private pan: Movable['pan']) {
    const bar = (axis: 'x' | 'y') => {
      const thumb = el('div', { class: 'scroll-thumb' }), track = el('div', { class: `scroll-bar scroll-${axis}`, 'aria-hidden': 'true', hidden: true }, thumb);
      const by = (pixels: number) => this.pan(axis === 'x' ? pixels : 0, axis === 'y' ? pixels : 0);
      track.addEventListener('pointerdown', down => {
        down.stopPropagation(); down.preventDefault();
        if (down.target !== thumb) {
          const box = thumb.getBoundingClientRect(), page = (axis === 'x' ? host.clientWidth : host.clientHeight) * 0.8;
          by((axis === 'x' ? down.clientX < box.left : down.clientY < box.top) ? -page : page);
          return;
        }
        thumb.setPointerCapture(down.pointerId);
        let last = axis === 'x' ? down.clientX : down.clientY;
        const move = (event: PointerEvent) => { const now = axis === 'x' ? event.clientX : event.clientY; by((now - last) * this.bars[axis].perPixel); last = now; };
        const up = () => { thumb.removeEventListener('pointermove', move); thumb.removeEventListener('pointerup', up); thumb.removeEventListener('pointercancel', up); };
        thumb.addEventListener('pointermove', move); thumb.addEventListener('pointerup', up); thumb.addEventListener('pointercancel', up);
      });
      host.append(track);
      return { track, thumb, perPixel: 1 };
    };
    this.bars = { x: bar('x'), y: bar('y') };
  }

  /** Where the drawing and the window over it lie, both in screen pixels. */
  show(drawing: Extent, seen: Extent) {
    const side = (axis: 'x' | 'y', from: number, to: number, start: number, end: number) => {
      const { track, thumb } = this.bars[axis];
      track.hidden = !(from < start - 1 || to > end + 1);
      if (track.hidden) return;
      const low = Math.min(from, start), whole = Math.max(to, end) - low, size = Math.max((end - start) / whole, 0.06), at = (start - low) / whole;
      const [offset, length] = axis === 'x' ? ['left', 'width'] as const : ['top', 'height'] as const;
      thumb.style[length] = `${size * 100}%`;
      thumb.style[offset] = `${Math.min(at, 1 - size) * 100}%`;
      this.bars[axis].perPixel = whole / Math.max(axis === 'x' ? track.clientWidth : track.clientHeight, 1);
    };
    side('x', drawing.left, drawing.right, seen.left, seen.right);
    side('y', drawing.top, drawing.bottom, seen.top, seen.bottom);
  }
}
