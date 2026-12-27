// Readings a source declares about itself (changes 040 to 044): its questions, each answer drawn as a table, a heat map
// or a diagram with a text equivalent; its facets and start points; a term's pictures and documents; and two data
// sources compared item by item. Every string here is source text: it is put on the page with textContent or as an
// attribute value, never as markup. Pictures come from ProntoView as data, and an address on the web is only a link.

import { el, plural, announce } from './dom';
import type { Cell, Comparison, Facets, LinkedFile, QuestionAnswer, QuestionBrief, ShownStatement } from './api';

const SVG = 'http://www.w3.org/2000/svg';
function svg<K extends keyof SVGElementTagNameMap>(tag: K, attrs: Record<string, string | number> = {}, ...children: (Node | string)[]): SVGElementTagNameMap[K] {
  const node = document.createElementNS(SVG, tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, String(value));
  for (const child of children) node.append(typeof child === 'string' ? document.createTextNode(child) : child);
  return node;
}

export type Open = (iri: string) => void;

export function cellText(cell: Cell | null): string {
  if (!cell) return '';
  return 'label' in cell ? cell.label : cell.value;
}

function cellNode(cell: Cell | null, open: Open): Node {
  if (!cell) return document.createTextNode('');
  if ('iri' in cell) {
    const iri = cell.iri;
    const button = el('button', { type: 'button', class: 'link', title: iri }, cell.label);
    button.addEventListener('click', () => open(iri));
    return button;
  }
  return el('span', { lang: cell.language || '' }, cell.value);
}

// The answer as a table: one column for each of the question's variables. It is also the text equivalent of every drawing.
export function answerTable(answer: QuestionAnswer, open: Open, caption = answer.words): HTMLTableElement {
  const table = el('table', { class: 'answer-table' }, el('caption', {}, caption),
    el('thead', {}, el('tr', {}, ...answer.columns.map(c => el('th', { scope: 'col' }, c)))));
  const body = el('tbody', {});
  for (const row of answer.rows) body.append(el('tr', {}, ...row.map((cell, i) => i === 0 ? el('th', { scope: 'row' }, cellNode(cell, open))
                                                                                           : el('td', {}, cellNode(cell, open)))));
  table.append(body);
  return table;
}

function number(cell: Cell | null): number | null {
  if (!cell || 'iri' in cell) return null;
  const n = Number(cell.value);
  return Number.isFinite(n) ? n : null;
}

// A heat map: the first column names the rows, the second the columns, the third is the number in each cell. Each cell
// shows its number as text as well as by its shade, so the shade is never the only way to read it.
export function heatMap(answer: QuestionAnswer, open: Open): HTMLElement {
  if (answer.columns.length < 3) return el('p', { class: 'note' }, 'A heat map needs three columns: rows, columns and a number. The answer is shown as a table.');
  const rows: string[] = [], cols: string[] = [], values = new Map<string, number>(), cells = new Map<string, Cell>();
  for (const row of answer.rows) {
    const r = cellText(row[0]), c = cellText(row[1]), v = number(row[2]);
    if (!rows.includes(r)) { rows.push(r); if (row[0]) cells.set(`r:${r}`, row[0]); }
    if (!cols.includes(c)) { cols.push(c); if (row[1]) cells.set(`c:${c}`, row[1]); }
    if (v !== null) values.set(`${r}\u0000${c}`, (values.get(`${r}\u0000${c}`) || 0) + v);
  }
  const all = [...values.values()], low = Math.min(...all, 0), high = Math.max(...all, 0);
  const left = 160, top = 90, size = 48;
  const width = left + cols.length * size + 10, height = top + rows.length * size + 10;
  const picture = svg('svg', { class: 'heat-map', viewBox: `0 0 ${width} ${height}`, width, height, role: 'img',
                               'aria-label': `${answer.words}: a heat map of ${plural(rows.length, 'row')} by ${plural(cols.length, 'column')}; the same numbers are in the table below` });
  cols.forEach((c, j) => picture.append(svg('text', { x: left + j * size + size / 2, y: top - 8, class: 'heat-col', transform: `rotate(-40 ${left + j * size + size / 2} ${top - 8})` }, c.slice(0, 24))));
  rows.forEach((r, i) => {
    picture.append(svg('text', { x: left - 8, y: top + i * size + size / 2 + 4, class: 'heat-row' }, r.slice(0, 24)));
    cols.forEach((c, j) => {
      const v = values.get(`${r}\u0000${c}`);
      const level = v === undefined ? 'none' : String(high === low ? 4 : Math.min(4, Math.floor(((v - low) / (high - low)) * 5)));
      const g = svg('g', {}, svg('title', {}, `${r}, ${c}: ${v === undefined ? 'no value' : v.toLocaleString('en-GB')}`),
        svg('rect', { x: left + j * size, y: top + i * size, width: size - 2, height: size - 2, class: `heat-${level}` }),
        svg('text', { x: left + j * size + size / 2 - 1, y: top + i * size + size / 2 + 4, class: `heat-value heat-text-${level}` },
            v === undefined ? '' : v.toLocaleString('en-GB', { maximumFractionDigits: 1 })));
      picture.append(g);
    });
  });
  const holder = el('figure', { class: 'drawing' }, picture, el('figcaption', {}, `Shade runs from ${low.toLocaleString('en-GB')} (lightest) to ${high.toLocaleString('en-GB')} (darkest).`));
  void open;
  return holder;
}

