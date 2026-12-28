// Handing a graph over (spec 017 GF-14 to GF-18): the part of the About panel that says a graph is a part of a larger one,
// what was changed here and not yet handed over, and the database it is kept in; and the list of the changes, to download
// or to save to that database. The local server alone calls the database; this page is never given its sign-in.
import { api, change, type Handover, type Part, type SourceInfo, type Triple } from './api';
import { el, plural, short } from './dom';

export interface HandoverContext {
  token: string;
  /** Show these in the details, in place of what is there. */
  show: (...nodes: Node[]) => void;
  /** The source was read again: show it, and say the note. */
  opened: (source: string, note: string) => Promise<void>;
  send: (add: Triple[], remove: Triple[], note: string) => Promise<void>;
  download: (name: string, type: string, text: string) => void;
}
const VOID = 'http://rdfs.org/ns/void#', DCT = 'http://purl.org/dc/terms/';
const ADDRESS = /^([a-z][a-z0-9+.-]*:\/\/[^\s<>"{}|\\^`]+|(urn|mailto|tag|did|doi|tel):[^\s<>"{}|\\^`]+)$/i;
const counted = (n: { added: number; removed: number }) => `${plural(n.added, 'statement')} added and ${n.removed.toLocaleString('en-GB')} removed`;

/** What stands in the About panel. Hidden for a source that has nothing of the kind to say. */
export function handoverStrip(strip: HTMLElement, source: SourceInfo, context: HandoverContext) {
  const { part, database } = source, graph = source.kind === 'data' && !!source.file_editable;
  // An ontology is saved or downloaded whole, so what was changed in one is not offered here.
  const unsent = graph || part || database ? source.unsent : undefined;
  strip.replaceChildren();
  strip.hidden = !part && !database && !graph;
  if (strip.hidden) return;
  if (part) strip.append(el('p', { class: 'part-of' }, el('strong', {}, 'A part of a larger graph.'), ` It was cut down to what ${part.readers.join(' and ')} may see, from ${part.whole}. ` +
    (source.file_editable ? 'Hand over your changes and never this graph in place of the whole one, or what was left out would be lost.' : '')));
  const said = el('p', { class: 'message', role: 'status' });
  if (database) strip.append(el('p', { class: 'note' }, `Kept in the database at ${database.address}, in ${database.graph ? `the graph ${database.graph}` : 'its default graph'}.`
    + (database.read_at ? ` Read ${new Date(database.read_at).toLocaleString('en-GB')}.` : '')));
  const buttons = el('div', { class: 'github-buttons' });
  if (unsent) {
    const look = el('button', { type: 'button', class: 'action', 'data-handover': 'review' }, database ? 'Review and save' : 'See my changes');
    look.addEventListener('click', () => void review(source, context));
    strip.append(el('p', {}, `Changed here: ${counted(unsent)}.` + (database ? ' Not saved to the database yet.' : '')));
    buttons.append(look);
  }
  if (database && source.file_editable) {
    // Dropping changes asks twice, on the button itself, as deleting a draft does.
    const words = unsent ? 'Drop my changes and read it again' : 'Read it again', again = el('button', { type: 'button', class: 'secondary', 'data-handover': 'read' }, words);
    again.addEventListener('click', async () => {
      if (unsent && again.dataset.armed !== 'yes') {
        again.dataset.armed = 'yes'; again.textContent = 'Drop them: press again';
        window.setTimeout(() => { again.dataset.armed = ''; again.textContent = words; }, 5000);
        return;
      }
      again.disabled = true; said.textContent = 'Reading the graph\u2026';
      const answer = await change(context.token, 'database/read', { discard: !!unsent });
      if (answer.accepted) await context.opened(source.name, 'The graph was read again from the database');
      else { said.textContent = `Not read: ${answer.refusal}`; again.disabled = false; }
    });
    buttons.append(again);
  }
  if (buttons.childElementCount) strip.append(buttons);
  if (graph && !part) strip.append(marking(source, context));
  strip.append(said);
}

// Marking a graph as a part of a larger one, so that nobody takes it for the whole.
function marking(source: SourceInfo, context: HandoverContext): HTMLElement {
  const whole = el('input', { name: 'whole', type: 'text', required: true, autocomplete: 'off', spellcheck: 'false' });
  const reader = el('input', { name: 'reader', type: 'text', required: true, autocomplete: 'off' });
  const problem = el('p', { class: 'warning', role: 'alert', hidden: true }), refuse = (words: string) => { problem.textContent = words; problem.hidden = false; };
  const form = el('form', { class: 'operation', 'aria-label': 'Mark it as a part of a larger graph' },
    el('p', { class: 'note' }, 'For a graph cut down to what one person or agent may see. The mark is kept in the graph, and no later change takes it away.'),
    el('label', {}, 'Address of the whole graph, such as https://example.org/graphs/fleet', whole),
    el('label', {}, 'Who it was cut down for: a name, or a full address', reader), problem, el('button', { type: 'submit' }, 'Mark it'));
  form.addEventListener('submit', event => {
    event.preventDefault();
    problem.hidden = true;
    const from = whole.value.trim(), who = reader.value.split(/\s+/).join(' ').trim(), own = source.dataset || `urn:uuid:${crypto.randomUUID()}`;
    if (!ADDRESS.test(from) || from === own) { refuse('Give the whole graph a full address of its own, such as https://example.org/graphs/fleet'); return; }
    if (!who) { refuse('Say who the graph was cut down for'); return; }
    const named = ADDRESS.test(who), to = named ? who : `urn:uuid:${crypto.randomUUID()}`;
    const say = (s: string, p: string, object: Part): Triple => ({ subject: { iri: s }, predicate: { iri: p }, object, ...(source.graphed ? { graph: null } : {}) });
    void context.send([say(from, `${VOID}subset`, { iri: own }), ...(source.dataset ? [] : [say(own, 'http://www.w3.org/1999/02/22-rdf-syntax-ns#type', { iri: `${VOID}Dataset` })]),
      say(own, `${DCT}audience`, { iri: to }), ...(named ? [] : [say(to, 'http://www.w3.org/2000/01/rdf-schema#label', { value: who })])], [], 'Mark it as a part of a larger graph');
  });
  return el('details', { class: 'mark-part' }, el('summary', {}, 'Mark it as a part of a larger graph'), form);
}

function sentence(s: Triple): HTMLElement {
  const name = (p: Part) => ('iri' in p ? short(p.iri) : `\u201C${p.value}\u201D${p.language ? ` (${p.language})` : ''}`), full = (p: Part) => ('iri' in p ? p.iri : p.value);
  return el('li', { title: `${full(s.subject)} ${full(s.predicate)} ${full(s.object)}` }, `${name(s.subject)} \u00B7 ${name(s.predicate)} \u00B7 ${name(s.object)}`);
}
/** The changes, listed before anything is done with them. */
async function review(source: SourceInfo, context: HandoverContext) {
  const title = el('h2', { tabindex: '-1' }, 'Your changes'), said = el('p', { class: 'message', role: 'status' });
  let told: Handover;
  try { told = await api.handover(); }
  catch (error) { context.show(title, el('p', { class: 'warning', role: 'alert' }, (error as Error).message)); title.focus(); return; }
  const list = (words: string, statements: Triple[], cls: string) => (statements.length ? [el('h3', {}, words), el('ul', { class: `changed ${cls}` }, ...statements.slice(0, 500).map(sentence)),
    ...(statements.length > 500 ? [el('p', { class: 'note' }, `And ${plural(statements.length - 500, 'more statement')}.`)] : [])] : []);
  const save = el('button', { type: 'button', class: 'action', 'data-handover': 'save' }, 'Save to the database');
  save.addEventListener('click', async () => {
    save.disabled = true; said.textContent = 'Saving\u2026';
    const answer = await change(context.token, 'database/save', { base_revision: told.revision });
    if (answer.accepted) await context.opened(source.name, 'Saved to the database');
    else { said.textContent = `Not saved: ${answer.refusal}`; save.disabled = false; }
  });
  const get = el('button', { type: 'button', class: source.database ? 'secondary' : 'action', 'data-handover': 'download' }, 'Download my changes');
  const name = source.name.replace(/^draft:/, '').replace(/\.\w+$/, '').replace(/[^\p{L}\p{N}_-]+/gu, '-');
  get.addEventListener('click', () => context.download(`${name}-changes.ru`, 'application/sparql-update', told.update));
  context.show(title, el('p', {}, source.database ? `${counted({ added: told.add.length, removed: told.remove.length })}. Saving sends these and nothing else, all of them or none.`
    : `${counted({ added: told.add.length, removed: told.remove.length })} since you opened it. The download lists them as SPARQL 1.1 Update, the open standard a graph database reads, for whoever holds the graph to apply.`),
    ...(told.checks.length ? [el('p', { class: 'warning' }, 'Does not comply with the ontology:'), el('ul', { class: 'failing' }, ...told.checks.map(c => el('li', {}, `${c.label}: ${c.problems.map(p => p.message).join('; ')}`)))] : []),
    ...list('Added', told.add, 'added'), ...list('Removed', told.remove, 'removed'),
    el('div', { class: 'github-buttons' }, ...(source.database ? [save] : []), get), said);
  title.focus();
}