// A diagram: the first column is where an arrow starts, the second where it ends, an optional third its label. Things
// are placed in columns by how far they lie from a start, so a flow reads from left to right.
export function diagram(answer: QuestionAnswer, open: Open): HTMLElement {
  if (answer.columns.length < 2) return el('p', { class: 'note' }, 'A diagram needs two columns: where each arrow starts and where it ends. The answer is shown as a table.');
  const nodes = new Map<string, Cell>(), edges: [string, string, string][] = [];
  for (const row of answer.rows) {
    if (!row[0] || !row[1]) continue;
    const a = cellText(row[0]), b = cellText(row[1]);
    nodes.set(a, row[0]); nodes.set(b, row[1]);
    edges.push([a, b, row[2] ? cellText(row[2]) : '']);
  }
  const level = new Map<string, number>();
  const into = new Map<string, number>();
  for (const [, b] of edges) into.set(b, (into.get(b) || 0) + 1);
  const queue = [...nodes.keys()].filter(n => !into.get(n));
  if (!queue.length && nodes.size) queue.push([...nodes.keys()][0]);
  for (const n of queue) level.set(n, 0);
  for (let i = 0; i < queue.length; i++) {
    const n = queue[i];
    for (const [a, b] of edges) if (a === n && !level.has(b)) { level.set(b, (level.get(n) || 0) + 1); queue.push(b); }
  }
  for (const n of nodes.keys()) if (!level.has(n)) level.set(n, 0);
  const columns = new Map<number, string[]>();
  for (const [n, l] of level) columns.set(l, [...(columns.get(l) || []), n]);
  const boxW = 150, boxH = 40, gapX = 70, gapY = 24;
  const at = new Map<string, [number, number]>();
  let height = 0;
  for (const [l, names] of columns) names.forEach((n, i) => { at.set(n, [20 + l * (boxW + gapX), 20 + i * (boxH + gapY)]); height = Math.max(height, 20 + (i + 1) * (boxH + gapY)); });
  const width = 40 + columns.size * (boxW + gapX);
  const picture = svg('svg', { class: 'diagram', viewBox: `0 0 ${width} ${height + 20}`, width, height: height + 20, role: 'img',
                               'aria-label': `${answer.words}: a diagram of ${plural(nodes.size, 'thing')} and ${plural(edges.length, 'arrow')}; the arrows are listed below` });
  picture.append(svg('defs', {}, svg('marker', { id: 'arrow', viewBox: '0 0 10 10', refX: 10, refY: 5, markerWidth: 8, markerHeight: 8, orient: 'auto-start-reverse' },
    svg('path', { d: 'M 0 0 L 10 5 L 0 10 z', class: 'arrow-head' }))));
  for (const [a, b, label] of edges) {
    const [x1, y1] = at.get(a)!, [x2, y2] = at.get(b)!;
    const line = svg('line', { x1: x1 + boxW, y1: y1 + boxH / 2, x2, y2: y2 + boxH / 2, class: 'arrow', 'marker-end': 'url(#arrow)' });
    if (x2 <= x1) { line.setAttribute('x1', String(x1 + boxW / 2)); line.setAttribute('y1', String(y1 + boxH)); line.setAttribute('x2', String(x2 + boxW / 2)); line.setAttribute('y2', String(y2 + boxH)); }
    picture.append(line);
    if (label) picture.append(svg('text', { x: (x1 + boxW + x2) / 2, y: (y1 + y2) / 2 + boxH / 2 - 6, class: 'arrow-label' }, label.slice(0, 30)));
  }
  for (const [name, [x, y]] of at) {
    const cell = nodes.get(name)!;
    const box = svg('g', { class: 'diagram-node', tabindex: 0, role: 'button', 'aria-label': name },
      svg('rect', { x, y, width: boxW, height: boxH, rx: 6 }), svg('text', { x: x + boxW / 2, y: y + boxH / 2 + 5 }, name.length > 22 ? `${name.slice(0, 21)}…` : name));
    if ('iri' in cell) {
      const iri = cell.iri;
      box.addEventListener('click', () => open(iri));
      box.addEventListener('keydown', event => { if ((event as KeyboardEvent).key === 'Enter' || (event as KeyboardEvent).key === ' ') { event.preventDefault(); open(iri); } });
    }
    picture.append(box);
  }
  const list = el('ul', { class: 'arrows' }, ...edges.map(([a, b, label]) => el('li', {}, `${a} to ${b}${label ? ` (${label})` : ''}`)));
  return el('figure', { class: 'drawing' }, picture, el('figcaption', {}, 'The arrows, as text:'), list);
}

export function drawn(answer: QuestionAnswer, open: Open, level: 'h2' | 'h3' = 'h3'): HTMLElement {
  const box = el('section', { class: 'answer', 'aria-label': answer.words });
  // The heading takes the focus when the answer is shown (change 082).
  box.append(el(level, { tabindex: -1 }, answer.words));
  if (answer.comment) box.append(el('p', { class: 'note' }, answer.comment));
  if (answer.refusal) { box.append(el('p', { class: 'warning' }, answer.refusal)); return box; }
  if (!answer.rows.length) { box.append(el('p', { class: 'note' }, 'The question has no answer in this source yet.')); return box; }
  if (answer.drawing === 'heat map') box.append(heatMap(answer, open));
  if (answer.drawing === 'diagram') box.append(diagram(answer, open));
  box.append(answerTable(answer, open, answer.drawing === 'table' ? answer.words : `${answer.words}, as a table`));
  box.append(el('p', { class: 'note', role: 'status' }, `${plural(answer.rows.length, 'row')}${answer.complete ? '' : ', the first only; the answer has more'}.`));
  return box;
}

// The questions view: every question the source declares, and the one chosen, answered and drawn.
export function questionList(items: QuestionBrief[], chosen: string, choose: (iri: string) => void): HTMLElement {
  if (!items.length) return el('p', { class: 'note' }, 'This source declares no questions. A question is a SHACL SPARQL select (sh:select) with a label.');
  const list = el('ul', { class: 'question-list' });
  for (const q of items) {
    const button = el('button', { type: 'button', class: 'link', 'aria-current': q.iri === chosen ? 'true' : 'false', 'data-question': q.iri }, q.words);
    button.addEventListener('click', () => choose(q.iri));
    const about = q.about.length ? el('span', { class: 'note' }, ` about ${q.about.map(a => a.label).join(', ')}`) : null;
    list.append(el('li', {}, button, about, q.drawing !== 'table' ? el('span', { class: 'note' }, ` (${q.drawing})`) : null));
  }
  return list;
}

// Facets and start points: where a reader begins, without knowing how the source is built.
export function facetPanel(told: Facets, open: Open, openClass: (iri: string, label: string) => void): HTMLElement[] {
  const out: HTMLElement[] = [];
  if (told.start.length) {
    const list = el('ul', { class: 'start-points' });
    for (const s of told.start) {
      const button = el('button', { type: 'button', class: 'link' }, s.label);
      button.addEventListener('click', () => open(s.iri));
      list.append(el('li', {}, button));
    }
    out.push(el('h2', {}, 'Start here'), list);
  }
  if (told.facets.length) {
    const holder = el('div', { class: 'facets' });
    for (const facet of told.facets) {
      const list = el('ul', {});
      for (const c of facet.classes) {
        const button = el('button', { type: 'button', class: 'link' }, c.label);
        button.addEventListener('click', () => openClass(c.iri, c.label));
        list.append(el('li', {}, button, c.items ? el('span', { class: 'note' }, ` ${c.items.toLocaleString('en-GB')}`) : null));
      }
      holder.append(el('details', { class: 'facet', open: true }, el('summary', {}, facet.label),
        facet.definition ? el('p', { class: 'note' }, facet.definition) : null, list));
    }
    out.push(el('h2', {}, 'Facets'), holder);
  }
  return out;
}

// A term's pictures and documents. A file beside the source is read through ProntoView and shown; one on the web is a
// link that the person may follow, and is never fetched by the page.
export function linkedBlock(files: LinkedFile[], label: string, read: (file: LinkedFile) => Promise<{ url: string; type: string }>): HTMLElement | null {
  if (!files.length) return null;
  const box = el('section', { class: 'linked', 'aria-label': 'Pictures and documents' }, el('h3', {}, 'Pictures and documents'));
  for (const file of files) {
    if (file.where === 'web') {
      const link = el('a', { href: file.address, rel: 'noopener noreferrer nofollow', target: '_blank' }, file.name);
      box.append(el('p', {}, `${file.kind === 'picture' ? 'Picture' : 'Document'} on the web: `, link));
    } else if (file.where === 'unavailable') {
      box.append(el('p', { class: 'note' }, `${file.name}: not found beside the source, or not of a kind ProntoView shows, so not shown.`));
    } else if (file.kind === 'picture') {
      const figure = el('figure', { class: 'picture-file' }, el('figcaption', {}, file.name));
      box.append(figure);
      void read(file).then(({ url }) => figure.prepend(el('img', { src: url, alt: `${file.name}, a picture of ${label}` })))
        .catch(error => figure.append(el('p', { class: 'warning' }, String((error as Error).message || error))));
    } else {
      const button = el('button', { type: 'button', class: 'secondary' }, `Open ${file.name}`);
      button.addEventListener('click', () => void read(file).then(({ url }) => {
        const link = el('a', { href: url, download: file.name }, file.name);
        document.body.append(link); link.click(); link.remove();
        announce(`${file.name} opened`);
      }).catch(error => box.append(el('p', { class: 'warning' }, String((error as Error).message || error)))));
      box.append(el('p', {}, button));
    }
  }
  return box;
}

// Two data sources on one ontology, item by item: what each has that the other has not.
function statementLine(s: ShownStatement): string {
  return `${s.predicate_label}: ${s.label ?? s.value ?? s.iri ?? ''}`;
}
export function comparison(told: Comparison, open: Open, more: () => void): HTMLElement {
  const name = (side: Comparison['first']) => `${side.title}${side.note ? ` (${side.note})` : ''}`;
  const box = el('section', { class: 'comparison', 'aria-label': 'Comparison' });
  box.append(el('p', { role: 'status' }, `${plural(told.items.first, 'item')} in ${name(told.first)}, ${plural(told.items.second, 'item')} in ${name(told.second)}: `
    + `${told.same.toLocaleString('en-GB')} the same, ${told.changed_total.toLocaleString('en-GB')} changed, `
    + `${told.only_first_total.toLocaleString('en-GB')} only in the first, ${told.only_second_total.toLocaleString('en-GB')} only in the second.`));
  const items = (title: string, list: { iri: string; label: string }[], total: number) => {
    if (!total) return;
    const ul = el('ul', {});
    for (const item of list) {
      const button = el('button', { type: 'button', class: 'link', title: item.iri }, item.label);
      button.addEventListener('click', () => open(item.iri));
      ul.append(el('li', {}, button));
    }
    box.append(el('h3', {}, `${title} (${total.toLocaleString('en-GB')})`), ul);
    if (total > list.length) box.append(el('p', { class: 'note' }, `The first ${list.length.toLocaleString('en-GB')} are listed.`));
  };
  items(`Only in ${name(told.first)}`, told.only_first, told.only_first_total);
  items(`Only in ${name(told.second)}`, told.only_second, told.only_second_total);
  if (told.changed_total) {
    const table = el('table', { class: 'compare-table' }, el('caption', {}, `Changed items (${told.changed_total.toLocaleString('en-GB')})`),
      el('thead', {}, el('tr', {}, el('th', { scope: 'col' }, 'Item'), el('th', { scope: 'col' }, `Only in ${name(told.first)}`),
                                     el('th', { scope: 'col' }, `Only in ${name(told.second)}`))));
    const body = el('tbody', { class: 'compare-rows' });
    for (const c of told.changed) {
      const button = el('button', { type: 'button', class: 'link', title: c.iri }, c.label);
      button.addEventListener('click', () => open(c.iri));
      body.append(el('tr', {}, el('th', { scope: 'row' }, button), el('td', {}, el('ul', {}, ...c.first.map(s => el('li', {}, statementLine(s))))),
                     el('td', {}, el('ul', {}, ...c.second.map(s => el('li', {}, statementLine(s)))))));
    }
    table.append(body);
    box.append(table);
    if (told.offset + told.changed.length < told.changed_total) {
      const button = el('button', { type: 'button', class: 'toggle' }, 'Show more changed items');
      button.addEventListener('click', () => { button.remove(); more(); });
      box.append(button);
    }
  }
  if (!told.changed_total && !told.only_first_total && !told.only_second_total) box.append(el('p', { class: 'note' }, 'The two sources hold the same items with the same statements.'));
  return box;
}
