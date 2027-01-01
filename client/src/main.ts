// ProntoView's page: search, the tree, the focus view with its text twin, and the detail panel.

import { api, change, useSource, useLayer, Archetype, Kit, Proposal, FrameLink, Brief, Layer, Mapping, Part, Row, Statement, Triple, Detail, Focus, Group, Member, Operation, Range, SessionInfo, ShapeBrief, SourceInfo } from './api';
import { el, clear, short, plural, announce } from './dom';
import { ELEMENT_WORDS, RingNode, RingView, viaKey } from './ring';
import { DiagramView, Notation } from './diagram';
import { GraphEditor, tripleOf } from './graphedit';
import { PersonalStore, marksForm, marksLine, marksWords, tagsPanel, download as downloadMarks } from './personal';
import { MapView, Tile } from './map';
import { menu } from './menus';
import * as drafts from './local';
import { handedOver } from './keep';
import { startPage } from './start';
import * as saving from './saving';
import { RuleReader, RuleStatement, RuleView, ShapeView, Words, SH } from './rules';
import { addForms, operationForm, sourceForms, OperationContext } from './operations';
import { itemPanel, addItemPanel, ItemContext } from './items';
import { DataReading } from './data';
import * as address from './address';
import { framed, mayBeShown, named as namedIn, returnLabel, returnLink, type Named } from './arrival';
import { guidePanel } from './guide';
import { GitHubContext, githubStrip, openFromGitHub } from './github';
import { handoverStrip, type HandoverContext } from './handover';
import { highContrast, themeChoice } from './theme';
import { comparison, drawn, facetPanel, linkedBlock, questionList } from './readings';
import { FORMATS, type Format } from './write';
import type { Changed, Comparison, ConceptEntry, ConceptGroup, ConceptListing, ConceptUse, Diagram, Element as VowlElement, End, Link, LinkedFile, Perspective, Place, QuestionBrief, TermRow, TreeItem } from './api';

interface Drill { side: 'left' | 'right'; group: Group; direction: 'in' | 'out'; start: number; end: number; depth: number;
                  label: string; parent?: Drill; cls?: string; byClass?: boolean }

const state: { session?: SessionInfo; focus?: Focus; drill?: Drill; history: { iri: string; label: string }[]; operations: Operation[]; editable: boolean;
               token: string; notice: string; checks: Changed['checks']; layer: Layer; mapping: Mapping | null; dataClass: string; ontologyClass: string; layers: Record<Layer, number> } =
  { history: [], operations: [], editable: false, token: '', notice: '', checks: [], layer: 'ontology', mapping: null, dataClass: '', ontologyClass: '', layers: { ontology: 0, data: 0 } };

const main = document.getElementById('app')!;
const searchBox = el('input', { id: 'search', type: 'search', role: 'combobox', 'aria-expanded': 'false', 'aria-controls': 'results',
                                'aria-autocomplete': 'list', placeholder: 'Search labels, synonyms and identifiers', autocomplete: 'off' });
const results = el('ul', { id: 'results', role: 'listbox', 'aria-label': 'Search results', hidden: true });
const sourcePicker = el('select', { id: 'source', 'aria-label': 'Source' });
const status = el('p', { class: 'status source-status' });
// What the page has to say about something it could not do, over the view until it is closed or a source opens.
const toastWords = el('p', { class: 'status' });
const toastClose = el('button', { type: 'button', class: 'secondary small', 'aria-label': 'Close this message' }, 'Close');
const toast = el('div', { class: 'toast', hidden: true }, toastWords, toastClose);
function hush() { toast.hidden = true; toastWords.textContent = ''; }
toastClose.addEventListener('click', hush);
const crumbs = el('nav', { class: 'crumbs', 'aria-label': 'History' });
const tree = el('ul', { id: 'tree', role: 'tree', 'aria-label': 'Hierarchy' });
// The links of the source, apart from its hierarchy of classes and concepts (change 056), each with the classes it connects.
const linkTree = el('ul', { id: 'links', class: 'tree', role: 'tree', 'aria-label': 'Links' });
const linksHeading = el('h2', { id: 'links-heading', hidden: true }, 'Links');
const picture = el('div', { id: 'picture', class: 'picture' });
const twin = el('div', { id: 'twin', class: 'twin', role: 'region', 'aria-label': 'Focus view as text' });
const detail = el('aside', { id: 'detail', class: 'detail', 'aria-label': 'Detail', tabindex: '-1' });
// The details of the term in focus stand beside the view only while wanted (change 093): they open when the person chooses a
// term, and once the person closes them they stay closed until asked for again.
const detailsButton = el('button', { type: 'button', class: 'details-toggle', 'aria-expanded': 'false', 'aria-controls': 'detail-pane' }, 'Details');
const detailsClose = el('button', { type: 'button', class: 'secondary details-close', 'aria-label': 'Close the details' }, 'Close');
const detailPane = el('div', { id: 'detail-pane', class: 'detail-pane', hidden: true }, detailsClose, detail);
let detailsUnwanted = false;
function showDetails(open: boolean) {
  detailPane.hidden = !open;
  detailsButton.setAttribute('aria-expanded', String(open));
  document.body.classList.toggle('details-open', open);
}
function askForDetails(open: boolean) { detailsUnwanted = !open; showDetails(open); if (open) detail.focus(); else detailsButton.focus(); }
detailsButton.addEventListener('click', () => askForDetails(!!detailPane.hidden));
detailsClose.addEventListener('click', () => askForDetails(false));
// What is looked at and how it is drawn are chosen apart (change 060). A perspective is what is looked at, in the order an ontology
// is read and built (change 094): the concepts, the vocabulary, the hierarchy, the links or the rules. A visualisation is how it is drawn: a VOWL diagram, a UML class diagram after the
// OMG Ontology Definition Metamodel, a map, or an outline; every perspective can be drawn every way. The table, the
// questions and the comparison are tools beside them. The data layer has no perspectives: it is drawn as
// the graph of its things and relationships, a picture round the focus, a map, an outline of their hierarchy, text or a table.
type View = 'graph' | 'picture' | 'uml' | 'map' | 'outline' | 'text' | 'table' | 'questions' | 'compare';
const VISUALS: [View, string][] = [['graph', 'Graph'], ['picture', 'VOWL diagram'], ['uml', 'UML'], ['map', 'Map'], ['outline', 'Outline'], ['text', 'Text']];
const TOOLS: [View, string][] = [['table', 'Table'], ['questions', 'Questions'], ['compare', 'Compare']];
const VIEWS: [View, string][] = [...VISUALS, ...TOOLS];
// Each says in a line what it answers, in the words the ontology skills use.
const PERSPECTIVES: [Perspective, string, string][] = [
  ['concepts', 'Concepts', 'The headings, the areas beneath them, and the lists of values. Start here to find your way in.'],
  ['vocabulary', 'Vocabulary', 'The things in each area, and what each word means.'],
  ['hierarchy', 'Hierarchy', 'Which things are kinds of another thing.'],
  ['links', 'Links', 'How things are linked, the details kept of each, and how many.'],
  ['rules', 'Rules', 'What every record must meet.']];
const viewButtons = new Map<View, HTMLButtonElement>(VIEWS.map(([view, name]) =>
  [view, el('button', { type: 'button', class: 'view', 'aria-pressed': 'false', 'data-view': view }, name)]));
const perspectiveButtons = new Map<Perspective, HTMLButtonElement>(PERSPECTIVES.map(([p, name, says]) =>
  [p, el('button', { type: 'button', class: 'perspective', 'aria-pressed': 'false', 'data-perspective': p, title: says }, name)]));
const perspectiveSays = el('p', { class: 'note perspective-says', role: 'status' });
const perspectiveSwitch = el('div', { class: 'perspectives', role: 'group', 'aria-label': 'Perspective' }, ...perspectiveButtons.values());
const viewSwitch = el('div', { class: 'views', role: 'group', 'aria-label': 'Visualisation' }, ...VISUALS.map(([v]) => viewButtons.get(v)!));
const toolSwitch = el('div', { class: 'views tools', role: 'group', 'aria-label': 'Tools' }, ...TOOLS.map(([v]) => viewButtons.get(v)!));
// The diagram of a perspective, drawn in VOWL or UML, with its text twin and a key to its notation.
const diagramPane = el('div', { id: 'diagram', class: 'perspective-diagram' });
const diagramTwin = el('div', { id: 'diagram-twin', class: 'twin', role: 'region', 'aria-label': 'Diagram as text' });
const diagramNote = el('p', { class: 'note diagram-note', role: 'status' });
const diagramText = el('button', { type: 'button', class: 'toggle diagram-as-text', 'aria-pressed': 'false' }, 'Show as text');
const diagramFit = el('button', { type: 'button', class: 'diagram-fit', title: 'Draw the whole diagram in view' }, 'Fit');
// Zoom by a clear step, centred on the shape last pointed at or reached by the keyboard, else the focus (change 062).
const diagramUnfold = el('button', { type: 'button', class: 'toggle diagram-unfold', 'aria-pressed': 'false' }, 'Unfold all');
const diagramZoomIn = el('button', { type: 'button', class: 'diagram-zoom-in', 'aria-label': 'Zoom in', title: 'Zoom in on the chosen term (+). Pinch, or hold Ctrl or Command and scroll, to zoom at the pointer' }, '+');
const diagramZoomOut = el('button', { type: 'button', class: 'diagram-zoom-out', 'aria-label': 'Zoom out', title: 'Zoom out from the chosen term (\u2212)' }, '\u2212');
// The zoom buttons sit on the picture's own corner, as a map's do, so they are in sight wherever the page is scrolled to
// (change 064).
const diagramZoom = el('div', { class: 'diagram-zoom', role: 'group', 'aria-label': 'Zoom' }, diagramZoomIn, diagramZoomOut, diagramFit);
const diagramKey = el('details', { class: 'diagram-key' }, el('summary', {}, 'Key'));
// What the diagram shows and the key to it lie over its foot, taking no room from it (change 093).
const diagramBar = el('div', { class: 'diagram-bar' }, diagramNote, diagramKey);
// The outline of the hierarchy and of the links; the concepts have an outline of their own, the vocabulary's outline is the
// taxonomy and the rules' the list of shapes.
const outlinePane = el('div', { id: 'outline', class: 'outline-pane', role: 'region', 'aria-label': 'Outline' });
const contrastToggle = el('button', { type: 'button', class: 'toggle', 'aria-pressed': 'false' }, 'High contrast');
// Light, dark or as the device asks (change 069).
const themeGroup = themeChoice();
const resetButton = el('button', { type: 'button', class: 'toggle reset' }, 'Reset layout');
const newButton = el('button', { type: 'button', 'data-action': 'create', class: 'action' }, 'Create');
const openButton = el('button', { type: 'button', 'data-action': 'open', class: 'secondary' }, 'Open a file');
// An ontology kept in a GitHub repository, edited as a copy and proposed to its owner (change 083).
const githubButton = el('button', { type: 'button', 'data-action': 'github', class: 'secondary', hidden: true }, 'Open from GitHub');
const githubPanel = el('section', { class: 'github-strip', 'aria-label': 'This copy from GitHub', hidden: true });
// A graph cut down for one reader, the changes to hand over and the database it is kept in (change 098).
const handoverPanel = el('section', { class: 'github-strip handover', 'aria-label': 'Handing it over', hidden: true });
const downloadButton = el('button', { type: 'button', 'data-action': 'download', class: 'secondary', hidden: true }, 'Download as Turtle');
// The form a draft is downloaded in: that of the file it came from, or any other that can hold all it says (spec 017 GF-08).
const downloadAs = el('select', { class: 'download-as', id: 'download-as' });
const downloadChoice = el('div', { class: 'download-choice', hidden: true }, el('label', { for: 'download-as' }, 'Download as'), downloadAs);
const nameDownload = () => { downloadButton.textContent = `Download as ${downloadAs.value}`; };
downloadAs.addEventListener('change', nameDownload);
function offerFormats(source: string) {
  const chosen = downloadAs.dataset.source === source ? downloadAs.value : '', forms = drafts.writable(source);
  downloadAs.dataset.source = source;
  downloadAs.replaceChildren(...forms.map(f => el('option', { value: f }, f)));
  if (forms.includes(chosen as Format)) downloadAs.value = chosen;
  nameDownload();
}
// A source its publisher shows and nobody can change here is made one's own by copying it (V-57, change 089).
const copyButton = el('button', { type: 'button', 'data-action': 'copy', class: 'secondary', hidden: true }, 'Edit a copy');
const startButton = el('button', { type: 'button', 'data-action': 'start', class: 'secondary', hidden: true }, 'Start page');
const startPane = el('main', { class: 'start-pane', id: 'start', hidden: true });
const changeButton = el('button', { type: 'button', 'data-action': 'change-source', class: 'secondary', hidden: true }, 'Change this source');
const deleteButton = el('button', { type: 'button', 'data-action': 'delete', class: 'secondary', hidden: true }, 'Delete this draft');
// The files the page opens; what one is written in is read from the file itself (local.ts).
const FILES = '.ttl,.trig,.nt,.nq,.owl,.rdf,.xml,.jsonld,.json,text/turtle,application/trig,application/n-triples,application/n-quads,application/rdf+xml,application/ld+json';
const filePicker = el('input', { type: 'file', accept: `.n3,${FILES}`, hidden: true, 'aria-label': 'Choose a file to open' });
const mapButton = el('button', { type: 'button', 'data-action': 'map', class: 'secondary', hidden: true }, 'Map a data file');
const dataPicker = el('input', { type: 'file', accept: FILES, hidden: true,
                                 'aria-label': 'Choose a data file to map onto this ontology' });
// The two layers of a source: the ontology (its structure and rules) and the data (the items that instantiate it).
const layerButtons = new Map<Layer, HTMLButtonElement>((['ontology', 'data'] as Layer[]).map(layer =>
  [layer, el('button', { type: 'button', class: 'layer', 'aria-pressed': 'false', 'data-layer': layer }, layer === 'ontology' ? 'Ontology' : 'Data')]));
const layerSwitch = el('div', { class: 'layers', role: 'group', 'aria-label': 'Layer' }, ...layerButtons.values());
const dataPanel = el('section', { class: 'data-panel', 'aria-label': 'The data on its ontology', hidden: true });
// A draft's proposals, from the wizard, the classifier or the builder, each to accept or reject.
const reviewPanel = el('section', { class: 'review-panel', 'aria-label': 'Proposals to review', hidden: true });
const home = el('a', { class: 'home', hidden: true }, '');
// The way back to the page a reader came from, where the address names one on this site (change 100).
const backLink = el('a', { class: 'back-link', hidden: true });
// The compact form's own way to its words, whichever drawing is shown: the bar's panels, where it is otherwise, are not there.
const compactText = el('button', { type: 'button', class: 'compact-text', 'aria-pressed': 'false' }, 'Show as text');
const siteHeader = el('header', { class: 'site-header' });
// The actions sit in one menu of the bar, so they take no room until wanted (changes 053 and 093).
const marksButton = el('button', { type: 'button', 'data-action': 'marks', class: 'secondary' }, 'Download my annotations');
const menuButton = el('button', { type: 'button', class: 'actions-toggle' },
  'Menu', el('span', { 'aria-hidden': 'true' }, ' \u25BE'));
const fullButton = el('button', { type: 'button', 'data-action': 'full', class: 'secondary', hidden: !document.fullscreenEnabled }, 'Full screen');
fullButton.addEventListener('click', () => void (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen()).catch(error => say((error as Error).message)));
document.addEventListener('fullscreenchange', () => { fullButton.textContent = document.fullscreenElement ? 'Leave full screen' : 'Full screen'; });
const guideButton = el('button', { type: 'button', class: 'secondary build-own', 'data-action': 'guide' }, 'Build your own');
const menuPanel = el('div', { id: 'actions-menu', class: 'panel actions-menu', role: 'group', 'aria-label': 'Actions' },
  startButton, copyButton, changeButton, newButton, openButton, githubButton, mapButton, downloadChoice, downloadButton, deleteButton, guideButton, el('hr', {}),
  marksButton, fullButton, contrastToggle, themeGroup);
const actionsMenu = menu('actions', menuButton, menuPanel, true);
actionsMenu.holder.append(filePicker, dataPicker);
menuPanel.addEventListener('click', event => {
  const chosen = (event.target as Element).closest('button');
  // Deleting a draft asks twice, so the menu stays open for the second press.
  // A setting (high contrast, the theme) leaves the menu open, so its effect is seen and can be changed again.
  if (chosen && chosen !== contrastToggle && !themeGroup.contains(chosen) && !(chosen === deleteButton && deleteButton.dataset.armed === 'yes')) actionsMenu.open(false);
});
marksButton.addEventListener('click', () => downloadMarks(personalStore));
// A person's own marks on the open source: colours, tags and notes, and the terms they moved in each picture.
const personalStore = new PersonalStore();
const yourTags = el('section', { class: 'your-tags-pane', 'aria-label': 'Your tags', hidden: true });
function showYourTags() { tagsPanel(personalStore, iri => void focusOn(iri), yourTags); }
const about = el('div', { class: 'about' });
const bannerTitle = el('h1', {}, '');
const mapPane = el('div', { id: 'map', class: 'map' });
const mapTwin = el('div', { id: 'map-twin', class: 'twin', role: 'region', 'aria-label': 'Map as text' });
const mapCrumbs = el('nav', { class: 'crumbs map-crumbs', 'aria-label': 'Map levels' });
const tableFilter = el('input', { id: 'table-filter', type: 'search', placeholder: 'Filter the terms', autocomplete: 'off' });
const classFilter = el('select', { id: 'class-filter', 'aria-label': 'Only the items of one class', hidden: true });
const tableHead = el('tr', {});
const tableBody = el('tbody', {});
const tableCount = el('p', { class: 'note table-count', role: 'status' });
const tableMore = el('button', { type: 'button', class: 'toggle', hidden: true }, 'Show more');
const tableAdd = el('div', { class: 'table-add' });
const tablePane = el('div', { id: 'table', class: 'table-pane', role: 'region', 'aria-label': 'Terms as a table' },
  el('label', { for: 'table-filter', class: 'visually-hidden' }, 'Filter the terms'), tableFilter, classFilter, tableAdd, tableCount,
  el('table', { class: 'terms' }, el('caption', { class: 'visually-hidden' }, 'Terms, their definitions and synonyms'),
    el('thead', {}, tableHead), tableBody), tableMore);

const rulesFilter = el('input', { id: 'rules-filter', type: 'search', placeholder: 'Filter the rules by shape or class', autocomplete: 'off' });
const rulesList = el('div', { class: 'rules-list' });
const rulesCount = el('p', { class: 'note', role: 'status' });
const rulesPane = el('div', { id: 'rules', class: 'rules-pane', role: 'region', 'aria-label': 'Rules' },
  el('h2', {}, 'Rules'),
  el('p', { class: 'note' }, 'The SHACL shapes this source declares: what each kind of thing must have, said in plain words. ' +
    'Open a shape to read its rules. To add a rule, open a class and use Add a rule.'),
  el('label', { for: 'rules-filter', class: 'visually-hidden' }, 'Filter the rules'), rulesFilter, rulesCount, rulesList);
let shapes: { total: number; items: ShapeBrief[] } = { total: 0, items: [] };
// The questions the source declares, the one open, and the comparison with another data source (changes 040 to 044).
const questionsPane = el('div', { id: 'questions', class: 'questions-pane', role: 'region', 'aria-label': 'Questions' });
const comparePane = el('div', { id: 'compare', class: 'compare-pane', role: 'region', 'aria-label': 'Compare' });
// The taxonomy of terms, concepts and classes (change 049), or the one inferred from the source's distinct terms.
const taxonomyPane = el('div', { id: 'taxonomy', class: 'taxonomy-pane', role: 'region', 'aria-label': 'Taxonomy' });
// The outline of the concepts on their own (change 094): the areas and what is in them, then the lists of values.
const conceptsPane = el('div', { id: 'concepts', class: 'concepts-pane', role: 'region', 'aria-label': 'Concepts' });
const facetsPane = el('div', { class: 'facets-pane' });
let questions: QuestionBrief[] = [], chosenQuestion = '', compareWith = '', compared: Comparison | null = null;

// The start points and tags are in the View menu, over the page, so opening them never moves the view (change 082).
const sidePanel = el('div', { class: 'side-panel' }, yourTags, facetsPane);
// A source its publisher opens as data is read as data (change 082) until the person asks for its ontology.
let reading = false;
const dataView = new DataReading({
  keep: push => keepAddress(push),
  files: term => linkedBlock(term.linked || [], term.label, file => readFile(term.iri, file)),
  edit: term => itemsEditable() && term.layer === 'data' && !term.iri.startsWith('_:') ? itemPanel(term.iri, itemContext) : null,
  add: of => itemsEditable() ? addItemPanel(of.iri, of.label, itemContext) : null,
  annotations: (term, again) => term.iri.startsWith('_:') ? [] : [marksLine(personalStore.marks(term.iri)), marksForm(personalStore, term.iri, term.label, again)]
    .filter((n): n is HTMLElement => !!n),
  conformance: term => term.conformance?.rules ? conformanceBlock(term) : null,
});
const readingButton = el('button', { type: 'button', class: 'link reading-switch', hidden: true });
readingButton.addEventListener('click', () => {
  const name = pickedSource(), wanted: address.Address = reading ? { source: name, reading: 'ontology', layer: 'ontology' } : { source: name };
  // A place of its own in the browser's history, so Back returns to where the person was.
  history.pushState(null, '', location.href);
  void openSource(name, wanted).then(() => { window.scrollTo(0, 0); readingButton.focus(); });
});
function setReading(asData: boolean, source: SourceInfo) {
  reading = asData;
  document.body.classList.toggle('data-reading', asData);
  dataView.pane.hidden = !asData;
  readingButton.hidden = source.open !== 'data' || !source.layers?.data;
  readingButton.textContent = asData ? 'See the ontology' : 'Back to the data';
  guideButton.hidden = newButton.hidden = openButton.hidden = asData;
  githubButton.hidden = asData || !state.session?.github;
  if (asData) { mapButton.hidden = reviewPanel.hidden = true; status.textContent = ''; }
  viewMenu.holder.hidden = detailsButton.hidden = asData;
  // Drafts are made here, not published, so they are not listed among the data.
  fillPicker(); sourcePicker.value = source.name;
  sourcePicker.hidden = asData && sourcePicker.options.length < 2;
  // The list names the source on show; where there is no list, its title is shown in its place.
  bannerTitle.classList.toggle('visually-hidden', !sourcePicker.hidden);
  skipToView(); nameText();
}

// The items the address names together (change 100): each marked in the drawing, and all listed here in words, whatever the view.
const namedStrip = el('section', { class: 'named-strip', 'aria-label': 'Items this link marks', hidden: true });
let together: Named[] = [], togetherAsked = '', togetherIn = '';
const markedHere = () => together.filter(n => !n.missing).map(n => n.iri);
const isMarked = (iri: string) => together.some(n => n.iri === iri && !n.missing);
function forgetNamed() { together = []; togetherAsked = togetherIn = ''; clear(namedStrip); namedStrip.hidden = true; }
// Read which of the items an address names this source holds, then what the address leaves unsaid: the first is the focus, and
// where any of them is an item of data the view is the data's own drawing, which can show them all.
async function takeNamed(wanted: address.Address | undefined, source: string, stale = () => false): Promise<address.Address | undefined> {
  const { iris, more } = namedIn(wanted?.items);
  if (!wanted || !iris.length) { forgetNamed(); return wanted; }
  if (togetherAsked !== wanted.items || togetherIn !== source) {
    const found = await Promise.all(iris.map(iri => api.term(iri).then((t): Named => ({ iri, label: t.label, layer: t.layer }), (): Named => ({ iri, label: iri, missing: true }))));
    if (stale()) return wanted;
    together = found; togetherAsked = wanted.items!; togetherIn = source;
    showNamed(more);
  }
  const first = together.find(n => !n.missing);
  if (!first) return wanted;
  const layer = wanted.layer || (together.some(n => n.layer === 'data') ? 'data' : 'ontology');
  return { ...wanted, focus: wanted.focus || first.iri, layer, view: wanted.view || (layer === 'data' ? 'graph' : undefined) };
}
function showNamed(more: number) {
  clear(namedStrip);
  const held = together.filter(n => !n.missing), missing = together.filter(n => n.missing);
  const list = el('ul', {}, ...held.map(n => {
    const open = el('button', { type: 'button', class: 'link', 'data-iri': n.iri, title: n.iri }, n.label);
    open.addEventListener('click', () => void focusOn(n.iri));
    return el('li', {}, open, el('span', { class: 'note' }));
  }));
  const done = el('button', { type: 'button', class: 'secondary small' }, 'Clear the marks');
  done.addEventListener('click', () => {
    forgetNamed(); keepAddress(false); announce('Marks cleared');
    (reading ? dataView.pane : document.getElementById('view')!).focus({ preventScroll: true });
    drawMarks();
  });
  namedStrip.append(...(held.length ? [el('p', {}, `${plural(held.length, 'item')} marked:`), list] : []),
    ...(missing.length ? [el('p', { class: 'warning', role: 'status' }, `Not found in this source: ${missing.map(n => n.iri).join(', ')}`)] : []),
    ...(more ? [el('p', { class: 'note' }, `The link names ${more} more; only the first ${together.length} are read.`)] : []), done);
  namedStrip.hidden = false;
}
function drawMarks() {
  if (reading) return;
  if (state.focus) render();
  if (view === 'map') void showMap(); else if (document.body.classList.contains('diagram-view')) void showDiagram();
}
// Said beside an item the drawing in sight does not hold; `drawn` is what it holds, or null for a view that is not a drawing.
function sayDrawn(drawn: Map<string, string> | null) {
  for (const button of namedStrip.querySelectorAll<HTMLElement>('li > button')) {
    const iri = button.dataset.iri!, at = drawn?.get(iri);
    button.nextElementSibling!.textContent = !drawn ? '' : at === undefined ? ' (not in this drawing)' : at === button.textContent ? '' : ` (marked at ${at})`;
  }
}

// The bar (change 093): one row that holds what is always needed, the source, the search and four buttons, each opening what
// used to stand above the view: what the source is, how it is viewed, the details of the term in focus, and the actions.
const aboutButton = el('button', { type: 'button', class: 'about-toggle' }, 'About');
// What an implementer lets a person do with no record chosen: add one, or change the source as a whole (change 097).
const sourceEdits = el('section', { class: 'source-edits', 'aria-label': 'Change this source', hidden: true });
const aboutPanel = el('div', { id: 'about-panel', class: 'panel about-panel', role: 'group', 'aria-label': 'About this source' },
  about, sourceEdits, githubPanel, handoverPanel, reviewPanel, dataPanel);
const aboutMenu = menu('about', aboutButton, aboutPanel);
const viewButton = el('button', { type: 'button', class: 'view-toggle' }, 'View');
const part = (words: string, ...controls: HTMLElement[]) => el('div', { class: 'view-part' }, el('p', { class: 'view-part-name', 'aria-hidden': 'true' }, words), ...controls);
const viewPanel = el('div', { id: 'view-panel', class: 'panel view-panel', role: 'group', 'aria-label': 'View' },
  layerSwitch, el('div', { class: 'ontology-only' }, part('What to look at', perspectiveSwitch, perspectiveSays)), part('How it is drawn', viewSwitch), part('Tools', toolSwitch),
  el('div', { class: 'view-part drawing-tools' }, diagramText, diagramUnfold, resetButton),
  el('details', { class: 'side-extras' }, el('summary', {}, 'Start points and tags'), sidePanel));
const viewMenu = menu('view', viewButton, viewPanel);
const banner = el('section', { class: 'banner', 'aria-label': 'Source' }, bannerTitle, el('label', { for: 'source', class: 'visually-hidden' }, 'Source'), sourcePicker, aboutMenu.holder);
const tools = el('div', { class: 'title-row' }, backLink, banner,
  el('div', { class: 'search' }, el('label', { for: 'search', class: 'visually-hidden' }, 'Search'), searchBox, results),
  readingButton, viewMenu.holder, compactText, detailsButton, actionsMenu.holder);
diagramPane.tabIndex = mapPane.tabIndex = 0;
for (const [pane, what] of [[diagramPane, 'Diagram'], [mapPane, 'Map']] as const) {
  pane.setAttribute('role', 'group');
  pane.setAttribute('aria-label', `${what}: the arrow keys move it, plus and minus zoom`);
}
main.append(
  siteHeader,
  startPane,
  el('div', { class: 'layout' },
    el('main', { class: 'focus-pane', id: 'view', tabindex: '-1' }, crumbs, picture, twin, diagramPane, diagramBar, diagramTwin, outlinePane, mapCrumbs, mapPane, mapTwin,
       tablePane, conceptsPane, taxonomyPane, rulesPane, questionsPane, comparePane),
    detailPane),
  namedStrip,
  dataView.pane,
  toast,
  el('div', { id: 'announce', class: 'visually-hidden', 'aria-live': 'polite' }));

// The bar says in words which view is shown, so the menu need not be opened to know it.
function nameView() {
  const drawn = viewButtons.get(view)!.textContent!, seen = PERSPECTIVES.find(([p]) => p === perspective)![1];
  const tool = TOOLS.some(([v]) => v === view);
  const words = ontologyShown() ? (tool ? drawn : `${seen} \u00B7 ${drawn}`) : `Data \u00B7 ${drawn}`;
  viewButton.replaceChildren(el('span', { class: 'button-name' }, 'View'), el('span', { class: 'button-now' }, words));
}
// What waits for the person behind About is said on its button: proposals to review, a change to submit, or where a draft is kept.
let toReview = 0, unsaved = false;
function nameAbout() {
  const source = currentSource();
  aboutButton.textContent = toReview ? `${toReview.toLocaleString('en-GB')} to review` : source?.github ? (source.github.changed ? 'Change to submit' : 'GitHub copy')
    : source?.database && source.unsent ? 'Change to save' : source?.part ? 'Part of a graph' : source?.draft ? (unsaved ? 'Draft \u00B7 not saved' : drafts.lasting() ? 'Draft' : 'Draft \u00B7 not kept') : state.layer === 'data' && source ? 'About the data' : 'About';
  aboutButton.classList.toggle('waiting', !!toReview || !!source?.github?.changed || !!(source?.database && source.unsent) || unsaved);
}

const ring = new RingView(picture);
const diagramView = new DiagramView(diagramPane, diagramTwin);
diagramPane.append(diagramZoom);
outlinePane.append(el('h2', { class: 'outline-hierarchy' }, 'Hierarchy'), tree, linksHeading, linkTree);
const mapPath: Tile[] = [];
const map = new MapView(mapPane, mapTwin, tile => { mapPath.push(tile); void showMap(); },
                        tile => { setMap(false); void focusOn(tile.iri); });
const mapControl = (words: string, name: string, cls: string, act: () => void) => {
  const button = el('button', { type: 'button', class: cls, 'aria-label': name, title: name }, words);
  button.addEventListener('click', act);
  return button;
};
mapPane.append(el('div', { class: 'diagram-zoom map-zoom', role: 'group', 'aria-label': 'Zoom the map' },
  mapControl('+', 'Zoom in on the map', 'map-zoom-in', () => map.zoomBy(1.5)), mapControl('\u2212', 'Zoom out of the map', 'map-zoom-out', () => map.zoomBy(1 / 1.5)),
  mapControl('Fit', 'Fit the whole map', 'map-fit', () => map.fit())));
(window as unknown as { prontoviewMap: MapView }).prontoviewMap = map;

// One perspective and one visualisation at a time; the data layer's views are its own.
let view: View = 'picture';
let perspective: Perspective = 'hierarchy', perspectiveChosen = false;
const ontologyShown = () => state.layer !== 'data';
function setView(next: View) {
  if (next !== 'table') state.ontologyClass = '';
  // A view the layer does not have falls back to its picture.
  if (ontologyShown() ? next === 'text' || next === 'graph' : next === 'uml') next = 'picture';
  view = next;
  for (const [name, button] of viewButtons) button.setAttribute('aria-pressed', String(name === next));
  for (const [name] of VIEWS) document.body.classList.toggle(`${name}-view`, name === next);
  // The outline of the concepts is their own, that of the vocabulary is the taxonomy, and the outline of the rules is the list of shapes.
  const outline = next === 'outline' && ontologyShown();
  document.body.classList.toggle('concepts-view', outline && perspective === 'concepts');
  document.body.classList.toggle('taxonomy-view', outline && perspective === 'vocabulary');
  document.body.classList.toggle('rules-view', outline && perspective === 'rules');
  const drawnGraph = ontologyShown() ? next === 'picture' || next === 'uml' : next === 'graph';
  document.body.classList.toggle('diagram-view', drawnGraph);
  resetButton.hidden = !drawnGraph && next !== 'picture';
  nameView(); nameText(); sayDrawn(null);
  if (next === 'map') void showMap();
  else if (next === 'table') void showTable(true);
  else if (outline && perspective === 'concepts') void showConcepts(true);
  else if (outline && perspective === 'vocabulary') void showTaxonomy(true);
  else if (outline && perspective === 'rules') showRules();
  else if (next === 'questions') void showQuestions();
  else if (next === 'compare') void showCompare(true);
  else if (drawnGraph) void showDiagram();
  else if (next === 'picture') { ring.draw(); if (state.focus) sayRing(); }
  keepAddress(false);
}
function setPerspective(next: Perspective, redraw = true) {
  perspective = next;
  for (const [name, button] of perspectiveButtons) button.setAttribute('aria-pressed', String(name === next));
  for (const [name] of PERSPECTIVES) document.body.classList.toggle(`perspective-${name}`, name === next);
  perspectiveSays.textContent = PERSPECTIVES.find(([p]) => p === next)![2];
  mapPath.length = 0;
  nameView();
  if (redraw) setView(view === 'table' || view === 'questions' || view === 'compare' ? 'picture' : view);
}
for (const [name, button] of viewButtons) button.addEventListener('click', () => {
  if (name === 'questions' && view === 'questions') chosenQuestion = '';
  setView(name); personalStore.preferView(name); });
for (const [name, button] of perspectiveButtons) button.addEventListener('click', () => { perspectiveChosen = true; setPerspective(name); personalStore.preferPerspective(name); });

// The diagram of the perspective round the focus, in VOWL or UML, or of the data's things and relationships as a graph. Answers that come after a later one was asked are dropped.
let diagramAsked = 0;
async function showDiagram() {
  const data = !ontologyShown();
  if (data && view !== 'graph') return;
  const mine = ++diagramAsked, notation: Notation = data ? 'graph' : view === 'uml' ? 'uml' : 'vowl', shows = data ? 'data' : perspective;
  // Busy until this answer is drawn, so neither a person's pointer nor a test acts on shapes about to be replaced.
  diagramPane.setAttribute('aria-busy', 'true');
  const focus = diagramFocus();
  // Cleared in the same turn as the drawing below, so nothing can act between the two.
  const marks = together.filter(n => !n.missing && (data || n.layer !== 'data')).map(n => n.iri);
  const told = await api.diagram(shows, focus, marks).catch(() => api.diagram(shows))
    .finally(() => { if (mine === diagramAsked) diagramPane.removeAttribute('aria-busy'); });
  if (mine !== diagramAsked || !document.body.classList.contains('diagram-view')) return;
  diagramView.show(told, notation, { activate: iri => { if (iri === focus && detailPane.hidden) askForDetails(true); else void focusOn(iri); }, colourOf: iri => personalStore.marks(iri)?.colour,
                                     wordsOf: iri => marksWords(personalStore.marks(iri)), saved: diagramPins(focus), moved: (id, x, y) => keepDiagramPin(focus, id, x, y),
                                     // A relationship is opened at the thing it starts from, whose details hold it.
                                     ...(data ? { follow: edge => { if (edge.from === focus) askForDetails(true); else void focusOn(edge.from); } } : {}) });
  const name = PERSPECTIVES.find(([p]) => p === perspective)![1];
  diagramNote.textContent = data ? `Graph: ${plural(told.nodes.length, 'thing')}, ${plural(told.edges.length, 'relationship')}${told.complete ? '' : `, the ${told.limit} nearest the focus`}`
    : told.nodes.length
    ? `${name} in ${notation === 'vowl' ? 'VOWL' : 'UML'}: ${plural(told.nodes.length, 'term')}, ${plural(told.edges.length, 'line')}` +
      (told.complete ? '' : `, the ${told.limit} nearest the focus`) + placedWords(told, focus)
    : perspective === 'concepts' ? NO_CONCEPTS : `This source has nothing to show in the ${name.toLowerCase()} perspective.`;
  nameUnfold();
  fillKey(notation);
  // Among the concepts a class is marked at the concept it falls into, which is then said beside it.
  const own = (iri: string) => together.find(n => n.iri === iri)?.label ?? iri;
  sayDrawn(new Map([...told.nodes.flatMap(n => (n.named || []).map((iri): [string, string] => [iri, n.iri === iri ? own(iri) : n.label || own(iri)])),
                    ...told.edges.flatMap(e => (e.named || []).map((iri): [string, string] => [iri, own(iri)]))]));
  announce(diagramNote.textContent);
}
// The term a diagram is drawn round. A focus from the other layer is not in it, so it is then drawn from its largest terms.
function diagramFocus(): string {
  return document.body.classList.contains('focus-data') === ontologyShown() ? '' : state.focus?.focus.iri ?? '';
}
// A class is not drawn among the concepts, so what it falls into is said in words as well as marked (change 094).
function placedWords(told: Diagram, focus: string): string {
  if (told.perspective !== 'concepts' || !focus || told.focus === focus) return '';
  const place = told.focus && told.nodes.find(n => n.focus)?.label, term = state.focus?.focus.label || '';
  return place ? `. ${term} falls into ${place}, marked here` : `. ${term} falls into no concept`;
}
// Shapes moved in a diagram are kept with the person's marks, under the focus, for each notation and perspective apart.
const pinPrefix = () => !ontologyShown() ? 'graph data ' : `${view === 'uml' ? 'uml' : 'vowl'} ${perspective} `;
function diagramPins(focus: string): Record<string, [number, number]> {
  if (!focus) return {};
  const prefix = pinPrefix();
  return Object.fromEntries(Object.entries(personalStore.pins(focus)).filter(([k]) => k.startsWith(prefix)).map(([k, v]) => [k.slice(prefix.length), v]));
}
function keepDiagramPin(focus: string, id: string, x: number, y: number) {
  if (focus) personalStore.pin(focus, { ...personalStore.pins(focus), [pinPrefix() + id]: [x, y] });
}
function forgetDiagramPins(focus: string) {
  const prefix = pinPrefix();
  if (focus) personalStore.pin(focus, Object.fromEntries(Object.entries(personalStore.pins(focus)).filter(([k]) => !k.startsWith(prefix))));
}
function fillKey(notation: Notation) {
  diagramKey.querySelector('ul')?.remove();
  const entries: [string, string][] = notation === 'graph'
    ? [['', 'Each box is a thing, with its name and the class it belongs to. A thing with no name of its own is called by its class and a number.'],
       ['', 'A line is a relationship, read along its arrow. Open a thing to see its properties and to follow or change its relationships.'],
       ['', 'A box with a dashed edge is a term of the ontology that a thing refers to.']]
    : notation === 'vowl'
    ? [['vowl-class', 'Class (circle)'], ['vowl-thing', 'Thing, any class (dashed circle)'], ['vowl-external', 'Class from another vocabulary'],
       ['vowl-rdfs-class', 'RDF Schema class'], ['vowl-deprecated', 'Deprecated'], ['vowl-object-property', 'Object link (label on the line)'],
       ['vowl-datatype-property', 'Data link'], ['vowl-datatype', 'Datatype or literal (rectangle)'], ['vowl-scheme', 'Concept scheme (not VOWL)'], ['vowl-concept', 'Concept (not VOWL)'],
       ['vowl-shape', 'Shape (not VOWL)'],
       ['', 'A dashed line with an open arrow is "Subclass of"; a double circle is a class with equivalents, named in brackets; ' +
            '\u222A, \u2229 and \u00AC mark union, intersection and complement; numbers at an end are cardinalities.']]
    : [['', 'Each box is a class with its ODM stereotype, such as \u00ABowlClass\u00BB, and its data links as attributes.'],
       ['', 'A hollow triangle points to the superclass; an open arrow points along an association, with its role and multiplicity at the end.'],
       ['', 'Dashed lines are dependencies, named by stereotype, such as \u00ABdisjointWith\u00BB.']];
  diagramKey.append(el('ul', {}, ...entries.map(([cls, words]) => el('li', {}, cls ? el('span', { class: `vowl-swatch ${cls}`, 'aria-hidden': 'true' }) : null, words))));
}
diagramText.addEventListener('click', () => {
  const on = !document.body.classList.contains('diagram-text');
  document.body.classList.toggle('diagram-text', on);
  diagramText.setAttribute('aria-pressed', String(on));
  diagramText.textContent = on ? 'Show as a picture' : 'Show as text';
  nameText();
});
// The compact form has one button for the words of whichever drawing is shown; a table, an outline or a list is words already.
function inWords(): boolean | null {
  const on = document.body.classList;
  return on.contains('diagram-view') ? on.contains('diagram-text') : view === 'map' ? on.contains('map-text') : ontologyShown() ? null
    : view === 'text' ? true : view === 'picture' ? false : null;
}
function nameText() {
  const words = inWords();
  compactText.hidden = !compact || reading || words === null;
  compactText.setAttribute('aria-pressed', String(!!words));
  compactText.textContent = words ? 'Show as a picture' : 'Show as text';
}
compactText.addEventListener('click', () => {
  if (document.body.classList.contains('diagram-view')) diagramText.click();
  else if (view === 'map') { document.body.classList.toggle('map-text'); void showMap(); nameText(); }
  else setView(view === 'text' ? 'picture' : 'text');
});
diagramFit.addEventListener('click', () => diagramView.fit());
diagramUnfold.addEventListener('click', () => {
  const open = !diagramView.unfolded;
  diagramView.unfoldAll(open);
  nameUnfold();
});
// The concepts are drawn open to begin with, so the button says what it would do to the drawing in view.
function nameUnfold() {
  diagramUnfold.setAttribute('aria-pressed', String(diagramView.unfolded));
  diagramUnfold.textContent = diagramView.unfolded ? 'Fold all' : 'Unfold all';
}
diagramZoomIn.addEventListener('click', () => diagramView.zoom(1 / 1.5));
diagramZoomOut.addEventListener('click', () => diagramView.zoom(1.5));
resetButton.addEventListener('click', () => {
  if (document.body.classList.contains('diagram-view')) {
    forgetDiagramPins(diagramFocus());
    void showDiagram(); announce('Layout reset'); return;
  }
  ring.reset();
  if (state.focus) personalStore.pin(state.focus.focus.iri, {});
  announce('Layout reset');
});
ring.onMoved = pins => { if (state.focus) personalStore.pin(state.focus.focus.iri, pins); };
function setMap(on: boolean) { setView(on ? 'map' : 'picture'); }

async function showMap() {
  const level = mapPath[mapPath.length - 1];
  const shown = await api.map(level?.iri, 2000, ontologyShown() ? perspective : undefined);
  map.show(shown.items, new Set(markedHere()));
  sayDrawn(new Map(shown.items.map(t => [t.iri, t.label])));
  // Says which perspective the map now shows, once it is drawn.
  mapPane.dataset.perspective = ontologyShown() ? perspective : 'data';
  clear(mapCrumbs);
  const top = el('button', { type: 'button', class: 'crumb' }, 'Whole source');
  top.addEventListener('click', () => { mapPath.length = 0; void showMap(); });
  mapCrumbs.append(top);
  mapPath.forEach((tile, index) => {
    const crumb = el('button', { type: 'button', class: 'crumb' }, tile.label);
    crumb.addEventListener('click', () => { mapPath.length = index + 1; void showMap(); });
    mapCrumbs.append(crumb);
  });
  const asText = document.body.classList.contains('map-text');
  const textual = el('button', { type: 'button', class: 'crumb map-as-text', 'aria-pressed': String(asText) }, asText ? 'Show the map as a picture' : 'Show the map as text');
  textual.addEventListener('click', () => { document.body.classList.toggle('map-text'); void showMap(); nameText(); });
  if (level) {
    const focus = el('button', { type: 'button', class: 'crumb focus-here' }, `Focus on ${level.label}`);
    focus.addEventListener('click', () => { setMap(false); void focusOn(level.iri); });
    mapCrumbs.append(focus);
  }
  mapCrumbs.append(textual);
  const hidden = shown.total - shown.shown;
  const outside = shown.outside.reduce((sum, o) => sum + o.count, 0);
  announce(`Map: ${plural(shown.shown, 'cluster')}${hidden > 0 ? `, ${hidden.toLocaleString('en-GB')} smaller ones not drawn` : ''}` +
           `${outside ? `, ${outside.toLocaleString('en-GB')} terms outside any hierarchy` : ''}`);
}

contrastToggle.addEventListener('click', () => {
  const on = contrastToggle.getAttribute('aria-pressed') !== 'true';
  contrastToggle.setAttribute('aria-pressed', String(on));
  document.body.classList.toggle('high-contrast', on);
  highContrast(on);
});

// Search: a combobox whose list is navigated with the arrow keys.
let searchTimer = 0, active = -1;
searchBox.addEventListener('input', () => {
  window.clearTimeout(searchTimer);
  searchTimer = window.setTimeout(async () => {
    const query = searchBox.value.trim();
    if (!query) { hideResults(); return; }
    const found = await api.search(query, reading ? 'data' : undefined);
    if (searchBox.value.trim() !== query) return;
    clear(results); active = -1;
    found.results.forEach((item, index) => {
      const option = el('li', { role: 'option', id: `result-${index}`, 'aria-selected': 'false' },
        el('span', { class: 'result-label' }, item.label),
        el('span', { class: 'result-kind' }, reading ? (item.kind && state.mapping?.classes.find(c => c.iri === item.kind)?.label) || ''
          : `${item.layer === 'data' ? 'data · ' : ''}${item.kind ? short(item.kind) : ''}`));
      option.addEventListener('mousedown', event => { event.preventDefault(); choose(item); });
      results.append(option);
    });
    results.hidden = found.results.length === 0;
    searchBox.setAttribute('aria-expanded', String(!results.hidden));
    announce(found.results.length ? plural(found.results.length, 'result') : 'No results');
    (results as HTMLElement & { items?: Brief[] }).items = found.results;
  }, 120);
});
searchBox.addEventListener('keydown', event => {
  const items = (results as HTMLElement & { items?: Brief[] }).items || [];
  if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
    event.preventDefault();
    if (!items.length) return;
    active = (active + (event.key === 'ArrowDown' ? 1 : items.length - 1)) % items.length;
    [...results.children].forEach((child, index) => child.setAttribute('aria-selected', String(index === active)));
    searchBox.setAttribute('aria-activedescendant', `result-${active}`);
  } else if (event.key === 'Enter' && items.length) {
    event.preventDefault(); choose(items[Math.max(active, 0)]);
  } else if (event.key === 'Escape') hideResults();
});
function hideResults() { results.hidden = true; searchBox.setAttribute('aria-expanded', 'false'); searchBox.removeAttribute('aria-activedescendant'); }
function choose(item: Brief) { hideResults(); searchBox.value = ''; void focusOn(item.iri); }

// What a term is in the taxonomy, said in words beside it in the tree: a concept scheme, a concept, a collection or a class.
const ROLES: Record<string, string> = { 'http://www.w3.org/2004/02/skos/core#ConceptScheme': 'scheme', 'http://www.w3.org/2004/02/skos/core#Concept': 'concept',
  'http://www.w3.org/2004/02/skos/core#Collection': 'collection', 'http://www.w3.org/2002/07/owl#Class': 'class', 'http://www.w3.org/2000/01/rdf-schema#Class': 'class' };
function roleOf(kind?: string | null): string { return (kind && ROLES[kind]) || ''; }

// The tree: lazy, a page at a time, navigated with the arrow keys. It has two parts (change 056): the hierarchy of classes
// and concepts, and the links, each link with the classes it connects, so a link never stands in the hierarchy of classes.
const endWords = (ends: End[], none: string) => ends.length ? ends.map(e => e.label).join(', ') : none;
function treeItem(item: TreeItem, level: number): HTMLLIElement {
  const label = el('span', { class: 'tree-label' }, item.label);
  const count = item.children ? el('span', { class: 'tree-count' }, ` ${item.children.toLocaleString('en-GB')}`) : null;
  const also = item.other_parents ? el('span', { class: 'tree-also', title: 'Also under other parents' }, ` (+${item.other_parents})`) : null;
  const role = roleOf(item.kind) || (item.element ? ELEMENT_WORDS[item.element] : '');
  const swatch = item.element ? el('span', { class: `vowl-swatch vowl-${item.element}`, 'aria-hidden': 'true' }) : null;
  const ends = item.domain || item.range
    ? el('span', { class: 'tree-ends' }, ` ${endWords(item.domain || [], 'any thing')} to ${endWords(item.range || [], item.element === 'datatype-property' ? 'a literal' : 'any thing')}`)
    : null;
  const node = el('li', { role: 'treeitem', tabindex: '-1', 'aria-level': level, 'data-iri': item.iri,
                          ...(item.children ? { 'aria-expanded': 'false' } : {}) }, swatch, label, role ? el('span', { class: 'tree-role', 'data-role': role }, ` ${role}`) : null, count, also, ends);
  node.addEventListener('click', event => { event.stopPropagation(); void focusOn(item.iri); if (item.children) void toggle(node, item, level); });
  return node;
}
async function toggle(node: HTMLLIElement, item: Brief, level: number, offset = 0) {
  if (node.getAttribute('aria-expanded') === 'true' && offset === 0) {
    node.setAttribute('aria-expanded', 'false'); node.querySelector(':scope > ul')?.remove(); return;
  }
  node.setAttribute('aria-expanded', 'true');
  let group = node.querySelector(':scope > ul') as HTMLUListElement | null;
  if (!group) { group = el('ul', { role: 'group' }); node.append(group); }
  const page = await api.children(item.iri, offset);
  group.querySelector(':scope > .tree-more')?.remove();
  for (const child of page.items) group.append(treeItem(child, level + 1));
  const shown = offset + page.items.length;
  if (shown < page.total) {
    const more = el('li', { role: 'treeitem', tabindex: '-1', class: 'tree-more', 'aria-level': level + 1 },
                    `Show more (${(page.total - shown).toLocaleString('en-GB')} left)`);
    more.addEventListener('click', event => { event.stopPropagation(); void toggle(node, item, level, shown); });
    group.append(more);
  }
}
for (const list of [tree, linkTree]) list.addEventListener('keydown', event => {
  const items = [...list.querySelectorAll<HTMLElement>('[role="treeitem"]')];
  const current = document.activeElement as HTMLElement;
  const index = items.indexOf(current);
  const move = (to: number) => { const next = items[Math.max(0, Math.min(items.length - 1, to))]; next?.focus(); };
  if (event.key === 'ArrowDown') move(index + 1);
  else if (event.key === 'ArrowUp') move(index - 1);
  else if (event.key === 'ArrowRight' && current.getAttribute('aria-expanded') === 'false') current.click();
  else if (event.key === 'ArrowLeft' && current.getAttribute('aria-expanded') === 'true') current.click();
  else if (event.key === 'Enter' || event.key === ' ') current.click();
  else return;
  event.preventDefault();
});
// One page of a part of the tree, with a last entry that lists the next page.
async function fillTree(list: HTMLUListElement, section: 'hierarchy' | 'links', offset = 0): Promise<number> {
  const tops = await api.roots(offset, section);
  list.querySelector(':scope > .tree-more')?.remove();
  tops.items.forEach((item, i) => { const node = treeItem(item, 1); if (i === 0 && offset === 0) node.tabIndex = 0; list.append(node); });
  const shown = offset + tops.items.length;
  if (shown < tops.total) {
    const more = el('li', { role: 'treeitem', tabindex: '-1', class: 'tree-more', 'aria-level': 1 },
                    `Show more (${(tops.total - shown).toLocaleString('en-GB')} left)`);
    more.addEventListener('click', event => { event.stopPropagation(); void fillTree(list, section, shown); });
    list.append(more);
  }
  return tops.total;
}
async function loadTree() {
  clear(tree); clear(linkTree);
  const [classes, links] = await Promise.all([fillTree(tree, 'hierarchy'), fillTree(linkTree, 'links')]);
  if (!classes) tree.append(el('li', { role: 'none', class: 'empty' },
    state.layer === 'data' ? 'The data has no hierarchy of its own. Open the table to list its items by class.' : 'This source has no hierarchy.'));
  linksHeading.hidden = linkTree.hidden = !links;
}

// The focus view and its text twin, built from one list of nodes.
// Counts every focus asked for, so a source still opening does not take the focus from a term the person has opened,
// and an answer that arrives after a later focus was asked is dropped rather than drawn over it. The detail panel is
// marked busy from the moment a focus is asked until the last one asked is drawn (change 048).
let focusAsked = 0;
// `quiet` is a focus the page chose, not the person, such as the first one of a source: it does not open the details.
async function focusOn(iri: string, remember = true, quiet = false) {
  if (reading) { await dataView.item(iri, remember); return; }
  const mine = ++focusAsked;
  detail.setAttribute('aria-busy', 'true');
  try {
    const [shown, term] = await Promise.all([api.focus(iri), api.term(iri)]);
    if (mine !== focusAsked) return;
    state.focus = shown; state.drill = undefined;
    document.body.classList.toggle('focus-data', term.layer === 'data');
    if (remember && state.history[state.history.length - 1]?.iri !== iri) state.history.push({ iri, label: shown.focus.label });
    render();
    showDetail(term);
    if ((!quiet || compact) && !detailsUnwanted) showDetails(true);
    if (document.body.classList.contains('diagram-view')) void showDiagram();
    keepAddress(remember);
    announce(`Focus: ${shown.focus.label}`);
  } catch (error) {
    if (mine === focusAsked) say((error as Error).message);
  } finally {
    if (mine === focusAsked) detail.removeAttribute('aria-busy');
  }
}

function render() {
  const shown = state.focus!;
  const nodes: RingNode[] = [{ key: 'focus', label: shown.focus.label, detail: shown.focus.iri, side: 'centre', kind: 'focus',
                               activate: () => askForDetails(true), element: shown.focus.element }];
  // Parents and children are joined by a dashed line, as VOWL draws "Subclass of" (change 056).
  shown.parents.slice(0, 10).forEach((p, i) =>
    nodes.push({ key: 'up' + i, label: p.label, detail: p.iri, side: 'up', kind: 'term', activate: () => void focusOn(p.iri), element: p.element, dashed: true }));
  const kids = shown.children.items;
  kids.forEach((c, i) =>
    nodes.push({ key: 'down' + i, label: c.label, detail: c.iri, side: 'down', kind: 'term', activate: () => void focusOn(c.iri), element: c.element, dashed: true }));
  const hidden = shown.children.total - kids.length;
  if (hidden > 0)
    nodes.push({ key: 'down-more', label: `${hidden.toLocaleString('en-GB')} more ${hidden === 1 ? 'child' : 'children'}`,
                 detail: 'Open them in the hierarchy', side: 'down', kind: 'more', activate: () => revealInTree(shown.focus.iri) });
  const drawn = vowlNodes(shown);
  for (const [side, direction, groups] of [['right', 'out', shown.out], ['left', 'in', shown.in]] as const) {
    const drill = state.drill?.side === side ? state.drill : undefined;
    // Hierarchy relations are already shown as parents and children, and the statements that make a link are drawn as the link.
    const entries = drill ? drillEntries(drill) : groups.filter(g => !g.hierarchy && !drawn.hides(g, direction)).map(g => groupEntry(g, side, direction));
    if (!drill) drawn.nodes.filter(n => n.side === side).forEach(n => nodes.push(n));
    entries.forEach(entry => nodes.push({ ...entry, side }));
  }
  for (const node of nodes) { const colour = personalStore.marks(node.detail)?.colour; if (colour) node.colour = colour; if (isMarked(node.detail)) node.named = true; }
  ring.show(nodes, personalStore.pins(shown.focus.iri));
  renderTwin(nodes);
  renderCrumbs();
  if (!ontologyShown() && view === 'picture') sayRing();
}
// What the picture round the focus holds, in the labels the drawing gives.
function sayRing() {
  const held = new Set([...picture.querySelectorAll<HTMLElement>('.ring-node.named')].map(n => n.title));
  sayDrawn(new Map(together.filter(n => held.has(n.iri)).map(n => [n.iri, n.label])));
}

// The focus drawn the VOWL way (change 056). A class is joined to each class it links to, out of it on the right and into
// it on the left, by a line that carries the link's label. A link is drawn between the classes it connects: its domain on
// the left and its range on the right, where a missing domain or range is Thing (or a literal, for a data link). The
// statements that make the link (rdfs:domain and rdfs:range, and the type the colour already says) are not drawn again.
const DOMAIN = 'http://www.w3.org/2000/01/rdf-schema#domain', RANGE = 'http://www.w3.org/2000/01/rdf-schema#range';
const TYPE_OF = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#type';
const THING: End = { iri: 'http://www.w3.org/2002/07/owl#Thing', label: 'Thing', element: 'thing' };
const LITERAL: End = { iri: 'http://www.w3.org/2000/01/rdf-schema#Literal', label: 'Literal', element: 'literal' };
function endNode(end: End, key: string, side: 'left' | 'right'): RingNode {
  const known = end !== THING && end !== LITERAL;
  return { key, label: end.label, detail: end.iri, side, kind: 'term', element: end.element,
           activate: () => { if (known) void focusOn(end.iri); else announce(`${end.label} stands for any ${end === LITERAL ? 'value' : 'thing'}: no class is named here.`); } };
}
function vowlNodes(shown: Focus): { nodes: RingNode[]; hides: (g: Group, direction: 'in' | 'out') => boolean } {
  const nodes: RingNode[] = [];
  const schema = !!shown.focus.element;
  if (shown.ends) {
    const none = shown.focus.element === 'datatype-property' ? LITERAL : THING;
    (shown.ends.domain.length ? shown.ends.domain : [THING]).slice(0, 10).forEach((d, i) => nodes.push(endNode(d, `domain${i}`, 'left')));
    (shown.ends.range.length ? shown.ends.range : [none]).slice(0, 10).forEach((r, i) => nodes.push(endNode(r, `range${i}`, 'right')));
    return { nodes, hides: (g, direction) => direction === 'out' && (g.predicate === DOMAIN || g.predicate === RANGE || (schema && g.predicate === TYPE_OF)) };
  }
  const links = shown.links;
  if (!links || !links.total) return { nodes, hides: (g, direction) => schema && direction === 'out' && g.predicate === TYPE_OF };
  links.items.forEach((link, i) => {
    const side = link.direction === 'out' ? 'right' : 'left';
    const other = link.other || (link.direction === 'out' && link.element === 'datatype-property' ? LITERAL : THING);
    nodes.push({ ...endNode(other, `link${i}`, side),
                 via: { label: link.label, detail: link.iri, element: link.element, activate: () => void focusOn(link.iri) } });
  });
  const hidden = links.total - links.items.length;
  if (hidden > 0) nodes.push({ key: 'links-more', label: `${hidden.toLocaleString('en-GB')} more ${hidden === 1 ? 'link' : 'links'}`,
                                detail: 'Listed under Links', side: 'right', kind: 'more', activate: () => linkTree.querySelector<HTMLElement>('[role="treeitem"]')?.focus() });
  // Every link is drawn, so the statements that name this class as a link's domain or range are not drawn again.
  return { nodes, hides: (g, direction) => (direction === 'in' && (g.predicate === DOMAIN || g.predicate === RANGE))
                                           || (schema && direction === 'out' && g.predicate === TYPE_OF) };
}

type Entry = Omit<RingNode, 'side'>;
function groupEntry(group: Group, side: 'left' | 'right', direction: 'in' | 'out'): Entry {
  if (group.members && group.members.length === 1) {
    const only = group.members[0];
    return { key: `${side}-${group.predicate}`, label: `${group.label}: ${only.label}`, detail: only.iri, kind: 'term',
             activate: () => void focusOn(only.iri) };
  }
  return { key: `${side}-${group.predicate}`, label: `${group.label} (${group.count.toLocaleString('en-GB')})`,
           detail: group.predicate, kind: 'group',
           activate: () => { state.drill = { side, group, direction, start: 0, end: group.count, depth: 0, label: group.label, byClass: !!group.classes };
                             void expand(); } };
}

const drillCache = new Map<Drill, Entry[]>();
function drillEntries(drill: Drill): Entry[] { return drillCache.get(drill) || []; }

async function expand() {
  const drill = state.drill!, focus = state.focus!.focus.iri;
  const back: Entry = { key: 'back', label: drill.parent ? `Back to ${drill.parent.label}` : 'Back to all relations', detail: '', kind: 'more',
                        activate: () => { state.drill = drill.parent; if (state.drill) void expand(); else render(); } };
  let entries: Entry[];
  if (drill.byClass && !drill.cls) {
    // A crowded relation is grouped by the class of its members first (change 042); each class opens as a group does.
    entries = (drill.group.classes || []).map(c => ({ key: `class-${c.class}`, label: `${c.label} (${c.count.toLocaleString('en-GB')})`,
      detail: `${drill.group.label}, ${plural(c.count, 'term')} of ${c.label}`, kind: 'group' as const,
      activate: () => { state.drill = { ...drill, cls: c.class, start: 0, end: c.count, depth: 0, label: `${drill.group.label}: ${c.label}`, parent: drill };
                        void expand(); } }));
  } else if (drill.depth === 0 && drill.group.members) {
    entries = drill.group.members.map(member => memberEntry(member));
  } else {
    const ranges: { groups?: Range[]; members?: Member[]; more?: number } = drill.depth === 0 && drill.group.groups && !drill.cls
      ? { groups: drill.group.groups }
      : await api.groups(focus, drill.group.predicate, drill.direction, drill.start, drill.end, drill.depth, drill.cls || '');
    entries = ranges.groups
      ? ranges.groups.map(range => ({ key: `range-${range.start}`, label: `${range.label} (${range.count.toLocaleString('en-GB')})`,
                                      detail: `${drill.group.label}, ${range.count} terms`, kind: 'group' as const,
                                      activate: () => { state.drill = { ...drill, start: range.start, end: range.end, depth: drill.depth + 1,
                                                                        label: range.label, parent: drill }; void expand(); } }))
      : (ranges.members || []).map(member => memberEntry(member));
    if (ranges.more) entries.push({ key: 'more', label: `${ranges.more.toLocaleString('en-GB')} more not listed`, detail: '', kind: 'more',
                                    activate: () => { state.drill = { ...drill, start: drill.start + 200, parent: drill }; void expand(); } });
  }
  drillCache.set(drill, [back, ...entries]);
  render();
  announce(`${drill.label}: ${plural(entries.length, 'entry')}`);
}
function memberEntry(member: Member): Entry {
  return { key: member.iri, label: member.label, detail: member.iri, kind: 'term', activate: () => void focusOn(member.iri) };
}

const SIDES: [RingNode['side'], string][] = [['centre', 'Focus'], ['up', 'Parents'], ['down', 'Children'],
                                              ['right', 'Outgoing relations'], ['left', 'Incoming relations']];
function renderTwin(nodes: RingNode[]) {
  clear(twin);
  for (const [side, title] of SIDES) {
    const own = nodes.filter(n => n.side === side);
    if (!own.length) continue;
    const list = el('ul', {});
    for (const node of own) {
      const button = el('button', { type: 'button', class: `twin-${node.kind}`, 'data-key': node.key },
                        node.label + elementWords(node.element) + (node.named ? ', marked' : '') + marksWords(personalStore.marks(node.detail)));
      button.addEventListener('click', node.activate);
      // A link is said before the term it joins, as "placed by (object link): Customer (class)".
      if (node.via) {
        const via = el('button', { type: 'button', class: 'twin-term twin-via', 'data-key': viaKey(node) }, node.via.label + elementWords(node.via.element));
        via.addEventListener('click', node.via.activate);
        list.append(el('li', {}, via, ': ', button));
      } else list.append(el('li', {}, button));
    }
    twin.append(el('section', {}, el('h3', {}, title), list));
  }
}

const elementWords = (element?: VowlElement | null) => (element ? ` (${ELEMENT_WORDS[element]})` : '');

function renderCrumbs() {
  clear(crumbs);
  const recent = state.history.slice(-6);
  recent.forEach((entry, index) => {
    const last = index === recent.length - 1;
    const link = el('button', { type: 'button', class: 'crumb', ...(last ? { 'aria-current': 'page' } : {}) }, entry.label);
    link.addEventListener('click', () => void focusOn(entry.iri, false));
    crumbs.append(link);
  });
}

function revealInTree(iri: string) {
  const node = tree.querySelector<HTMLLIElement>(`[data-iri="${CSS.escape(iri)}"]`);
  if (node) { node.focus(); if (node.getAttribute('aria-expanded') === 'false') node.click(); }
  else announce('Open this term from the hierarchy or search to list all its children.');
}

// The detail panel, with the edit form for an implementer's record when the source can be edited.
function showDetail(term: Detail) {
  clear(detail);
  detail.append(layerLine(term), el('h2', {}, term.label), el('p', { class: 'iri' }, term.iri));
  // The person's own marks on the term, said in words, and the form that sets them (change 053).
  const marks = marksLine(personalStore.marks(term.iri));
  if (marks) detail.append(marks);
  if (!term.iri.startsWith('_:'))
    detail.append(marksForm(personalStore, term.iri, term.label, () => {
      if (state.focus) render();
      if (document.body.classList.contains('diagram-view')) void showDiagram();
      showYourTags(); showDetail(term);
    }));
  // A note the host or the person gives a data source, such as "simulated", is shown on every one of its items (change 044).
  if (term.note) detail.append(el('p', { class: 'source-note', role: 'note' }, `Note: ${term.note}`));
  const arche = archetypeOf(term);
  if (arche) detail.append(archetypeLine(arche));
  if (term.conformance) detail.append(conformanceBlock(term));
  if (term.deprecated) detail.append(el('p', { class: 'warning' }, 'Deprecated'));
  if (term.definition) detail.append(el('p', { class: 'definition' }, term.definition));
  if (term.taxonomy) detail.append(placeBlock(term.taxonomy));
  const table = el('table', {}, el('caption', {}, 'Statements'),
    el('thead', {}, el('tr', {}, el('th', { scope: 'col' }, 'Property'), el('th', { scope: 'col' }, 'Value'))));
  const body = el('tbody', {});
  // A thing of the data whose file can be changed is edited as a graph: its properties and its relationships (spec 017).
  const graphed = fileEditable() && term.layer === 'data' ? new GraphEditor(graphContext) : null;
  for (const statement of term.statements) {
    let value: Node;
    if (statement.iri) {
      const target = statement.iri;
      value = el('button', { type: 'button', class: 'link', title: target }, statement.label || short(target));
      value.addEventListener('click', () => void focusOn(target));
    } else if (statement.list) value = listOf(statement.list);
    else value = el('span', { lang: statement.language || '' }, statement.value ?? statement.blank ?? '');
    const row = el('tr', {}, el('th', { scope: 'row', title: statement.predicate }, statement.predicate_label),
      el('td', {}, value, statement.graph ? el('span', { class: 'note in-graph', title: statement.graph }, ` in the graph ${short(statement.graph)}`) : null));
    if (graphed) row.append(graphed.row(term, statement, row));
    else if (fileEditable() && !term.iri.startsWith('_:') && !statement.blank) {
      const remove = el('button', { type: 'button', class: 'remove', 'aria-label': `Remove ${statement.predicate_label}: ${statement.label || statement.value || statement.iri}` }, 'Remove');
      remove.addEventListener('click', () => void sendChange([], [tripleOf(term.iri, statement)], `Remove ${statement.predicate_label}`));
      row.append(el('td', {}, remove));
    }
    body.append(row);
  }
  table.append(body);
  detail.append(table);
  const files = linkedBlock(term.linked || [], term.label, file => readFile(term.iri, file));
  if (files) detail.append(files);
  if (term.questions?.length) {
    const list = el('ul', {});
    for (const q of term.questions) {
      const button = el('button', { type: 'button', class: 'link' }, q.words);
      button.addEventListener('click', () => openQuestion(q.iri));
      list.append(el('li', {}, button, q.drawing !== 'table' ? el('span', { class: 'note' }, ` (${q.drawing})`) : null));
    }
    detail.append(el('h3', {}, 'Questions'), list);
  }
  // An item of data whose owner can be sent a change: Edit, with the form the rules make (change 030).
  if (itemsEditable() && term.layer === 'data' && !term.iri.startsWith('_:')) detail.append(itemPanel(term.iri, itemContext));
  const reader = term.rules ? new RuleReader(term.rules) : null;
  const shown = reader ? reader.shapes() : [];
  if (shown.length) {
    detail.append(el('h3', {}, 'Rules'), ...shown.map(view => shapeCard(view, term.rules!.statements)));
    if (!term.rules!.complete) detail.append(el('p', { class: 'note' }, 'Only the first rules are shown; the shape has more.'));
  }
  const isClass = term.types.some(t => CLASS_TYPES.includes(t)), isShape = term.types.includes(SH + 'NodeShape');
  if (fileEditable() && !term.iri.startsWith('_:') && term.types.some(t => LINK_TYPES.includes(t)))
    detail.append(el('p', {}, nameLink({ iri: term.iri, label: term.label })));
  if (itemsEditable() && isClass && !term.iri.startsWith('_:')) detail.append(addItemPanel(term.iri, term.label, itemContext));
  if (fileEditable() && !term.iri.startsWith('_:') && (isClass || isShape))
    detail.append(el('details', { class: 'add-rule' }, el('summary', {}, 'Add a rule'), ruleForm(term, isShape)));
  if (term.provenance.length) detail.append(el('h3', {}, 'Provenance'),
    el('ul', {}, ...term.provenance.map(p => el('li', {}, `${p.predicate_label}: ${p.value ?? p.label ?? p.iri ?? ''}`))));
  // Which operations edit this record comes from the vocabulary declaration: each operation names the classes it edits.
  if (state.editable) detail.append(...addForms(state.operations, operationContext, term));
  const types = new Set(term.types);
  const forms = state.operations.filter(op => (op.classes || []).some(c => types.has(c)));
  if (forms.length) {
    detail.append(el('h3', {}, forms.every(op => op.part === 'records') ? 'Change this record' : 'Change this term'));
    const holder = el('div', {});     // the answer may come once another term is shown, and belongs with this one
    detail.append(holder);
    if (!state.editable) detail.append(el('p', { class: 'note' }, 'This source is read-only here. Start ProntoView with --records and --authoring to edit it through its authoring service.'));
    else void api.record(term.iri).then(record => {
      if (!record.found || !record.operations || !record.revision) {
        holder.append(el('p', { class: 'note' }, 'The authoring service has no record an operation edits at this address.'));
        return;
      }
      const revision = record.revision;
      const offered = forms.filter(op => record.operations![op.name]);
      for (const op of offered.filter(o => o.adds))
        holder.append(operationForm(op, record.operations![op.name], revision, operationContext));
      for (const op of offered.filter(o => !o.adds))
        holder.append(el('details', {}, el('summary', {}, op.title), operationForm(op, record.operations![op.name], revision, operationContext)));
    }).catch(error => holder.append(el('p', { class: 'warning' }, String(error.message || error))));
  }
  if (graphed) detail.append(...graphed.forms(term));
  else if (fileEditable() && !term.iri.startsWith('_:')) detail.append(...fileForms(term));
  if (fileEditable() && !graphed && kit && !term.iri.startsWith('_:'))
    detail.append(el('details', { class: 'builder' }, el('summary', {}, 'Add a thing by its archetype'), builderForm(term.iri)));
  if (state.checks?.length) detail.prepend(checksBlock(state.checks));
  state.checks = [];
  if (state.notice) { detail.prepend(el('p', { class: 'notice', role: 'status' }, state.notice)); state.notice = ''; }
}
// A list a statement leads to, each member by its name or its value.
function listOf(members: { iri?: string; label?: string; value?: string }[]): HTMLElement {
  return el('ol', { class: 'members' }, ...members.map(m => {
    if (!m.iri) return el('li', {}, m.value ?? '');
    const open = el('button', { type: 'button', class: 'link', title: m.iri }, m.label || short(m.iri));
    open.addEventListener('click', () => void focusOn(m.iri!));
    return el('li', {}, open);
  }));
}
// What does not comply with the ontology after a change, in the rules' own words, for each thing the change touched.
function checksBlock(checks: NonNullable<Changed['checks']>): HTMLElement {
  return el('section', { class: 'conformance fails after-change', 'aria-label': 'After the change' },
    el('p', {}, 'The change is saved. It does not comply with the ontology:'),
    el('ul', {}, ...checks.map(c => {
      const open = el('button', { type: 'button', class: 'link', title: c.iri }, c.label);
      open.addEventListener('click', () => void focusOn(c.iri));
      return el('li', {}, open, ': ', c.problems.map(p => p.message).join('; '));
    })));
}

// Which layer a term is in, said first: part of the ontology, or an item of data and the classes it belongs to.
function layerLine(term: Detail): HTMLElement {
  if (term.layer !== 'data') {
    const what = term.types.map(t => short(t)).filter(Boolean)[0];
    return el('p', { class: 'eyebrow layer-line', 'data-layer': 'ontology' }, `Ontology${what ? ` · ${what}` : ''}`);
  }
  const line = el('p', { class: 'eyebrow layer-line', 'data-layer': 'data' }, 'Data');
  const classes = term.classes || [];
  if (classes.length) {
    line.append(document.createTextNode(' · an item of '));
    classes.forEach((c, i) => {
      const open = el('button', { type: 'button', class: 'link', title: c.iri }, c.label);
      open.addEventListener('click', () => { setLayer('ontology', false); void focusOn(c.iri); });
      line.append(...(i ? [document.createTextNode(', ')] : []), open);
    });
  } else line.append(document.createTextNode(' · belongs to no class'));
  return line;
}
// Whether an item of data meets the rules of the ontology that apply to it, in plain words.
function conformanceBlock(term: Detail): HTMLElement {
  const c = term.conformance!;
  const box = el('section', { class: `conformance ${c.conforms ? 'meets' : 'fails'}`, 'aria-label': 'Against the rules' });
  const unknown = (term.classes || []).filter(k => state.mapping?.undefined_classes.some(u => u.iri === k.iri));
  const violations = c.problems.filter(p => p.severity === 'Violation'), warnings = c.problems.filter(p => p.severity !== 'Violation');
  if (!c.rules) box.append(el('p', {}, 'No rule of the ontology applies to this item.'));
  else if (c.conforms) box.append(el('p', {}, `Meets every rule that applies to it (${plural(c.rules, 'rule')}).`));
  else box.append(el('p', {}, `Does not meet ${plural(violations.length, 'rule')} of the ${plural(c.rules, 'rule')} that apply to it:`),
                  el('ul', {}, ...violations.map(p => el('li', {}, p.message))));
  // A warning, such as an archetype's usual rule, is said but does not stop the item meeting the rules.
  if (warnings.length) box.append(el('p', {}, `${plural(warnings.length, 'warning')}, which the rules allow:`),
                                  el('ul', { class: 'warnings' }, ...warnings.map(p => el('li', {}, p.message))));
  if (unknown.length) box.append(el('p', { class: 'warning' }, `The ontology does not define ${unknown.map(k => k.label).join(', ')}.`));
  if (c.unchecked.length) box.append(el('p', { class: 'note' }, `Not checked here: ${c.unchecked.join(', ')}.`));
  return box;
}

// The layer switch: the ontology, or the data mapped onto it. Each view (tree, table, map) shows one layer at a time.
function setLayer(next: Layer, refresh = true) {
  state.layer = next;
  useLayer(next);
  for (const [layer, button] of layerButtons) button.setAttribute('aria-pressed', String(layer === next));
  document.body.classList.toggle('data-layer', next === 'data');
  perspectiveSwitch.hidden = next === 'data';
  viewButtons.get('uml')!.hidden = next === 'data';
  viewButtons.get('text')!.hidden = viewButtons.get('graph')!.hidden = next !== 'data';
  viewButtons.get('picture')!.textContent = next === 'data' ? 'Picture' : 'VOWL diagram';
  nameView(); nameAbout();
  showDataPanel();
  keepAddress(false);
  if (!refresh) return;
  const mine = opening;
  void (async () => {
    mapPath.length = 0; state.dataClass = ''; state.ontologyClass = '';
    await loadTree();
    setView(view);
    const first = (await api.roots()).items[0]?.iri || (await api.table('', 0)).rows[0]?.iri;
    if (mine !== opening || state.layer !== next) return;
    if (first) await focusOn(first, true, true);
    announce(next === 'data' ? 'Showing the data' : 'Showing the ontology');
  })();
}
for (const [layer, button] of layerButtons) button.addEventListener('click', () => setLayer(layer));

// The data on its ontology: how many items of each class, what the ontology does not define, and the check against the rules.
function showDataPanel() {
  clear(dataPanel);
  const m = state.mapping, source = currentSource();
  dataPanel.hidden = state.layer !== 'data' || !m || reading;
  if (!m || dataPanel.hidden) return;
  const onto = source?.ontology ? state.session?.sources.find(s => s.name === source.ontology) : undefined;
  dataPanel.append(el('h2', {}, onto ? `Data on ${onto.title || onto.name}` : 'The data in this source'),
    el('p', { class: 'note' }, `${plural(m.items, 'item')}, each an instance of a class of the ontology. ` +
      'The ontology is the structure and the rules; the data is what fills it in.'));
  // Data on its own, with no ontology here to define anything, is not faulted for what it does not define.
  const judged = !!source?.ontology || m.classes.some(c => c.defined);
  const classes = el('ul', { class: 'class-counts' }, ...m.classes.slice(0, 40).map(c => {
    const pick = el('button', { type: 'button', class: 'link', title: c.iri }, c.label);
    pick.addEventListener('click', () => { state.dataClass = c.iri; classFilter.value = c.iri; setView('table'); });
    return el('li', { class: c.defined || !judged ? '' : 'undefined' }, pick, ` ${c.count.toLocaleString('en-GB')}`,
              c.defined || !judged ? null : el('span', { class: 'warning' }, ' not in the ontology'));
  }));
  dataPanel.append(el('h3', {}, 'Items by class'), classes);
  if (m.untyped) dataPanel.append(el('p', { class: 'note' }, `${plural(m.untyped, 'item')} belong to no class.`));
  if (judged && m.undefined_properties.length)
    dataPanel.append(el('p', { class: 'warning' }, 'Properties the ontology does not define: ' + m.undefined_properties.slice(0, 20).map(p => p.label).join(', ') +
      (m.undefined_properties.length > 20 ? ` and ${m.undefined_properties.length - 20} more` : '') + '.'));
  // An ontology opened after the data that names it: a draft is read against it when the person says so.
  const there = source?.draft && !source.ontology ? source.names?.find(n => n.source)?.source : null;
  if (there) {
    const use = el('button', { type: 'button', class: 'secondary use-ontology' }, `Check it against ${state.session?.sources.find(s => s.name === there)?.title || there}`);
    use.addEventListener('click', async () => {
      const answer = await drafts.mapOnto(source!.name, there);
      if (!answer.accepted) { say(`Not changed: ${answer.refusal}`); return; }
      await opened(source!.name, 'The data is now read against the ontology it names');
    });
    dataPanel.append(el('p', { class: 'note' }, 'The ontology this file names is open here.'), use);
  }
  const missing = (source?.names || []).filter(n => !n.source);
  if (missing.length) dataPanel.append(el('p', { class: 'note' }, `The file names ${missing.length === 1 ? 'an ontology that is' : 'ontologies that are'} not open here, so nothing is checked against ${missing.length === 1 ? 'it' : 'them'}: ${missing.map(n => n.iri).join(', ')}.`));
  if (source?.graphs?.length) dataPanel.append(el('p', { class: 'note' }, `${plural(source.graphs.length, 'named graph')}: ${source.graphs.slice(0, 20).join(', ')}${source.graphs.length > 20 ? ` and ${source.graphs.length - 20} more` : ''}.`));
  const result = el('div', { class: 'check-result', role: 'status' });
  const run = el('button', { type: 'button', class: 'secondary' }, 'Check the data against the rules');
  run.addEventListener('click', async () => {
    run.disabled = true; result.textContent = 'Checking…';
    try {
      const sum = await api.check();
      clear(result);
      result.append(el('p', {}, `${sum.conforming.toLocaleString('en-GB')} of ${plural(sum.checked, 'item')} checked meet every rule that applies` +
        `${sum.with_warnings ? ` (${sum.with_warnings.toLocaleString('en-GB')} with warnings)` : ''}` +
        `${sum.without_rules ? `; ${sum.without_rules.toLocaleString('en-GB')} have no rule that applies` : ''}` +
        `; ${sum.failing.toLocaleString('en-GB')} do not.` + (sum.complete ? '' : ` Only the first ${sum.checked.toLocaleString('en-GB')} were checked.`)));
      if (sum.commonest.length) result.append(el('h3', {}, 'The commonest problems'),
        el('ul', {}, ...sum.commonest.slice(0, 8).map(c => el('li', {}, `${c.rule}: ${plural(c.count, 'time')}`))));
      if (sum.examples.length) result.append(el('h3', {}, 'Items that do not meet a rule'),
        el('ul', { class: 'failing' }, ...sum.examples.slice(0, 20).map(x => {
          const open = el('button', { type: 'button', class: 'link', title: x.iri }, x.label);
          open.addEventListener('click', () => void focusOn(x.iri));
          return el('li', {}, open, ` · ${x.problems.join('; ')}`);
        })));
      announce(`${sum.failing} items do not meet a rule`);
    } catch (error) { result.textContent = (error as Error).message; }
    run.disabled = false;
  });
  dataPanel.append(run, result);
}

// The rules: each SHACL shape as a card of plain-word rules, with every name a link to its term.
function words(parts: Words): Node[] {
  return parts.map(part => {
    if (typeof part === 'string') return document.createTextNode(part);
    const open = el('button', { type: 'button', class: 'link', title: part.iri }, part.label);
    open.addEventListener('click', () => void focusOn(part.iri));
    return open;
  });
}
function ruleItems(rules: RuleView[], statements: RuleStatement[]): HTMLUListElement {
  return el('ul', { class: 'rules' }, ...rules.map(rule => {
    const item = el('li', { 'data-rule': rule.key }, el('span', { class: 'rule-path' }, ...words(rule.path)));
    if (rule.words.length) {
      if (rule.path.length) item.append(document.createTextNode(': '));
      rule.words.forEach((phrase, i) => item.append(...(i ? [document.createTextNode('; ')] : []), el('span', { class: 'rule-words' }, ...words(phrase))));
    }
    if (rule.warning) item.append(el('span', { class: 'note' }, ` (${rule.warning})`));
    if (rule.message) item.append(el('span', { class: 'rule-message' }, rule.message));
    if (rule.sparql) item.append(el('details', {}, el('summary', {}, 'The query'), el('pre', { class: 'query' }, rule.sparql)));
    if (rule.nested.length) item.append(ruleItems(rule.nested, statements));
    if (rule.iri && fileEditable() && statements.some(st => st.p === SH + 'property' && st.o.iri === rule.iri)) {
      const remove = el('button', { type: 'button', class: 'remove' }, 'Remove this rule');
      remove.setAttribute('aria-label', `Remove the rule on ${rule.path.map(w => (typeof w === 'string' ? w : w.label)).join('')}`);
      remove.addEventListener('click', () => void removeRule(rule.iri!, statements));
      item.append(document.createTextNode(' '), remove);
    }
    return item;
  }));
}
function shapeCard(view: ShapeView, statements: RuleStatement[]): HTMLElement {
  const title = el('button', { type: 'button', class: 'link', title: view.iri }, view.title);
  title.addEventListener('click', () => void focusOn(view.iri));
  const card = el('section', { class: 'shape', 'data-shape': view.iri }, el('h3', {}, title));
  if (view.targets.length) {
    const line = el('p', { class: 'targets' }, 'Applies to ');
    view.targets.forEach((target, i) => line.append(...(i ? [document.createTextNode(', ')] : []), ...words(target)));
    card.append(line);
  }
  for (const note of view.notes) card.append(el('p', { class: 'note' }, note));
  if (view.off) card.append(el('p', { class: 'warning' }, 'This shape is switched off.'));
  if (view.closed) card.append(el('p', { class: 'note' }, 'Nothing may have a property this shape does not list.'));
  card.append(view.rules.length ? ruleItems(view.rules, statements) : el('p', { class: 'note' }, 'This shape sets no rules of its own.'));
  return card;
}

// The Rules view: every shape the source declares, each opened to read its rules.
// The questions the source declares, and the one chosen, answered and drawn (changes 040 and 041).
async function showQuestions() {
  clear(questionsPane);
  questionsPane.append(el('h2', {}, 'Questions'), el('p', { class: 'note' },
    'The questions this source declares, each answered over its data. Some are drawn as a heat map or a diagram; every drawing has its table.'));
  if (!chosenQuestion) {
    questionsPane.append(questionList(questions, '', iri => { chosenQuestion = iri; keepAddress(true); void showQuestions(); }));
    return;
  }
  // The answer takes the place of the list, with a way back, and its heading takes the focus (change 082).
  const asked = chosenQuestion, answer = el('div', { class: 'answer-holder' });
  const back = el('button', { type: 'button', class: 'secondary answer-back' }, 'All questions');
  back.addEventListener('click', () => {
    chosenQuestion = ''; keepAddress(true);
    void showQuestions().then(() => questionsPane.querySelector<HTMLElement>(`[data-question="${CSS.escape(asked)}"]`)?.focus());
  });
  questionsPane.append(back, answer);
  answer.append(el('p', { class: 'note', role: 'status' }, 'Answering…'));
  try {
    const told = await api.question(asked);
    if (!answer.isConnected || view !== 'questions') return;
    clear(answer);
    answer.append(drawn(told, iri => { setView('picture'); void focusOn(iri); }));
    answer.querySelector('h3')!.focus();
    announce(`${told.words}: ${plural(told.rows.length, 'row')}`);
  } catch (error) {
    clear(answer);
    answer.append(el('p', { class: 'warning' }, String((error as Error).message || error)));
  }
}
function openQuestion(iri: string) { chosenQuestion = iri; setView('questions'); }

// Two data sources mapped onto one ontology, compared item by item (change 044).
async function showCompare(fresh: boolean) {
  const source = currentSource();
  const others = source?.comparable || [];
  if (!others.includes(compareWith)) compareWith = others[0] || '';
  clear(comparePane);
  comparePane.append(el('h2', {}, 'Compare'));
  if (!compareWith) { comparePane.append(el('p', { class: 'note' }, 'No other data source is mapped onto the same ontology, so there is nothing to compare with.')); return; }
  const pick = el('select', { id: 'compare-with' }, ...others.map(o => el('option', { value: o }, state.session?.sources.find(x => x.name === o)?.title || o)));
  pick.value = compareWith;
  pick.addEventListener('change', () => { compareWith = pick.value; keepAddress(true); void showCompare(true); });
  comparePane.append(el('p', {}, el('label', { for: 'compare-with' }, 'Compare with '), pick));
  const holder = el('div', {});
  comparePane.append(holder);
  const open = (iri: string) => { setView('picture'); void focusOn(iri); };
  const more = async () => {
    const next = await api.compare(compareWith, compared!.offset + compared!.changed.length);
    compared = { ...next, offset: compared!.offset, changed: [...compared!.changed, ...next.changed] };
    clear(holder); holder.append(comparison(compared, open, () => void more()));
  };
  try {
    if (fresh || !compared) compared = await api.compare(compareWith, 0);
    holder.append(comparison(compared, open, () => void more()));
    announce(`Compared with ${compareWith}`);
  } catch (error) {
    holder.append(el('p', { class: 'warning' }, String((error as Error).message || error)));
  }
}

// Facets and start points, read from the source (change 040); a class opens as the table of its items when the source
// has data, otherwise as the class itself.
async function showFacets() {
  clear(facetsPane);
  const told = await api.facets().catch(() => ({ facets: [], start: [] }));
  facetsPane.append(...facetPanel(told, iri => { viewMenu.open(false); setView('picture'); void focusOn(iri); }, (iri, label) => {
    viewMenu.open(false);
    if (state.layers.data) {
      if (state.layer !== 'data') setLayer('data', false);
      state.dataClass = iri; setView('table');
      announce(`The items of ${label}`);
    } else { setView('picture'); void focusOn(iri); }
  }));
  return told;
}

// A picture or document beside the source: read through ProntoView as data, or from a published site's own copy.
async function readFile(term: string, file: LinkedFile): Promise<{ url: string; type: string }> {
  const told = await api.file(term, file.address);
  if (told.url) return { url: told.url, type: told.type || '' };
  const bytes = Uint8Array.from(atob(told.data || ''), c => c.charCodeAt(0));
  const type = told.type || 'application/octet-stream';
  if (file.kind === 'picture') return { url: `data:${type};base64,${told.data}`, type };
  return { url: URL.createObjectURL(new Blob([bytes], { type })), type };
}

// The address of what is shown (change 039): written as the person moves, read when the page opens and when the person
// goes back or forward.
let restoring = false;
// A source named in an address: by its name, or for a published source or a draft, by its name without "draft:".
function byAddress(name?: string): SourceInfo | undefined {
  const all = state.session?.sources || [];
  return name ? all.find(s => s.name === name) || all.find(s => s.name === `draft:${name}`) : undefined;
}
function keepAddress(push: boolean) {
  if (restoring || !state.session) return;
  // In a frame a step would be one of the page around it, whose Back button would then move the view and not the page.
  if (compact && framed()) push = false;
  const source = currentSource();
  if (!source) return;
  if (reading) { address.write({ source: source.name.replace(/^draft:/, ''), ...dataView.address(), ...arrived() }, push); return; }
  address.write({ source: source.name.replace(/^draft:/, ''), reading: source.open === 'data' ? 'ontology' : undefined, layer: state.layers.data ? state.layer : undefined, view: view === 'picture' && !(together.length && state.layer === 'data') ? undefined : view,
                  perspective: ontologyShown() && perspective !== 'hierarchy' ? perspective : undefined,
                  focus: state.focus?.focus.iri, class: view === 'table' ? (state.layer === 'data' ? state.dataClass : state.ontologyClass) || undefined : undefined,
                  q: view === 'table' ? tableFilter.value.trim() || undefined : undefined,
                  question: view === 'questions' ? chosenQuestion || undefined : undefined,
                  other: view === 'compare' ? compareWith || undefined : undefined, ...arrived() }, push);
}
// How the reader arrived is kept in the address as they move, so the way back and the marks outlive a reload (change 100).
let compact = false, back: { href: string; asked: string; label: string; words: string } | null = null;
function arrived(): address.Address {
  return { items: togetherAsked || undefined, back: back?.asked, 'back-label': back?.words || undefined, form: compact ? 'compact' : undefined };
}
// The way back and the form an address asks for. A return link that may not be followed is dropped, and the host's own stands.
let brandLeads: string | null | undefined = null;
function arrive(wanted: address.Address) {
  const href = returnLink(wanted.back);
  const words = returnLabel(wanted['back-label']);
  back = href ? { href, asked: wanted.back!, words, label: words || 'Back to the page you came from' } : null;
  compact = wanted.form === 'compact';
  document.body.classList.toggle('compact', compact);
  const own = state.session?.home, site = safe(own?.href);
  const to = back || (own && site ? { href: site, label: own.label } : null);
  if (to?.href !== brandLeads) { brandLeads = to?.href; renderFrame(brandLeads ?? null); }
  if (to) { home.href = to.href; home.textContent = to.label; }
  home.hidden = !to;
  // Beside the host's own page the reader has not left it, so the compact form offers a way back only in a window of its own.
  backLink.hidden = !back || (compact && framed());
  if (back) { backLink.href = back.href; backLink.title = back.label; backLink.replaceChildren(el('span', { 'aria-hidden': 'true' }, '\u2190 '), back.label); }
  if (framed()) for (const link of document.querySelectorAll<HTMLAnchorElement>('a.brand, a.home, a.back-link')) link.target = '_top';
  if (!startPane.hidden) return;
  skipToView(); nameText();
}
function skipToView() { if (compact) skipTo(reading ? '#data-pane' : '#view', 'Skip to the view'); else skipTo('#search', 'Skip to search'); }
async function applyAddress(asked: address.Address) {
  restoring = true;
  let wanted = asked;
  const marked = togetherAsked;
  try {
    arrive(asked);
    const source = byAddress(wanted.source);
    if (source && (source.name !== currentSource()?.name || reading !== readAsData(source, wanted))) {
      sourcePicker.value = source.name;
      await openSource(source.name, wanted);
      return;
    }
    const at = opening, focusBefore = focusAsked;
    wanted = (await takeNamed(asked, currentSource()?.name || '', () => at !== opening))!;
    if (at !== opening || focusAsked !== focusBefore) return;
    if (reading) { await dataView.open(wanted, false); return; }
    if (wanted.layer === 'data' || wanted.layer === 'ontology') if (wanted.layer !== state.layer && state.layers.data) setLayer(wanted.layer as Layer, false);
    await settle(wanted);
    if (togetherAsked !== marked) drawMarks();
  } finally { restoring = false; keepAddress(false); }
}
// The parts of an address that do not change the source: the view, the focus, the class and words of the table, the question.
async function settle(wanted: address.Address) {
  if (wanted.class) { if (state.layer === 'data') state.dataClass = wanted.class; else state.ontologyClass = wanted.class; }
  if (wanted.q !== undefined) tableFilter.value = wanted.q;
  if (wanted.question || wanted.view === 'questions') chosenQuestion = wanted.question || '';
  if (wanted.other) compareWith = wanted.other;
  // An address of a view that names no perspective is of the hierarchy, which addresses left unsaid before change 094.
  // Addresses from before perspectives (change 060) still open where they did: the taxonomy is the vocabulary's outline,
  // the rules view the rules' outline, and the text view the diagram as text.
  const legacy: Record<string, [Perspective, View]> = { taxonomy: ['vocabulary', 'outline'], rules: ['rules', 'outline'] };
  const old = wanted.view ? legacy[wanted.view] : undefined;
  if (wanted.view === 'text' && ontologyShown() && !document.body.classList.contains('diagram-text')) diagramText.click();
  const next = old ? old[1] : VIEWS.some(([v]) => v === wanted.view) ? wanted.view as View : 'picture';
  const wantedPerspective = old ? old[0] : PERSPECTIVES.some(([p]) => p === wanted.perspective) ? wanted.perspective as Perspective : 'hierarchy';
  if (wantedPerspective !== perspective) setPerspective(wantedPerspective, false);
  if (wanted.focus && wanted.focus !== state.focus?.focus.iri) await focusOn(wanted.focus, true, true);
  // The view's button is said to be pressed even when the view was already the one shown, as on a page just opened.
  if (next !== view || next === 'table' || next === 'outline' || next === 'questions' || next === 'compare'
      || viewButtons.get(next)!.getAttribute('aria-pressed') !== 'true') setView(next);
}
window.addEventListener('popstate', () => { if (startsHere() && ['', '#start', '#new', '#account'].includes(location.hash)) { showStart(location.hash === '#new'); arrive(address.read()); toAccount(); } else if (location.hash === '#build' && !reading) showGuide(); else void applyAddress(address.read()); });

function showRules() {
  clear(rulesList);
  const words = rulesFilter.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const match = (s: ShapeBrief) => words.every(w => `${s.label} ${s.iri} ${s.targets.map(t => t.label).join(' ')}`.toLowerCase().includes(w));
  const found = shapes.items.filter(match);
  rulesCount.textContent = shapes.total ? `${plural(found.length, 'shape')}${words.length ? ' match' : ''}` +
    (shapes.total > shapes.items.length ? `, of the first ${shapes.items.length.toLocaleString('en-GB')} of ${shapes.total.toLocaleString('en-GB')}` : '')
    : 'This source declares no rules yet. Open a class and use Add a rule to make one.';
  for (const shape of found.slice(0, 200)) {
    const summary = el('summary', {}, el('span', { class: 'rule-path' }, shape.label),
      shape.targets.length ? el('span', { class: 'rule-words' }, ` · applies to ${shape.targets.map(t => t.label).join(', ')}`) : null);
    const entry = el('details', { class: 'shape-entry', 'data-shape': shape.iri }, summary);
    entry.addEventListener('toggle', async () => {
      if (!entry.open || entry.dataset.loaded) return;
      entry.dataset.loaded = 'yes';
      const term = await api.term(shape.iri);
      const reader = term.rules ? new RuleReader(term.rules) : null;
      entry.append(...(reader ? reader.shapes().map(view => shapeCard(view, term.rules!.statements)) : []));
    });
    rulesList.append(entry);
  }
}
rulesFilter.addEventListener('input', () => showRules());

// Defining a rule on a class of a file of the person's own: a property shape on the class's shape, made with names
// rather than blank nodes, so every statement can be seen, changed and undone like any other.
const XSD = 'http://www.w3.org/2001/XMLSchema#', RDF_TYPE = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#type';
const VALUE_KINDS: [string, string][] = [['any', 'Anything'], ['text', 'Text'], ['number', 'A number'], ['whole', 'A whole number'],
  ['date', 'A date'], ['boolean', 'Yes or no'], ['web', 'A web address'], ['link', 'A link to a thing of a class'], ['list', 'One of a list of values']];
const DATATYPE_OF: Record<string, string> = { text: 'string', number: 'decimal', whole: 'integer', date: 'date', boolean: 'boolean', web: 'anyURI' };
function slug(text: string): string { return text.replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-|-$/g, '') || 'rule'; }

function ruleForm(term: Detail, isShape: boolean): HTMLElement {
  const form = el('form', { class: 'operation', 'aria-label': `Add a rule to ${term.label}` },
    el('label', {}, 'Property (IRI): what the rule is about', el('input', { name: 'path', type: 'url', list: 'known-predicates', required: true })),
    el('label', {}, 'Name (optional), such as Owner', el('input', { name: 'name', type: 'text' })),
    el('div', { class: 'row' },
      el('label', { class: 'check' }, el('input', { name: 'required', type: 'checkbox' }), 'Required'),
      el('label', { class: 'check' }, el('input', { name: 'single', type: 'checkbox' }), 'At most one value')),
    el('label', {}, 'Each value is', el('select', { name: 'kind' }, ...VALUE_KINDS.map(([value, text]) => el('option', { value }, text)))),
    el('label', { class: 'when-link' }, 'Of the class (IRI)', el('input', { name: 'class', type: 'url' })),
    el('label', { class: 'when-list' }, 'The allowed values, one per line', el('textarea', { name: 'values', rows: 3 })),
    el('label', {}, 'Pattern the text must match (optional, a regular expression)', el('input', { name: 'pattern', type: 'text' })),
    el('label', {}, 'Message when the rule is broken (optional)', el('input', { name: 'message', type: 'text' })),
    el('button', { type: 'submit' }, 'Add the rule'));
  const predicates = el('datalist', { id: 'known-predicates' }, ...COMMON.map(p => el('option', { value: p })));
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const data = new FormData(form);
    const get = (name: string) => String(data.get(name) ?? '').trim();
    const path = get('path');
    if (!path) return;
    const base = await namespace();
    const statements = term.rules?.statements || [];
    const subjects = new Set(statements.map(st => st.s.iri).filter(Boolean));
    let shape = isShape ? term.iri : (term.rules?.shapes || []).find(s => s.startsWith(base)) || '';
    const add: Triple[] = [];
    const say = (s: string, p: string, o: Part) => add.push({ subject: { iri: s }, predicate: { iri: p }, object: o });
    if (!shape) {
      shape = `${base}${slug(term.label || short(term.iri))}Shape`;
      say(shape, RDF_TYPE, { iri: SH + 'NodeShape' });
      say(shape, SH + 'targetClass', { iri: term.iri });
    }
    let rule = `${shape}-${slug(get('name') || short(path))}`;
    for (let n = 2; subjects.has(rule); n++) rule = `${shape}-${slug(get('name') || short(path))}-${n}`;
    say(shape, SH + 'property', { iri: rule });
    say(rule, RDF_TYPE, { iri: SH + 'PropertyShape' });
    say(rule, SH + 'path', { iri: path });
    if (get('name')) say(rule, SH + 'name', { value: get('name'), language: 'en' });
    if (data.get('required')) say(rule, SH + 'minCount', { value: '1', datatype: XSD + 'integer' });
    if (data.get('single')) say(rule, SH + 'maxCount', { value: '1', datatype: XSD + 'integer' });
    const kind = get('kind');
    if (DATATYPE_OF[kind]) say(rule, SH + 'datatype', { iri: XSD + DATATYPE_OF[kind] });
    if (kind === 'link') { say(rule, SH + 'nodeKind', { iri: SH + 'IRI' }); if (get('class')) say(rule, SH + 'class', { iri: get('class') }); }
    if (kind === 'list') {
      const values = get('values').split('\n').map(v => v.trim()).filter(Boolean);
      // The list of allowed values, its cells named after the rule so nothing in it is a blank node.
      values.forEach((value, i) => {
        const cell = `${rule}-in-${i + 1}`;
        if (i === 0) say(rule, SH + 'in', { iri: cell });
        say(cell, 'http://www.w3.org/1999/02/22-rdf-syntax-ns#first', { value });
        say(cell, 'http://www.w3.org/1999/02/22-rdf-syntax-ns#rest', { iri: i === values.length - 1 ? 'http://www.w3.org/1999/02/22-rdf-syntax-ns#nil' : `${rule}-in-${i + 2}` });
      });
    }
    if (get('pattern')) say(rule, SH + 'pattern', { value: get('pattern') });
    if (get('message')) say(rule, SH + 'message', { value: get('message'), language: 'en' });
    await sendChange(add, [], `Add a rule to ${term.label}`, term.iri);
    void reloadShapes();
  });
  const kind = form.querySelector('select')!;
  const show = () => { form.querySelector<HTMLElement>('.when-link')!.hidden = kind.value !== 'link';
                       form.querySelector<HTMLElement>('.when-list')!.hidden = kind.value !== 'list'; };
  kind.addEventListener('change', show); show();
  return el('div', {}, predicates, form);
}

function asTriple(st: RuleStatement): Triple | null {
  if (!st.s.iri) return null;
  let object: Part;
  if (st.o.iri) object = { iri: st.o.iri };
  else if (st.o.value === undefined) return null;
  else if (st.o.language) object = { value: st.o.value, language: st.o.language };
  else if (st.o.datatype && st.o.datatype !== XSD_STRING && st.o.datatype !== LANG_STRING) object = { value: st.o.value, datatype: st.o.datatype };
  else object = { value: st.o.value };
  return { subject: { iri: st.s.iri }, predicate: { iri: st.p }, object };
}
async function removeRule(rule: string, statements: RuleStatement[]) {
  const mine = statements.filter(st => st.s.iri === rule || st.s.iri?.startsWith(`${rule}-in-`) || (st.p === SH + 'property' && st.o.iri === rule));
  const remove = mine.map(asTriple).filter((t): t is Triple => !!t);
  await sendChange([], remove, 'Remove a rule');
  void reloadShapes();
}
async function reloadShapes() {
  shapes = (await api.overview()).shapes || { total: 0, items: [] };
  if (view === 'outline' && ontologyShown() && perspective === 'rules') showRules();
}

// Editing a file of the person's own: whole statements added and removed, each change kept and undoable.
const XSD_STRING = 'http://www.w3.org/2001/XMLSchema#string', LANG_STRING = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#langString';
const COMMON = ['http://www.w3.org/2000/01/rdf-schema#label', 'http://www.w3.org/2000/01/rdf-schema#comment',
  'http://www.w3.org/1999/02/22-rdf-syntax-ns#type', 'http://www.w3.org/2000/01/rdf-schema#subClassOf',
  'http://www.w3.org/2004/02/skos/core#prefLabel', 'http://www.w3.org/2004/02/skos/core#definition', 'http://www.w3.org/2004/02/skos/core#broader'];
const CLASS_TYPES = ['http://www.w3.org/2002/07/owl#Class', 'http://www.w3.org/2000/01/rdf-schema#Class'];

// Whether the open source's items can be changed through their owner: a data authoring service, or a file of one's own.
function itemsEditable(): boolean {
  const name = pickedSource() || state.session?.sources[0]?.name;
  return !!state.session?.sources.find(s => s.name === name)?.items_editable;
}
const itemContext: ItemContext = {
  token: '',
  reopen: async (iri, notice) => {
    state.notice = notice;
    state.session = await api.session();
    const now = currentSource();
    if (reading) {
      const [facets, overview] = await Promise.all([api.facets(), api.overview()]);
      state.mapping = overview.data || null;
      dataView.load(facets, questions, state.mapping);
      dataView.say(state.notice); state.notice = '';
      await focusOn(iri, false);
      return;
    }
    if (now) showStatus(now);
    await loadTree();
    await focusOn(iri, false);
    if (view === 'table') void showTable(true);
  },
  refresh: async (iri, notice) => { if (reading) dataView.say(notice); else state.notice = notice; await focusOn(iri, false); },
};

function fileEditable(): boolean {
  const name = pickedSource() || state.session?.sources[0]?.name;
  return !!state.session?.sources.find(s => s.name === name)?.file_editable;
}

async function sendChange(add: Triple[], remove: Triple[], note: string, focusAfter?: string) {
  const { revision } = await api.changes();
  const answer = await change(state.token, 'change', { base_revision: revision, add, remove, note });
  await afterChange(answer, note, focusAfter);
}

async function afterChange(answer: Changed, note: string, focusAfter?: string) {
  const found = answer.checks?.length ? ` ${plural(answer.checks.length, 'thing')} ${answer.checks.length === 1 ? 'does' : 'do'} not comply with the ontology.` : '';
  const text = answer.accepted ? `Saved: ${note}. Undo is in the panel.${found}${answer.whole ? ' The file could not take this change in place, so it was all written again in a plain layout.' : ''}`
    : `Not saved: ${answer.refusal}`;
  announce(text);
  // What was done, and Undo, are in the details; with those closed the page says it over the view.
  if (detailPane.hidden && detailsUnwanted) say(text);
  if (!answer.accepted) { detail.prepend(el('p', { class: 'warning', role: 'alert' }, text)); return; }
  state.checks = answer.checks;
  await showAgain(text, focusAfter ?? state.focus?.focus.iri, answer.renamed);
}
// The source as it is after a change, on the term wanted where it is still there.
async function showAgain(text: string, target?: string, renamed?: Record<string, string>) {
  state.notice = text;
  state.session = await api.session();
  const now = currentSource();
  if (now) { showStatus(now); nameAbout(); }
  if (state.layer === 'data') { state.mapping = (await api.overview()).data || null; showDataPanel(); }
  await loadTree();
  // The term in view may be gone, as after undoing its making: then the first term left, or the empty source.
  // A thing with no name may be called by another number once the file is read again.
  if (target) target = renamed?.[target] ?? target;
  if (target && !(await api.term(target).then(() => true, () => false))) target = undefined;
  target = target || (await api.roots()).items[0]?.iri || (await api.table('', 0)).rows[0]?.iri;
  if (target) await focusOn(target, false);
  else { emptySource(); detail.prepend(el('p', { class: 'notice', role: 'status' }, state.notice)); state.notice = ''; }
  if (view === 'table') void showTable(true);
  if (view === 'outline' && ontologyShown() && perspective === 'concepts') void showConcepts(true);
  if (view === 'outline' && ontologyShown() && perspective === 'vocabulary') void showTaxonomy(true);
}

// An edit the implementer accepted: its forms start again from the new revision.
const operationContext: OperationContext = {
  token: () => state.token,
  accepted: async (answer, text) => {
    aboutMenu.open(false);
    if (detailPane.hidden && detailsUnwanted) say(text);
    showSourceEdits();
    await showAgain(text, answer.made ?? state.focus?.focus.iri);
  },
};
function showSourceEdits() {
  const forms = state.editable ? sourceForms(state.operations, operationContext) : [];
  sourceEdits.replaceChildren(...(forms.length ? [el('h3', {}, 'Change this source'), ...forms] : []));
  sourceEdits.hidden = changeButton.hidden = !forms.length;
}
changeButton.addEventListener('click', event => {
  event.stopPropagation();      // the press that opens About is not a press outside it
  aboutMenu.open(true);
  sourceEdits.querySelector('summary')?.focus();
});

const graphContext = {
  send: sendChange, namespace, source: currentSource,
  undo: async () => {
    const { revision } = await api.changes();
    await afterChange(await change(state.token, 'undo', { base_revision: revision }), 'Undo the last change');
  },
};

function fileForms(term: { iri: string; types: string[] }): HTMLElement[] {
  const predicates = el('datalist', { id: 'known-predicates' }, ...COMMON.map(p => el('option', { value: p })));
  const add = el('form', { class: 'operation', 'aria-label': 'Add a statement' },
    el('label', {}, 'Property (IRI)', el('input', { name: 'predicate', type: 'url', list: 'known-predicates', required: true, value: COMMON[0] })),
    el('label', {}, 'Value is', el('select', { name: 'kind' }, el('option', { value: 'text' }, 'text'), el('option', { value: 'iri' }, 'a link to an IRI'))),
    el('label', {}, 'Value', el('input', { name: 'value', type: 'text', required: true })),
    el('label', {}, 'Language of the text (optional)', el('input', { name: 'language', type: 'text', value: 'en', size: 6 })),
    el('button', { type: 'submit' }, 'Add the statement'));
  add.addEventListener('submit', event => {
    event.preventDefault();
    const data = new FormData(add);
    const value = String(data.get('value') ?? '').trim(), language = String(data.get('language') ?? '').trim();
    const object: Part = data.get('kind') === 'iri' ? { iri: value } : language ? { value, language } : { value };
    void sendChange([{ subject: { iri: term.iri }, predicate: { iri: String(data.get('predicate')).trim() }, object }], [], 'Add a statement');
  });
  const isClass = term.types.some(t => CLASS_TYPES.includes(t));
  const base = term.iri.replace(/[^#/]*$/, '');
  const create = el('form', { class: 'operation', 'aria-label': 'Add a new term' },
    el('label', {}, 'New term (IRI)', el('input', { name: 'iri', type: 'url', required: true, value: base })),
    el('label', {}, 'Label', el('input', { name: 'label', type: 'text', required: true })),
    el('label', {}, 'Type (IRI)', el('input', { name: 'type', type: 'url', value: term.types[0] && isClass ? term.types[0] : (term.types[0] || CLASS_TYPES[0]) })),
    el('label', {}, isClass ? 'Subclass of (IRI, optional)' : 'Broader term (IRI, optional)', el('input', { name: 'parent', type: 'url', value: isClass ? term.iri : '' })),
    el('button', { type: 'submit' }, 'Add the term'));
  create.addEventListener('submit', event => {
    event.preventDefault();
    const data = new FormData(create);
    const iri = String(data.get('iri')).trim(), type = String(data.get('type') ?? '').trim(), parent = String(data.get('parent') ?? '').trim();
    const statements: Triple[] = [{ subject: { iri }, predicate: { iri: COMMON[0] }, object: { value: String(data.get('label')).trim(), language: 'en' } }];
    if (type) statements.push({ subject: { iri }, predicate: { iri: COMMON[2] }, object: { iri: type } });
    if (parent) statements.push({ subject: { iri }, predicate: { iri: isClass ? COMMON[3] : COMMON[6] }, object: { iri: parent } });
    void sendChange(statements, [], `Add ${String(data.get('label')).trim()}`, iri);
  });
  const undo = el('button', { type: 'button' }, 'Undo the last change');
  undo.addEventListener('click', () => void graphContext.undo());
  const narrower = isClass || currentSource()?.kind !== 'ontology' ? termForm(term.iri) : null;
  const plain = isClass && currentSource()?.kind === 'ontology' ? linkForms(term) : [];
  return [el('h3', {}, currentSource()?.draft ? 'Change this draft' : 'Change this file'), el('p', { class: 'note' }, currentSource()?.draft
    ? 'Changes are kept in this browser at once, with a history you can undo.'
    : currentSource()?.github ? 'Changes are kept in your copy, with a history you can undo, until you submit them to the owner. Only the statements you change are sent.'
    : 'Changes are written to the file at once and kept in a history. Everything else in the file is left as it was.'),
    ...(narrower ? [narrower] : []), ...plain,
    predicates, el('details', {}, el('summary', {}, 'Add a statement'), add), el('details', {}, el('summary', {}, 'Add a new term'), create), undo];
}

// Linking a class to another, and giving it a detail, in words rather than IRIs (change 059), so a person new to
// ontologies can build one. A link is an owl:ObjectProperty from this class to the class named; when the ontology has no
// class of that name, the class is made too. A detail is an owl:DatatypeProperty of the kind chosen. Each is one change,
// undone as any other, and its identifier is made from its name in the ontology's namespace.
const OWL_NS = 'http://www.w3.org/2002/07/owl#';
const DETAIL_KINDS = VALUE_KINDS.filter(([k]) => DATATYPE_OF[k]);
function identifier(base: string, name: string, lower: boolean): string {
  const words = name.split(/[^\p{L}\p{N}]+/u).filter(Boolean);
  const joined = lower ? words.map((w, i) => i ? w[0].toUpperCase() + w.slice(1) : w[0].toLowerCase() + w.slice(1)).join('')
    : words.map(w => w[0].toUpperCase() + w.slice(1)).join('');
  return base + (joined || 'term');
}
function linkForms(term: { iri: string; types: string[] }): HTMLElement[] {
  const listId = `known-classes-${Math.random().toString(36).slice(2, 8)}`;
  const known = el('datalist', { id: listId });
  const classes = api.table('', 0).then(t => t.rows.filter(r => r.kind && CLASS_TYPES.includes(r.kind)), () => [] as Row[]);
  void classes.then(rows => known.append(...rows.map(r => el('option', { value: r.label }))));
  const link = el('form', { class: 'operation', 'aria-label': 'Link it to another class' },
    el('label', {}, 'What the link says, such as \u201Cis staffed by\u201D', el('input', { name: 'name', type: 'text', required: true })),
    el('label', {}, 'The class it leads to (a new one is made if none has this name)', el('input', { name: 'to', type: 'text', list: listId, required: true })),
    el('button', { type: 'submit' }, 'Add the link'));
  link.addEventListener('submit', async event => {
    event.preventDefault();
    const data = new FormData(link);
    const name = String(data.get('name') ?? '').trim(), to = String(data.get('to') ?? '').trim();
    if (!name || !to) return;
    const base = await namespace();
    const found = (await classes).find(r => r.label.toLowerCase() === to.toLowerCase());
    const target = found?.iri || identifier(base, to, false), property = identifier(base, name, true);
    const add: Triple[] = [];
    if (!found) add.push({ subject: { iri: target }, predicate: { iri: COMMON[2] }, object: { iri: OWL_NS + 'Class' } },
                        { subject: { iri: target }, predicate: { iri: RDFS + 'label' }, object: { value: to, language: 'en' } });
    add.push({ subject: { iri: property }, predicate: { iri: COMMON[2] }, object: { iri: OWL_NS + 'ObjectProperty' } },
             { subject: { iri: property }, predicate: { iri: RDFS + 'label' }, object: { value: name, language: 'en' } },
             { subject: { iri: property }, predicate: { iri: DOMAIN }, object: { iri: term.iri } },
             { subject: { iri: property }, predicate: { iri: RANGE }, object: { iri: target } });
    await sendChange(add, [], `Link ${name} to ${to}`, term.iri);
  });
  const detailForm = el('form', { class: 'operation', 'aria-label': 'Give it a detail' },
    el('label', {}, 'The detail, such as \u201Cstart date\u201D', el('input', { name: 'name', type: 'text', required: true })),
    el('label', {}, 'Its kind', el('select', { name: 'kind' }, ...DETAIL_KINDS.map(([k, words]) => el('option', { value: k }, words)))),
    el('button', { type: 'submit' }, 'Add the detail'));
  detailForm.addEventListener('submit', async event => {
    event.preventDefault();
    const data = new FormData(detailForm);
    const name = String(data.get('name') ?? '').trim(), kind = String(data.get('kind') ?? 'text');
    if (!name) return;
    const property = identifier(await namespace(), name, true);
    await sendChange([
      { subject: { iri: property }, predicate: { iri: COMMON[2] }, object: { iri: OWL_NS + 'DatatypeProperty' } },
      { subject: { iri: property }, predicate: { iri: RDFS + 'label' }, object: { value: name, language: 'en' } },
      { subject: { iri: property }, predicate: { iri: DOMAIN }, object: { iri: term.iri } },
      { subject: { iri: property }, predicate: { iri: RANGE }, object: { iri: XSD + (DATATYPE_OF[kind] || 'string') } }], [], `Add the detail ${name}`, term.iri);
  });
  return [known, el('details', { class: 'add-link' }, el('summary', {}, 'Link it to another class'), link),
          el('details', { class: 'add-detail' }, el('summary', {}, 'Give it a detail'), detailForm)];
}

// Where a term sits in the taxonomy (change 049): the concepts a class falls into, and the classes in a concept.
function placeBlock(place: Place): HTMLElement {
  const block = el('section', { class: 'place', 'aria-label': 'In the taxonomy' });
  if (place.concepts.length) block.append(el('h3', {}, 'Falls into'), el('ul', {}, ...place.concepts.map(c =>
    el('li', {}, termButton(c), c.through ? el('span', { class: 'note' }, ' through ', termButton(c.through)) : null))));
  if (place.classes.total) {
    block.append(el('h3', {}, 'Classes in this concept'), el('ul', {}, ...place.classes.items.map(c => el('li', {}, termButton(c)))));
    const more = place.classes.total - place.classes.items.length;
    if (more > 0) block.append(el('p', { class: 'note' }, `and ${classesOf(more)} more through their superclasses`));
  }
  return block;
}
function termButton(term: Member, inPicture = false): HTMLButtonElement {
  const button = el('button', { type: 'button', class: 'link', title: term.iri }, term.label);
  button.addEventListener('click', () => { if (inPicture) setView('picture'); void focusOn(term.iri); });
  return button;
}
const classesOf = (n: number) => `${n.toLocaleString('en-GB')} ${n === 1 ? 'class' : 'classes'}`;

// The outline of the concepts (change 094): the schemes things are placed in first, as headings and areas with the things in
// each, then the lists of values with the links that take them. It is the text twin of the concepts drawn and mapped.
const NO_CONCEPTS = 'This source declares no concepts yet. A concept is a heading or an area that things are gathered under; the Vocabulary shows the terms found in the source.';
let conceptsShown = 0, conceptsTimer = 0;
const conceptsFind = el('input', { type: 'search', class: 'concepts-find', placeholder: 'Find a concept', 'aria-label': 'Find a concept' });
conceptsFind.addEventListener('input', () => {
  window.clearTimeout(conceptsTimer);
  conceptsTimer = window.setTimeout(() => void showConcepts(true), 250);
});
const inARow = (members: Member[]) => members.flatMap((m, i) => [i ? ', ' : '', termButton(m)]);
const useWords = (uses: ConceptUse[]) => uses.flatMap((u, i) => [i ? '; ' : '', termButton(u.link), ...(u.from ? [' of ', termButton(u.from)] : []),
  u.count ? ` (${u.count.toLocaleString('en-GB')})` : '']);
function conceptGroup(group: ConceptGroup): HTMLElement {
  const name = group.label || 'In no scheme';
  return el('section', { class: 'concept-group', 'aria-label': name },
    el('h4', {}, group.iri ? termButton({ iri: group.iri, label: name }) : name, el('span', { class: 'note' }, ` ${plural(group.total, group.areas ? 'concept' : 'value')}`)),
    group.definition ? el('p', {}, group.definition) : null,
    group.uses.length ? el('p', { class: 'concept-taken' }, 'Allowed as ', ...useWords(group.uses)) : null,
    group.total ? el('table', { class: 'terms concept-table' }, el('caption', { class: 'visually-hidden' }, `${name}: each concept, its meaning, its other names and ${group.areas ? 'the things in it' : 'what uses it'}`),
      el('thead', {}, el('tr', {}, ...['Concept', 'Meaning', 'Also called', group.areas ? 'Things in it' : 'Used by'].map(h => el('th', { scope: 'col' }, h)))), el('tbody', {}))
      : el('p', { class: 'note' }, 'Nothing here yet.'));
}
function conceptRow(c: ConceptEntry, areas: boolean, above: string): HTMLTableRowElement {
  const deeper = c.within - c.things.total, more = c.things.total - c.things.items.length;
  const inside = !areas ? el('td', {}, ...useWords(c.uses)) : el('td', {}, ...inARow(c.things.items), more > 0 ? ` and ${more.toLocaleString('en-GB')} more` : '',
    deeper > 0 ? `${c.things.total ? '; ' : ''}${deeper.toLocaleString('en-GB')} in the areas beneath` : '',
    c.within ? '' : 'Nothing here yet', c.uses.length ? el('span', { class: 'concept-uses' }, ' Used by ', ...useWords(c.uses)) : null);
  const head = el('th', { scope: 'row' }, termButton(c), above ? el('span', { class: 'visually-hidden' }, `, under ${above}`) : null,
    c.broader.length ? el('span', { class: 'note' }, ' also under ', ...inARow(c.broader)) : null);
  head.style.paddingLeft = `${8 + 22 * Math.min(c.depth, 8)}px`;
  return el('tr', { 'data-depth': c.depth }, head, el('td', {}, c.definition || ''), el('td', {}, c.synonyms.join(', ')), inside);
}
let conceptPath: string[] = [];
async function showConcepts(fresh: boolean) {
  const typing = document.activeElement === conceptsFind, q = conceptsFind.value.trim();
  const told: ConceptListing = await api.concepts(fresh ? 0 : conceptsShown, q);
  if (view !== 'outline' || perspective !== 'concepts' || q !== conceptsFind.value.trim()) return;
  if (fresh) {
    clear(conceptsPane); conceptsShown = 0; conceptPath = [];
    conceptsPane.append(el('h2', {}, 'Concepts'), el('p', { class: 'note', role: 'status' }, told.declared
      ? `${plural(told.counts.concepts, 'concept')} in ${plural(told.counts.schemes, 'scheme')}. A concept gathers things; the things themselves are in the Vocabulary.`
      : NO_CONCEPTS));
    if (told.declared) conceptsPane.append(el('div', { class: 'taxonomy-tools' }, conceptsFind));
    if (typing) conceptsFind.focus();
    let areas: boolean | null = null;
    told.schemes.forEach((group, at) => {
      if (group.areas !== areas) conceptsPane.append(el('h3', {}, group.areas ? 'Headings and areas' : 'Lists of values'));
      areas = group.areas;
      const drawn = conceptGroup(group);
      drawn.dataset.group = String(at);
      conceptsPane.append(drawn);
    });
    if (told.declared && !told.schemes.length) conceptsPane.append(el('p', { class: 'note' }, 'No concept has these words in its names.'));
    if (told.unplaced.total && !q) {
      const more = told.unplaced.total - told.unplaced.items.length;
      conceptsPane.append(el('section', { class: 'concept-unplaced', 'aria-label': 'Things in no area' }, el('h3', {}, 'Things in no area'),
        el('p', {}, ...inARow(told.unplaced.items), more > 0 ? ` and ${more.toLocaleString('en-GB')} more` : '')));
    }
    if (told.contexts.length && !q) conceptsPane.append(el('section', { class: 'concept-contexts', 'aria-label': 'Contexts' }, el('h3', {}, 'Contexts'),
      el('p', { class: 'note' }, 'A context says where a set of terms applies.'),
      el('table', { class: 'terms' }, el('caption', { class: 'visually-hidden' }, 'Each context, its meaning, the concepts it serves and the terms in it'),
        el('thead', {}, el('tr', {}, ...['Context', 'Meaning', 'Serves', 'Terms in it'].map(h => el('th', { scope: 'col' }, h)))),
        el('tbody', {}, ...told.contexts.map(c => el('tr', {}, el('th', { scope: 'row' }, termButton(c)), el('td', {}, c.definition || ''),
          el('td', {}, ...inARow(c.serves)), el('td', {}, ...inARow(c.includes))))))));
    keepAddress(false);
  }
  for (const c of told.items) {
    conceptPath.length = c.depth;
    conceptsPane.querySelector(`[data-group="${c.scheme}"] tbody`)!.append(conceptRow(c, told.schemes[c.scheme].areas, conceptPath[c.depth - 1] || ''));
    conceptPath[c.depth] = c.label;
  }
  conceptsShown += told.items.length;
  conceptsPane.querySelector('.concepts-more')?.remove();
  if (told.items.length && conceptsShown < told.total) {
    const more = el('button', { type: 'button', class: 'toggle concepts-more' }, `Show more: ${(told.total - conceptsShown).toLocaleString('en-GB')} left`);
    more.addEventListener('click', () => void showConcepts(false));
    conceptsPane.append(more);
  }
}

// The taxonomy view: a source's concept schemes, their concepts and the classes in each, with the classes in no concept;
// or, for a source that declares no concept, the taxonomy inferred from its distinct terms, which a person can describe
// and give synonyms to. It is a text view, so it is its own text equivalent.
let taxonomyShown = 0, taxonomyLetter = '', taxonomyTimer = 0, taxonomyChosen = false;
// Browsing a large taxonomy (change 052): an index of initial letters, each with how many concepts or terms it holds,
// and a box of words. A taxonomy larger than one page opens at its first letter rather than as one long list.
const taxonomyFind = el('input', { type: 'search', class: 'taxonomy-find', placeholder: 'Find in the taxonomy', 'aria-label': 'Find in the taxonomy' });
taxonomyFind.addEventListener('input', () => {
  window.clearTimeout(taxonomyTimer);
  taxonomyTimer = window.setTimeout(() => { taxonomyChosen = true; void showTaxonomy(true); }, 250);
});
function letterIndex(letters: { letter: string; count: number }[], chosen: string): HTMLElement {
  const pick = (letter: string) => { taxonomyLetter = letter; taxonomyChosen = true; void showTaxonomy(true); };
  const all = el('button', { type: 'button', class: 'letter', 'aria-pressed': String(!chosen) }, 'All');
  all.addEventListener('click', () => pick(''));
  return el('nav', { class: 'letter-index', 'aria-label': 'Letters of the taxonomy' }, all, ...letters.map(({ letter, count }) => {
    const button = el('button', { type: 'button', class: 'letter', 'aria-pressed': String(letter === chosen),
      'aria-label': `${letter === '#' ? 'Other' : letter}: ${count.toLocaleString('en-GB')}`, title: count.toLocaleString('en-GB') }, letter);
    button.addEventListener('click', () => pick(letter));
    return button;
  }));
}
const initialOf = (text: string) => {
  const up = Array.from(Array.from((text || '').trim().normalize('NFKD'))[0]?.toUpperCase() || '')[0] || '';
  return /^\p{L}$/u.test(up) ? up : '#';
};
async function showTaxonomy(fresh: boolean) {
  const typing = document.activeElement === taxonomyFind;
  if (fresh && !taxonomyChosen) { taxonomyLetter = ''; taxonomyFind.value = ''; }
  let told = await api.taxonomy(fresh ? 0 : taxonomyShown, taxonomyLetter, taxonomyFind.value.trim());
  if (fresh && !taxonomyChosen && told.letters.length > 1 && told.letters.reduce((n, l) => n + l.count, 0) > 200) {
    taxonomyLetter = told.letters[0].letter;
    told = await api.taxonomy(0, taxonomyLetter, '');
  }
  if (view !== 'outline' || perspective !== 'vocabulary') return;
  if (fresh) {
    clear(taxonomyPane); taxonomyShown = 0;
    const c = told.counts;
    taxonomyPane.append(el('h2', {}, 'Taxonomy'), el('p', { class: 'note', role: 'status' }, told.declared
      ? `${plural(c.schemes, 'concept scheme')}, ${plural(c.concepts, 'concept')} and ${classesOf(c.classes)}. ` +
        `${c.grouped.toLocaleString('en-GB')} of the classes fall into a concept, directly or through a superclass.`
      : `This source declares no concepts, so its taxonomy is inferred: ${plural(told.terms?.total || 0, 'distinct term')}, ` +
        'each a class or a concept placed under the broader term of its first use. Labels that read the same are one term. ' +
        'A link is not a term: each is shown with the classes it connects.'));
    taxonomyPane.append(el('div', { class: 'taxonomy-tools' }, taxonomyFind, letterIndex(told.letters, taxonomyLetter)));
    if (typing) taxonomyFind.focus();
    if (told.declared) taxonomyPane.append(el('h3', {}, 'Concepts and the classes in them'),
      el('table', { class: 'terms taxonomy-concepts' }, el('caption', { class: 'visually-hidden' }, 'Concepts, what each means and is also called, their broader concepts, schemes and classes'),
        el('thead', {}, el('tr', {}, ...['Concept', 'Meaning', 'Also called', 'Broader', 'Scheme', 'Classes in it'].map(h => el('th', { scope: 'col' }, h)))), el('tbody', {})));
    else {
      taxonomyPane.append(el('h3', {}, 'Terms found in this source'));
      if (!fileEditable()) taxonomyPane.append(el('p', { class: 'note' },
        'To describe these terms and give them synonyms, open your own copy of the file with Open a file, or start ProntoView on a file of your own.'));
      taxonomyPane.append(el('table', { class: 'terms taxonomy-terms' }, el('caption', { class: 'visually-hidden' }, 'Distinct terms, the broader term of each, its kind, its links, definition and synonyms'),
        el('thead', {}, el('tr', {}, ...['Term', 'Broader', 'Kind', 'Links', 'Definition', 'Synonyms', ...(fileEditable() ? [''] : [])].map(h => el('th', { scope: 'col' }, h)))),
        el('tbody', {})));
    }
    taxonomyPane.append(el('h3', {}, 'Classes in no concept'), el('ul', { class: 'taxonomy-lone' }));
    if (told.loose_links.total) {
      const loose = el('ul', { class: 'taxonomy-loose' }, ...told.loose_links.items.map(m => el('li', {}, termButton(m))));
      if (told.loose_links.total > told.loose_links.items.length)
        loose.append(el('li', {}, `and ${(told.loose_links.total - told.loose_links.items.length).toLocaleString('en-GB')} more`));
      taxonomyPane.append(el('h3', {}, 'Links that connect no class'), el('p', { class: 'note' },
        'These links name neither the class they start from (rdfs:domain) nor the class they lead to (rdfs:range), so they belong to no class yet.'), loose);
    }
    keepAddress(false);
  }
  const body = taxonomyPane.querySelector('tbody')!, lone = taxonomyPane.querySelector('.taxonomy-lone')!;
  // Without a chosen letter the rows are filed under a heading for each letter.
  let heading = taxonomyLetter ? '' : (body.dataset.letter || '');
  const file = (label: string, columns: number) => {
    if (taxonomyLetter) return;
    const letter = initialOf(label);
    if (letter === heading) return;
    heading = letter; body.dataset.letter = letter;
    body.append(el('tr', { class: 'letter-row' }, el('th', { colspan: columns, scope: 'rowgroup' }, letter === '#' ? 'Other' : letter)));
  };
  for (const concept of told.concepts?.items || []) {
    file(concept.label, 6);
    const inside = el('td', {}, el('ul', { class: 'taxonomy-classes' }, ...concept.classes.items.map(m => el('li', {}, termButton(m), m.definition ? el('span', { class: 'note' }, ` ${m.definition}`) : null, linkList(m.links)))));
    const more = concept.classes.total - concept.classes.items.length;
    if (more > 0) inside.append(` and ${classesOf(more)} through their superclasses`);
    body.append(el('tr', {}, el('th', { scope: 'row' }, termButton(concept)), el('td', {}, concept.definition || ''), el('td', {}, (concept.synonyms || []).join(', ')),
      el('td', {}, ...concept.broader.flatMap((m, i) => [i ? ', ' : '', termButton(m)])),
      el('td', {}, ...concept.schemes.flatMap((m, i) => [i ? ', ' : '', termButton(m)])), inside));
  }
  for (const term of told.terms?.items || []) { file(term.key, fileEditable() ? 7 : 6); body.append(...termRows(term)); }
  for (const m of told.ungrouped.items) lone.append(el('li', {}, termButton(m), linkList(m.links)));
  if (fresh && !told.ungrouped.total) lone.append(el('li', { class: 'empty' }, taxonomyLetter || told.q ? 'None here.'
    : told.counts.classes ? 'Every class falls into a concept.' : 'This source declares no classes.'));
  const page = Math.max(told.concepts?.items.length || 0, told.terms?.items.length || 0, told.ungrouped.items.length);
  taxonomyShown += page;
  taxonomyPane.querySelector('.taxonomy-more')?.remove();
  const total = Math.max(told.concepts?.total || 0, told.terms?.total || 0, told.ungrouped.total);
  if (taxonomyShown < total) {
    const more = el('button', { type: 'button', class: 'toggle taxonomy-more' }, 'Show more');
    more.addEventListener('click', () => void showTaxonomy(false));
    taxonomyPane.append(more);
  }
}

// The links a class takes part in (change 051), in words: "booking line to Booking line" for a link that starts from the
// class, "booking line from Booking" for one that leads to it. A link is always shown with the classes it connects.
function linkList(links: Link[]): HTMLElement | null {
  if (!links.length) return null;
  return el('ul', { class: 'term-links', 'aria-label': 'Links' }, ...links.map(l => el('li', { 'data-direction': l.direction },
    termButton(l), l.direction === 'out' ? ' to ' : ' from ', l.other ? termButton(l.other) : 'no class named',
    fileEditable() ? nameLink(l) : null)));
}
// Naming a link (change 052): a person clicks Name beside a link and gives it the words the team uses. The link's own
// rdfs:label is replaced through the same checked, undoable change as every other edit; nothing else of it changes.
const LINK_TYPES = ['http://www.w3.org/2002/07/owl#ObjectProperty', 'http://www.w3.org/2002/07/owl#DatatypeProperty',
                    'http://www.w3.org/1999/02/22-rdf-syntax-ns#Property'];
function nameLink(link: Member): HTMLElement {
  const holder = el('span', { class: 'name-link' });
  const open = el('button', { type: 'button', class: 'secondary small', 'aria-expanded': 'false', 'aria-label': `Name the link ${link.label}` }, 'Name');
  const input = el('input', { type: 'text', name: 'label', required: true, 'aria-label': `New name for ${link.label}` });
  input.value = link.label;
  const form = el('form', { class: 'operation name-link-form', hidden: true, 'aria-label': `Name the link ${link.label}` },
    input, el('button', { type: 'submit' }, 'Save'));
  open.addEventListener('click', () => {
    form.hidden = !form.hidden;
    open.setAttribute('aria-expanded', String(!form.hidden));
    if (!form.hidden) input.focus();
  });
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const wanted = input.value.trim();
    if (!wanted || wanted === link.label) { form.hidden = true; return; }
    const told = await api.term(link.iri);
    const remove = told.statements.filter(st => st.predicate === RDFS + 'label' && st.value !== undefined).map(st => tripleOf(link.iri, st));
    const add: Triple[] = [{ subject: { iri: link.iri }, predicate: { iri: RDFS + 'label' }, object: { value: wanted, language: 'en' } }];
    await sendChange(add, remove, `Name the link ${link.label} ${wanted}`);
  });
  holder.append(open, form);
  return holder;
}

// One distinct term of an inferred taxonomy, and, in a file of one's own, the form that describes it and gives it synonyms.
function termRows(term: TermRow): HTMLTableRowElement[] {
  const uses = el('td', {}, ...term.uses.flatMap((u, i) => [i ? ', ' : '', termButton(u), ` (${u.kind_label || 'no type'})`]));
  const row = el('tr', { 'data-key': term.key }, el('th', { scope: 'row' }, termButton(term)), el('td', {}, term.broader ? termButton(term.broader) : ''),
    uses, el('td', {}, linkList(term.links)), el('td', {}, term.definition || ''), el('td', {}, term.synonyms.join(', ')));
  if (!fileEditable()) return [row];
  const formRow = el('tr', { class: 'describe-row', hidden: true }, el('td', { colspan: 7 }, describeForm(term)));
  const describe = el('button', { type: 'button', class: 'secondary', 'aria-expanded': 'false' }, 'Describe');
  describe.setAttribute('aria-label', `Describe ${term.label}`);
  describe.addEventListener('click', () => {
    formRow.hidden = !formRow.hidden;
    describe.setAttribute('aria-expanded', String(!formRow.hidden));
    if (!formRow.hidden) formRow.querySelector<HTMLTextAreaElement>('textarea')?.focus();
  });
  row.append(el('td', {}, describe));
  return [row, formRow];
}

const SKOS_NS = 'http://www.w3.org/2004/02/skos/core#';
function describeForm(term: TermRow): HTMLFormElement {
  const definition = el('textarea', { name: 'definition', rows: 2 }), synonyms = el('textarea', { name: 'synonyms', rows: 2 });
  definition.value = term.definition || '';
  const form = el('form', { class: 'operation describe', 'aria-label': `Describe ${term.label}` },
    el('label', {}, `What ${term.label} means`, definition),
    el('label', {}, 'Synonyms, one per line', synonyms),
    el('button', { type: 'submit' }, 'Save'));
  // Only the term's own skos:definition and skos:altLabel are changed; other synonyms and definitions are left as they are.
  void api.term(term.iri).then(told => {
    synonyms.value = told.statements.filter(st => st.predicate === SKOS_NS + 'altLabel' && st.value !== undefined).map(st => st.value).join('\n');
    const own = told.statements.find(st => st.predicate === SKOS_NS + 'definition' && st.value !== undefined);
    if (own) definition.value = own.value || '';
  });
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const told = await api.term(term.iri);
    const add: Triple[] = [], remove: Triple[] = [];
    const said = (p: string, value: string): Triple => ({ subject: { iri: term.iri }, predicate: { iri: p }, object: { value, language: 'en' } });
    const meant = definition.value.trim();
    const defined = told.statements.filter(st => st.predicate === SKOS_NS + 'definition' && st.value !== undefined);
    if (!defined.some(st => st.value === meant) || defined.length > 1) {
      remove.push(...defined.map(st => tripleOf(term.iri, st)));
      if (meant) add.push(said(SKOS_NS + 'definition', meant));
    }
    const wanted = [...new Set(synonyms.value.split('\n').map(x => x.trim()).filter(Boolean))];
    const kept = told.statements.filter(st => st.predicate === SKOS_NS + 'altLabel' && st.value !== undefined);
    remove.push(...kept.filter(st => !wanted.includes(st.value!)).map(st => tripleOf(term.iri, st)));
    add.push(...wanted.filter(w => !kept.some(st => st.value === w)).map(w => said(SKOS_NS + 'altLabel', w)));
    if (!add.length && !remove.length) { announce('Nothing to save: the definition and synonyms are as they were.'); return; }
    await sendChange(add, remove, `Describe ${term.label}`, term.iri);
  });
  return form;
}

// The table of terms: every named term in label order with its definition and synonyms, a page at a time. It is the
// first view of a vocabulary, which is a list of terms rather than a web of relations, and is offered for any source.
let tableShown = 0, tableTimer = 0;
async function showTable(fresh: boolean) {
  const data = state.layer === 'data';
  if (fresh) {
    clear(tableBody); tableShown = 0; clear(tableHead);
    tableHead.append(...(data ? ['Item', 'Class', 'Description'] : ['Term', 'Definition', 'Synonyms']).map(h => el('th', { scope: 'col' }, h)));
    tableFilter.placeholder = data ? 'Filter the items' : 'Filter the terms';
    // In the data, the filter keeps the items of one class; in the ontology, only its classes or only its concepts
    // (change 066, in place of the parts the list of sources used to name).
    classFilter.hidden = data && !state.mapping?.classes.length;
    clear(classFilter);
    if (data) classFilter.append(el('option', { value: '' }, 'Every class'), ...(state.mapping?.classes || []).map(c =>
      el('option', { value: c.iri }, `${c.label} (${c.count.toLocaleString('en-GB')})`)));
    else classFilter.append(...ONTOLOGY_PARTS.map(([value, words]) => el('option', { value }, words)));
    classFilter.setAttribute('aria-label', data ? 'Only the items of one class' : 'Only the classes or only the concepts');
    classFilter.value = data ? state.dataClass : state.ontologyClass;
  }
  const query = tableFilter.value.trim(), ofClass = data ? state.dataClass : state.ontologyClass;
  const page = await api.table(query, tableShown, ofClass);
  if (tableFilter.value.trim() !== query) return;
  for (const row of page.rows) tableBody.append(tableRow(row, data));
  tableShown += page.rows.length;
  tableMore.hidden = tableShown >= page.total;
  if (fresh) keepAddress(false);
  const noun = data ? 'item' : state.ontologyClass === SKOS_CONCEPT ? 'concept' : state.ontologyClass ? 'class' : 'term';
  tableCount.textContent = page.total ? `${page.total.toLocaleString('en-GB')} ${page.total === 1 ? noun : noun === 'class' ? 'classes' : noun + 's'}${query ? ' match' : ''}, ${tableShown.toLocaleString('en-GB')} shown`
                                      : (query ? `No ${noun} matches.` : data ? 'There is no data here yet.' : 'This source has no terms yet.');
  clear(tableAdd);
  if (data && itemsEditable()) {
    const chosen = state.mapping?.classes.find(c => c.iri === state.dataClass);
    tableAdd.append(chosen ? addItemPanel(chosen.iri, chosen.label, itemContext)
                           : el('p', { class: 'note' }, 'Choose a class above to add an item of it, with the fields its rules give.'));
  } else if (state.editable) tableAdd.append(...addForms(state.operations, operationContext));
  else if (fileEditable()) tableAdd.append(data ? itemForm() : termForm());
}
function tableRow(row: Row, data = false): HTMLTableRowElement {
  const open = el('button', { type: 'button', class: 'link', title: row.iri }, row.label);
  open.addEventListener('click', () => { setView('picture'); void focusOn(row.iri); });
  const name = el('th', { scope: 'row' }, open, row.deprecated ? el('span', { class: 'warning' }, ' (deprecated)') : null);
  if (data) return el('tr', {}, name, el('td', {}, row.kind_label || (row.kind ? short(row.kind) : 'no class')), el('td', {}, row.definition || ''));
  return el('tr', {}, name, el('td', {}, row.definition || ''), el('td', {}, row.synonyms.join(', ')));
}
const OWL_CLASS = CLASS_TYPES[0], SKOS_CONCEPT = 'http://www.w3.org/2004/02/skos/core#Concept';
const ONTOLOGY_PARTS: [string, string][] = [['', 'Every term'], [OWL_CLASS, 'Only its classes'], [SKOS_CONCEPT, 'Only its concepts']];
classFilter.addEventListener('change', () => {
  if (state.layer === 'data') state.dataClass = classFilter.value; else state.ontologyClass = classFilter.value;
  void showTable(true);
});

// Adding an item of data: a named thing of one of the ontology's classes, which the rules then judge.
function itemForm(): HTMLElement {
  const classes = el('datalist', { id: 'known-classes' });
  const form = el('form', { class: 'operation', 'aria-label': 'Add an item' },
    el('label', {}, 'Name', el('input', { name: 'label', type: 'text', required: true })),
    el('label', {}, 'Of the class (IRI)', el('input', { name: 'class', type: 'url', list: 'known-classes', required: true, value: state.dataClass })),
    el('label', {}, 'Description (optional)', el('textarea', { name: 'description', rows: 2 })),
    el('label', {}, 'Identifier (IRI; made from the name when left empty)', el('input', { name: 'iri', type: 'url' })),
    classes, el('button', { type: 'submit' }, 'Add the item'));
  void api.table('', 0, '', 'ontology').then(page => classes.append(...page.rows.filter(r => CLASS_TYPES.includes(r.kind || ''))
    .map(r => el('option', { value: r.iri }, r.label))));
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const data = new FormData(form);
    const name = String(data.get('label') ?? '').trim(), cls = String(data.get('class') ?? '').trim();
    if (!name || !cls) return;
    const base = await namespace();
    const iri = String(data.get('iri') ?? '').trim() || base + name.replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-|-$/g, '').toLowerCase();
    const say = (predicate: string, object: Part): Triple => ({ subject: { iri }, predicate: { iri: predicate }, object });
    const statements = [say(RDF_TYPE, { iri: cls }), say(RDFS + 'label', { value: name, language: 'en' })];
    const description = String(data.get('description') ?? '').trim();
    if (description) statements.push(say(RDFS + 'comment', { value: description, language: 'en' }));
    await sendChange(statements, [], `Add ${name}`, iri);
  });
  return el('details', { class: 'add-term' }, el('summary', {}, 'Add an item'), form);
}
tableFilter.addEventListener('input', () => { window.clearTimeout(tableTimer); tableTimer = window.setTimeout(() => void showTable(true), 150); });
tableMore.addEventListener('click', () => void showTable(false));

// Adding a term to a file of the person's own: a concept to a vocabulary, a class to an ontology.
const SKOS = 'http://www.w3.org/2004/02/skos/core#', RDFS = 'http://www.w3.org/2000/01/rdf-schema#';
function termForm(parent = ''): HTMLElement {
  const kind = currentSource()?.kind || 'ontology', vocabulary = kind !== 'ontology';
  const form = el('form', { class: 'operation', 'aria-label': vocabulary ? `Add a term to the ${kind}` : 'Add a class to the ontology' },
    el('label', {}, 'Name', el('input', { name: 'label', type: 'text', required: true })),
    el('label', {}, 'Definition', el('textarea', { name: 'definition', rows: 2 })),
    el('label', {}, 'Synonyms, one per line', el('textarea', { name: 'synonyms', rows: 2 })),
    el('label', {}, vocabulary ? 'Broader term (IRI, optional)' : 'Subclass of (IRI, optional)', el('input', { name: 'parent', type: 'url', value: parent })),
    el('label', {}, 'Identifier (IRI; made from the name when left empty)', el('input', { name: 'iri', type: 'url' })),
    el('button', { type: 'submit' }, vocabulary ? 'Add the term' : 'Add the class'));
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const data = new FormData(form);
    const name = String(data.get('label') ?? '').trim();
    if (!name) return;
    const base = await namespace();
    const iri = String(data.get('iri') ?? '').trim() || base + name.replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-|-$/g, '').toLowerCase();
    const say = (predicate: string, object: Part): Triple => ({ subject: { iri }, predicate: { iri: predicate }, object });
    const statements: Triple[] = [
      say('http://www.w3.org/1999/02/22-rdf-syntax-ns#type', { iri: vocabulary ? SKOS + 'Concept' : 'http://www.w3.org/2002/07/owl#Class' }),
      say(vocabulary ? SKOS + 'prefLabel' : RDFS + 'label', { value: name, language: 'en' })];
    const definition = String(data.get('definition') ?? '').trim();
    if (definition) statements.push(say(vocabulary ? SKOS + 'definition' : RDFS + 'comment', { value: definition, language: 'en' }));
    for (const synonym of String(data.get('synonyms') ?? '').split('\n').map(t => t.trim()).filter(Boolean))
      statements.push(say(SKOS + 'altLabel', { value: synonym, language: 'en' }));
    const parent = String(data.get('parent') ?? '').trim();
    if (parent) statements.push(say(vocabulary ? SKOS + 'broader' : RDFS + 'subClassOf', { iri: parent }));
    const scheme = vocabulary ? schemeOf() : '';
    if (scheme) statements.push(say(SKOS + 'inScheme', { iri: scheme }));
    await sendChange(statements, [], `Add ${name}`, iri);
  });
  const words = parent ? (vocabulary ? 'Add a narrower term' : 'Add a subclass') : (vocabulary ? 'Add a term' : 'Add a class');
  return el('details', { class: 'add-term' }, el('summary', {}, words), form);
}
// The namespace new terms take: the header's, which every new file has, or the one most terms in the source share.
let header = '';
async function namespace(): Promise<string> {
  const overview = await api.overview();
  if (overview.namespace) return overview.namespace;
  if (header) return /[#/]$/.test(header) ? header : header + '#';
  return overview.namespaces?.[0]?.[0] || 'https://example.org/terms#';
}
function schemeOf(): string { return currentSource()?.kind !== 'ontology' ? header : ''; }

// Creating: a vocabulary, a taxonomy or an ontology, made from nothing. With a workspace (ProntoView started with
// --workspace) it is a Turtle file there; otherwise, and always on a hosted site, it is a draft kept in this browser,
// which every view and form treats as a source and which the person downloads as Turtle to keep.
type Made = drafts.Kind | 'graph';
const KINDS: [Made, string, string][] = [
  ['vocabulary', 'Vocabulary', 'A list of terms, each with its definition and synonyms. Opens as a table.'],
  ['taxonomy', 'Taxonomy', 'Terms arranged from broad to narrow, as a tree. Opens as a picture of the tree.'],
  ['ontology', 'Ontology', 'Classes of things, how they relate, and the rules they must meet. Opens as a picture.'],
  ['graph', 'Graph', 'Things and how they relate, such as people, ships and who sails which. Opens as a drawing of them.']];
function slugOf(text: string): string { return text.normalize('NFKD').replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-|-$/g, '').toLowerCase() || 'my-terms'; }
function createPanel(kind: Made = 'vocabulary'): HTMLElement[] {
  const cards = el('div', { class: 'cards', role: 'group', 'aria-label': 'What to create' }, ...KINDS.map(([value, title, words]) => {
    const card = el('button', { type: 'button', class: 'card', 'aria-pressed': String(value === kind), 'data-kind': value },
                    el('strong', {}, title), el('span', {}, words));
    card.addEventListener('click', () => { kind = value; ofGraph.hidden = kind !== 'graph'; cards.querySelectorAll('.card').forEach(c => c.setAttribute('aria-pressed', String(c === card))); });
    return card;
  }));
  // A graph may be written to an ontology that is open, and kept in any of the formats that hold one.
  const ontologies = (state.session?.sources || []).filter(s => s.kind !== 'data' && !s.ontology);
  const ofGraph = el('div', { class: 'of-graph', hidden: kind !== 'graph' },
    el('label', {}, 'Its ontology, which each change is checked against', el('select', { name: 'ontology' }, el('option', { value: '' }, 'None'),
      ...ontologies.map(s => el('option', { value: s.name }, s.title || s.name)))),
    el('label', {}, 'Kept as', el('select', { name: 'format' }, ...FORMATS.map(f => el('option', { value: f.name }, f.name)))));
  const title = el('input', { name: 'title', type: 'text', required: true });
  const space = el('input', { name: 'namespace', type: 'url', required: true, value: 'https://example.org/my-terms#' });
  let edited = false;
  space.addEventListener('input', () => { edited = true; });
  title.addEventListener('input', () => { if (!edited) space.value = `https://example.org/${slugOf(title.value)}#`; });
  const where = state.session?.workspace
    ? el('fieldset', { class: 'where-to' }, el('legend', {}, 'Keep it'),
        el('label', { class: 'check' }, el('input', { type: 'radio', name: 'where', value: 'file', checked: true }), 'As a file in your workspace'),
        el('label', { class: 'check' }, el('input', { type: 'radio', name: 'where', value: 'draft' }), 'As a draft in this browser'))
    : null;
  const form = el('form', { class: 'operation', 'aria-label': 'Create' },
    el('label', {}, 'Title', title),
    el('label', {}, 'Namespace: the address every term in it starts with, ending in # or /', space),
    el('label', {}, 'Description (optional)', el('textarea', { name: 'description', rows: 2 })),
    ofGraph, where, el('button', { type: 'submit' }, 'Create it'));
  const message = el('p', { class: 'message', role: 'status' });
  form.append(message);
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const data = new FormData(form);
    const body = { kind, title: String(data.get('title') ?? ''), namespace: String(data.get('namespace') ?? ''), description: String(data.get('description') ?? '') };
    const onto = kind === 'graph' ? ontologies.find(s => s.name === data.get('ontology')) : undefined;
    const graph = kind === 'graph' ? { format: String(data.get('format')), ontology: onto?.name || '' } : {};
    if (data.get('where') === 'file' && onto?.draft) { message.textContent = 'Not created: a file cannot be written to an ontology that is a draft in this browser. Keep the graph as a draft too'; return; }
    const answer = data.get('where') === 'file'
      ? await change(state.token, 'new', { ...body, ...graph, name: slugOf(body.title).slice(0, 64) })
      : await drafts.create({ ...body, ...graph, conforms: onto?.header || '' });
    if (!answer.accepted) { message.textContent = `Not created: ${answer.refusal}`; announce(message.textContent); return; }
    await opened(answer.source!, `Created ${body.title}`);
  });
  return [cards, form];
}
// The start page, in place of a source, where the host asks for one. Its address is #start; #new opens it at Create new.
const startsHere = () => !!document.querySelector('meta[name="prontoview-start"]');
function skipTo(address: string, words: string) {
  const skip = document.querySelector<HTMLAnchorElement>('.skip');
  if (skip) { skip.setAttribute('href', address); skip.textContent = words; }
}
function leaveStart() { startPane.hidden = true; skipToView(); document.body.classList.remove('starting'); }
function showStart(creating = false, push = false) {
  opening++; focusAsked++;  // a source still opening is dropped
  document.body.classList.add('starting');
  startPane.hidden = false;
  skipTo('#start', 'Skip to the content');
  startPane.replaceChildren(...startPage(state.session!.sources, { create: () => createPanel('ontology'), choose: () => filePicker.click(),
    show: source => void showFromStart(source), copy: source => void copySource(source), lasting: drafts.lasting(),
    saved: saving.savedSection, saves: !!state.session!.saving }, creating));
  if (push && location.hash !== '#start') history.pushState(null, '', '#start');
  if (creating) startPane.querySelector<HTMLElement>('.card')!.focus();
  else if (push) startPane.querySelector<HTMLElement>('h1')!.focus();
  window.scrollTo(0, 0);
}
// #account opens the start page at what the person saved in their account.
function toAccount() {
  if (location.hash !== '#account') return;
  const mine = startPane.querySelector<HTMLElement>('#account');
  mine?.scrollIntoView();
  mine?.focus();
}
// A source opened from the start page has a place of its own in the browser's history, so Back returns to the start page.
async function openFromStart(source: string) {
  history.replaceState(null, '', '#start');
  history.pushState(null, '', '#start');
  restoring = true;  // one place in the history, however many steps the opening takes
  try { await openSource(source); }
  finally { restoring = false; keepAddress(false); }
}
async function showFromStart(source: string) {
  sourcePicker.value = source;
  await openFromStart(source);
}
async function copySource(source: string) {
  const title = state.session?.sources.find(s => s.name === source)?.title || source;
  const answer = await drafts.copy(source).catch(error => ({ accepted: false, refusal: (error as Error).message, source: undefined }));
  if (!answer.accepted) { say(`Not copied: ${answer.refusal}`); return; }
  await opened(answer.source!, `Copied ${title}. Change it as you like: the original stays as it was`);
}
// Said where the person is looking: on the start page, or in the line beside the search.
function say(words: string) {
  const here = startPane.hidden ? toastWords : startPane.querySelector('.start-said');
  if (here) here.textContent = words;
  toast.hidden = here !== toastWords;
  announce(words);
}
copyButton.addEventListener('click', () => void copySource(pickedSource()));
startButton.addEventListener('click', () => showStart(false, true));
async function opened(source: string, note: string) {
  state.session = await api.session();
  fillPicker();
  sourcePicker.value = source;
  await (startPane.hidden ? openSource(source) : openFromStart(source));
  announce(note);
}
newButton.addEventListener('click', () => {
  // The Create panel takes the detail's place as a focus would, so a focus answered after it is dropped (change 054).
  focusAsked++;
  detail.removeAttribute('aria-busy');
  clear(detail);
  detail.append(el('h2', {}, 'Create'), el('p', { class: 'note' },
    'Make your own vocabulary, taxonomy, ontology or graph. Add terms from the table or the detail panel, set rules on classes, ' +
    'and undo any change. ' + (state.session?.workspace ? '' : state.session?.saving
      ? `It is kept in this browser. If you sign in and save it, a copy is stored in your ${state.session.saving.label} account. You can also download it.`
      : 'It is kept in this browser only: download it to keep it, or to open it with ProntoView on your computer.')), ...createPanel());
  showDetails(true); detail.focus();
});
openButton.addEventListener('click', () => filePicker.click());
const githubContext: GitHubContext = {
  token: '',
  show: (...nodes) => { focusAsked++; detail.removeAttribute('aria-busy'); clear(detail); detail.append(...nodes); showDetails(true); },
  opened: (source, note) => opened(source, note),
  refresh: async () => { state.session = await api.session(); const now = currentSource(); if (now) showStatus(now); },
};
githubButton.addEventListener('click', () => void openFromGitHub(githubContext));
const handoverContext: HandoverContext = { token: '', show: githubContext.show, opened: async (source, note) => { await opened(source, note); say(note); },
  send: (add, remove, note) => sendChange(add, remove, note), download };
// The guide takes the detail's place as Create does, and its address is #build, so a site can link straight to it.
function showGuide() {
  focusAsked++;
  detail.removeAttribute('aria-busy');
  clear(detail);
  detail.append(...guidePanel({ create: () => newButton.click(), open: () => filePicker.click(), local: !!state.session?.workspace }));
  showDetails(true); detail.focus();
}
guideButton.addEventListener('click', showGuide);
// Mapping a data file onto the open ontology: the file becomes a draft of data in this browser, read against that
// ontology's classes, properties and rules. Nothing is sent anywhere.
async function read(file: File, onto = '') {
  say(`Opening ${file.name}`);
  try { return await drafts.open(file.name, await drafts.textOf(file), onto, null, state.session?.sources); }
  catch (error) { return { accepted: false, refusal: (error as Error).message, source: undefined }; }
}
mapButton.addEventListener('click', () => dataPicker.click());
dataPicker.addEventListener('change', async () => {
  const file = dataPicker.files?.[0], onto = pickedSource();
  dataPicker.value = '';
  if (!file) return;
  const answer = await read(file, onto);
  if (!answer.accepted) { say(`Not mapped: ${answer.refusal}`); return; }
  await opened(answer.source!, `Mapped ${file.name} onto ${currentSource()?.title || onto}`);
});
async function openFile(file: File) {
  const answer = await read(file);
  if (!answer.accepted) { say(`Not opened: ${answer.refusal}`); return; }
  await opened(answer.source!, `Opened ${file.name} as a draft`);
}
filePicker.addEventListener('change', () => {
  const file = filePicker.files?.[0];
  filePicker.value = '';
  if (file) void openFile(file);
});
// A file dropped anywhere on the page opens as one chosen does, except where a source is read as data and nothing is made.
const carriesFile = (event: DragEvent) => !reading && !!event.dataTransfer?.types.includes('Files');
window.addEventListener('dragover', event => { if (carriesFile(event)) { event.preventDefault(); document.body.classList.add('dropping'); } });
window.addEventListener('dragleave', event => { if (!event.relatedTarget) document.body.classList.remove('dropping'); });
window.addEventListener('drop', event => {
  document.body.classList.remove('dropping');
  if (!carriesFile(event)) return;
  event.preventDefault();
  const file = event.dataTransfer!.files[0];
  if (file) void openFile(file);
});
downloadButton.addEventListener('click', async () => {
  const { name, type, text } = await drafts.file(pickedSource(), downloadAs.value as Format);
  download(name, type, text);
});
function download(name: string, type: string, text: string) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const save = el('a', { href: url, download: name, hidden: true });
  document.body.append(save); save.click(); save.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 10_000);
  announce(`Downloaded ${name}`);
}
// Deleting asks twice, on the button itself, so no dialog interrupts the page.
let deleteTimer = 0;
deleteButton.addEventListener('click', async () => {
  if (deleteButton.dataset.armed !== 'yes') {
    deleteButton.dataset.armed = 'yes'; deleteButton.textContent = 'Delete it: press again';
    deleteTimer = window.setTimeout(() => { deleteButton.dataset.armed = ''; deleteButton.textContent = 'Delete this draft'; }, 5000);
    return;
  }
  window.clearTimeout(deleteTimer);
  deleteButton.dataset.armed = ''; deleteButton.textContent = 'Delete this draft';
  const gone = pickedSource();
  const kept = saving.isSaved(gone), answer = await drafts.remove(gone);
  if (!answer.accepted) { say(`Not deleted: ${answer.refusal}`); return; }
  state.session = await api.session();
  fillPicker();
  announce(kept ? 'Deleted from this browser. It is still in your account' : 'Draft deleted');
  if (startsHere()) showStart(false, true);
  else if (state.session.sources.length) await openSource(state.session.sources[0].name); else { showBanner(); newButton.click(); }
});

function currentSource(): SourceInfo | undefined {
  const name = pickedSource() || state.session?.sources[0]?.name;
  return state.session?.sources.find(s => s.name === name);
}

// The list of sources names the ontology families there are to view (change 066): each ontology, taxonomy or vocabulary,
// followed by the data mapped onto it, once each. Which part of a source is shown, its taxonomy, its classes or its
// concepts, is chosen by the perspectives and views below the list, not by the list.
function family(sources: SourceInfo[]): SourceInfo[] {
  const shown = new Set<string>(), ordered: SourceInfo[] = [];
  const add = (s: SourceInfo) => { if (!shown.has(s.name)) { shown.add(s.name); ordered.push(s); } };
  for (const s of sources) {
    if (s.kind === 'data' && s.ontology && sources.some(o => o.name === s.ontology)) continue;
    add(s);
    for (const d of sources) if (d.kind === 'data' && d.ontology === s.name) add(d);
  }
  for (const s of sources) add(s);
  return ordered;
}
function fillPicker() {
  clear(sourcePicker);
  const own = state.session!.sources.filter(s => !s.draft);
  sourcePicker.append(...family(own).map(s => el('option', { value: s.name }, s.title || s.name)));
  const mine = state.session!.sources.filter(s => s.draft);
  if (mine.length && !reading) sourcePicker.append(el('optgroup', { label: 'Your drafts in this browser' },
    ...family(mine).map(s => el('option', { value: s.name }, `${s.title || s.name} (${s.kind})`))));
}
function pickedSource(): string {
  return sourcePicker.value;
}

function showBanner(source?: SourceInfo) {
  clear(about);
  toReview = 0; unsaved = false; nameAbout();
  state.operations = []; state.editable = false; showSourceEdits();
  const kind = !source ? 'ProntoView' : source.kind === 'vocabulary' ? 'Vocabulary' : source.kind === 'taxonomy' ? 'Taxonomy'
    : source.kind === 'data' ? 'Data' : 'Ontology';
  const onto = source?.ontology ? state.session?.sources.find(s => s.name === source.ontology) : undefined;
  bannerTitle.textContent = source ? source.title || source.name : 'Nothing is open yet';
  about.append(el('p', { class: 'eyebrow' }, kind, onto ? ` · mapped onto ${onto.title || onto.name}` : source?.ontology ? ' · its ontology is not open' : '',
                   source?.github ? ' · a copy from GitHub' : source?.database ? ' · from a database' : source?.file_editable && !source.draft ? ' · editable file' : '', source?.editable ? ' · edited through its authoring service' : '',
                   source?.draft ? ' · draft in this browser' : ''),
                el('h2', {}, bannerTitle.textContent), el('p', { class: 'where' }, home));
  if (source?.description) about.append(el('p', { class: 'lead' }, source.description));
  if (source?.draft) about.append(saving.savingLine(source.name, !!source.ontology, drafts.lasting()));
  downloadChoice.hidden = downloadButton.hidden = deleteButton.hidden = !source?.draft;
  if (source?.draft) offerFormats(source.name);
  copyButton.hidden = !source || !drafts.isPublishedSource(source.name) || readAsData(source);
  mapButton.hidden = !source || source.kind === 'data';
  const layers = source?.layers;
  layerSwitch.hidden = !(source && layers && (layers.data > 0 || source.kind === 'data'));
  if (source && layers && !layerSwitch.hidden) {
    layerButtons.get('ontology')!.textContent = `Ontology · ${plural(layers.ontology, 'term')}`;
    layerButtons.get('data')!.textContent = `Data · ${plural(layers.data, 'item')}`;
  }
  about.append(status);
}

// Only a relative or http(s) address becomes a link (the host's link back to its own site).
function safe(href: string | undefined): string | null {
  return href && (/^https?:\/\//i.test(href) || !/^[a-z][a-z0-9+.-]*:/i.test(href)) ? href : null;
}
// ProntoView's own masthead (change 028, the owner, 12 December 2026, 21:28). The viewer is downloaded and run on people's own
// machines, so it draws no host's menu and names no site but these three: its brand opens a menu of Dromopronto, Skill-O and
// dromologue.ai, on hover, focus or tap, with CSS alone. A host's frame is accepted and not drawn. Where the host names its own
// site (V-07), the brand is also a link back to it, so a click on the title returns there (change 067).
export const SITES: FrameLink[] = [
  { href: 'https://dromopronto.ai/', label: 'Dromopronto' },
  { href: 'https://skill-ontology.ai/', label: 'Skill-O' },
  { href: 'https://dromologue.ai/', label: 'dromologue.ai' },
];
function renderFrame(back: string | null) {
  clear(siteHeader);
  const parts = [el('span', { class: 'mark', 'aria-hidden': 'true' }), el('span', { class: 'brand-word' }, 'ProntoView')];
  const brand = back ? el('a', { class: 'brand', href: back }, ...parts) : el('span', { class: 'brand' }, ...parts);
  const panel = el('nav', { class: 'menu-panel sites', 'aria-label': 'Sites' }, el('div', { class: 'menu-col' },
    ...SITES.map(item => el('a', { href: item.href }, item.label))));
  siteHeader.append(el('div', { class: 'mast' }, el('div', { class: 'brand-menu' }, brand,
    el('button', { class: 'menu-open', type: 'button', 'aria-label': 'Open the ProntoView menu' }, el('span', { 'aria-hidden': 'true' }, '\u25BE')),
    panel), tools));
}

// Start: the session, the source picker, the tree and the first view.
async function start() {
  if (!mayBeShown()) {
    main.replaceChildren(el('main', { class: 'start-pane' }, el('h1', {}, 'ProntoView'),
      el('p', {}, 'This view cannot be shown inside another page. '), el('p', {}, el('a', { href: location.href, target: '_blank', rel: 'noopener' }, 'Open it in a window of its own'))));
    return;
  }
  state.token = document.querySelector<HTMLMetaElement>('meta[name="prontoview-token"]')?.content || '';
  itemContext.token = githubContext.token = handoverContext.token = state.token;
  // The builder kit: the archetypes, the open terms offered for each and their usual rules, which drafts are checked with.
  kit = await api.kit().catch(() => null);
  if (kit) drafts.useKit(kit.statements);
  state.session = await api.session();
  saving.prepare(state.session.saving, { opened, say, unsaved: is => { unsaved = is; nameAbout(); }, shown: () => (startPane.hidden && currentSource()?.draft ? pickedSource() : null) });
  githubButton.hidden = !state.session.github;
  // The host names its own site, and an address may name the page on it the reader came from (V-07, V-66).
  renderFrame(null);
  arrive(address.read());
  showBanner();
  fillPicker();
  sourcePicker.addEventListener('change', () => { taxonomyChosen = false; taxonomyLetter = ''; void openSource(sourcePicker.value); });
  const guideAsked = location.hash === '#build';
  startButton.hidden = !startsHere();
  const signed = await saving.returned();
  if (signed?.opened) return;
  if (startsHere() && ['', '#start', '#new', '#open', '#account'].includes(location.hash)) {
    const file = location.hash === '#open' ? await handedOver() : null;
    if (location.hash === '#open') history.replaceState(null, '', '#start');
    showStart(location.hash === '#new');
    toAccount();
    if (signed) say(signed.words);
    if (file) await openFile(file);
    return;
  }
  if (!state.session.sources.length) {
    say('No source is open.');
    if (guideAsked) showGuide(); else newButton.click();
    return;
  }
  // The address may name a source, a view and a term to open at (change 039); otherwise the first source opens.
  const wanted = address.read();
  const named = byAddress(wanted.source);
  const first = named || state.session.sources.find(s => s.open === 'data' && s.layers?.data) || state.session.sources[0];
  sourcePicker.value = first.name;
  restoring = true;
  try { await openSource(first.name, named ? wanted : undefined); }
  finally { restoring = false; if (!guideAsked || reading) keepAddress(false); }
  if (guideAsked && !reading) showGuide();
}
// Opening a source while another is still opening abandons the first, so no request names a term of the old source.
let opening = 0;
function readAsData(source: SourceInfo, wanted?: address.Address): boolean {
  return source.open === 'data' && !!source.layers?.data && wanted?.reading !== 'ontology';
}
// The detail panel says it is busy from the moment a source starts opening, since the term it still shows belongs to the
// source before, until the new source's first focus is shown or it turns out to have none (change 061).
async function openSource(name: string, wanted?: address.Address) {
  leaveStart();
  const mine = opening + 1, before = focusAsked;
  hush(); aboutMenu.open(false);
  detail.setAttribute('aria-busy', 'true');
  try { await openSourceNow(name, wanted); }
  finally { if (mine === opening && focusAsked === before) detail.removeAttribute('aria-busy'); }
}
async function openSourceNow(name: string, given?: address.Address) {
  const mine = ++opening, stale = () => mine !== opening, focusBefore = focusAsked, moved = () => focusAsked !== focusBefore;
  questions = []; chosenQuestion = ''; compared = null; compareWith = ''; taxonomyChosen = false; taxonomyLetter = '';
  useSource(name);
  const source = state.session!.sources.find(s => s.name === name)!;
  dataView.reset();
  showStatus(source);
  showBanner(source);
  if (source.draft) void saving.onOpened(source.name);
  setReading(readAsData(source, given), source);
  const wanted = await takeNamed(given, name, stale);
  if (stale()) return;
  const [overview] = await Promise.all([api.overview(),
    personalStore.open(name, state.token, !state.session!.read_only && !source.draft).then(showYourTags)]);
  if (stale()) return;
  state.mapping = overview.data || null; state.dataClass = ''; state.ontologyClass = '';
  state.layers = overview.layers || { ontology: source.terms, data: 0 };
  const layer = wanted?.layer === 'data' || wanted?.layer === 'ontology' ? wanted.layer as Layer : null;
  setLayer(layer && state.layers.data ? layer : source.kind === 'data' && state.layers.data ? 'data' : 'ontology', false);
  if (!state.layers.data && source.kind !== 'data') { useLayer(''); dataPanel.hidden = true; }
  if (reading) {
    const [asked, facets] = await Promise.all([api.questions().catch(() => ({ total: 0, items: [] as QuestionBrief[] })), api.facets().catch(() => ({ facets: [], start: [] }))]);
    if (stale()) return;
    questions = asked.items;
    dataView.load(facets, questions, state.mapping);
    await dataView.open(wanted || {}, false);
    return;
  }
  const [operations, tops, asked, facets] = await Promise.all([api.operations(), api.roots(),
    api.questions().catch(() => ({ total: 0, items: [] as QuestionBrief[] })), showFacets(), loadTree()]);
  if (stale()) return;
  questions = asked.items;
  viewButtons.get('questions')!.hidden = !questions.length;
  viewButtons.get('compare')!.hidden = !(source.comparable || []).length;
  state.operations = operations.operations; state.editable = operations.editable;
  showSourceEdits();
  state.history = []; mapPath.length = 0;
  header = overview.header || '';
  shapes = overview.shapes || { total: 0, items: [] };
  if (wanted && (wanted.focus || wanted.view)) {
    if (!wanted.focus) {
      const top = facets.start[0]?.iri || await ownStart(tops.items) || (await api.table('', 0)).rows[0]?.iri;
      if (stale()) return;
      if (top && !moved()) await focusOn(top, true, true);
    }
    await settle(wanted);
    void showReview();
    return;
  }
  // The first view opens on a term of the source's own (change 064): a class it only borrows, such as one from PROV or DCAT
  // that many of its classes fall under, is drawn but not chosen as the place to start.
  const first = facets.start[0]?.iri || (state.layer === 'data' && source.kind === 'data' ? await busiest() : undefined) || await ownStart(tops.items);
  if (source.kind === 'vocabulary') {
    setView('table');
    const top = first || (await api.table('', 0)).rows[0]?.iri;
    if (stale()) return;
    if (top && !moved()) await focusOn(top, true, true); else if (!top) emptySource();
    return;
  }
  // The view the person last chose for this source, kept with their marks, else the one shown now.
  const liked = personalStore.data.layout.view, likedPerspective = personalStore.data.layout.perspective;
  // With no choice made, an ontology whose things are placed in concepts opens on the concepts, its way in (change 094).
  setPerspective(PERSPECTIVES.some(([p]) => p === likedPerspective) ? likedPerspective as Perspective
    : perspectiveChosen ? perspective : overview.areas || source.kind === 'taxonomy' ? 'concepts' : 'hierarchy', false);
  const legacy: Record<string, [Perspective, View]> = { taxonomy: ['vocabulary', 'outline'], rules: ['rules', 'outline'] };
  if (liked && legacy[liked]) { setPerspective(legacy[liked][0], false); setView(legacy[liked][1]); }
  else if (liked && ['graph', 'picture', 'uml', 'table', 'map', 'outline', 'text'].includes(liked)) setView(liked as View);
  else setView(source.kind === 'data' && state.layer === 'data' ? 'graph' : ['table', 'map', 'outline', 'uml', 'text'].includes(view) ? view : 'picture');
  let start = first || (await api.table('', 0)).rows[0]?.iri;
  if (stale()) return;
  if (!start && state.layers.data && state.layer === 'ontology') {
    // An ontology layer with nothing in it but its header: show the data instead.
    setLayer('data', false);
    await loadTree();
    start = (await api.roots()).items[0]?.iri || (await api.table('', 0)).rows[0]?.iri;
    if (stale()) return;
  }
  if (start && !moved()) await focusOn(start, true, true); else if (!start) emptySource();
  void showReview();
}
function showStatus(source: SourceInfo) {
  githubStrip(githubPanel, source.name, source.github, githubContext);
  handoverStrip(handoverPanel, source, handoverContext);
  status.textContent = `${plural(source.triples, 'statement')} · ${source.draft ? 'draft' : `contract ${state.session!.contract.version}`}`;
}
function emptySource() {
  ring.show([]); clear(twin); clear(crumbs); clear(detail);
  detail.append(el('h2', {}, 'No terms yet'), el('p', { class: 'note' },
    fileEditable() ? 'Add the first term here; it is kept at once and can be undone.' : 'This source holds no terms.'));
  if (state.editable) detail.append(...addForms(state.operations, operationContext));
  if (!detailsUnwanted) showDetails(true);
  if (fileEditable() && currentSource()?.kind === 'data') { detail.append(...new GraphEditor(graphContext).first()); return; }
  if (fileEditable()) { const first = termForm() as HTMLDetailsElement; first.open = true; detail.append(first); }
}

// The ontology builder: the archetypes of modelling in colour, from Peter Coad, Eric Lefebvre and Jeff De Luca, Java
// Modeling in Color with UML (1999). A class names its archetype with arc:archetype, never as a superclass, and carries
// the archetype's usual rules as warnings. The kit is the wizard's, so the page builds as the wizard does.
let kit: Kit | null = null;
const ARC = 'https://dromologue.ai/ns/archetypes#', RV = 'https://dromologue.ai/ns/review#';
// The colour archetypes the ontology skills write with dmo:archetype, each read as the kit's archetype of the same meaning (change 094).
const DMO = 'https://ontology.dromologue.ai/method#';
const METHOD: Record<string, string> = { [DMO + 'MomentInterval']: ARC + 'MomentInterval', [DMO + 'Role']: ARC + 'Role',
  [DMO + 'Description']: ARC + 'Description', [DMO + 'Thing']: ARC + 'PartyPlaceThing' };
const SKOS_DEFINITION = 'http://www.w3.org/2004/02/skos/core#definition';

function archetypeOf(term: Detail): Archetype | null {
  const said = term.statements.find(s => (s.predicate === ARC + 'archetype' || s.predicate === DMO + 'archetype') && s.iri)?.iri;
  const named = term.archetype?.iri || (said && METHOD[said]) || said;
  return (named && kit?.archetypes.find(a => a.iri === named)) || null;
}
// The colour is shown as a swatch and always said in words, so nothing depends on seeing it.
function archetypeLine(a: Archetype): HTMLElement {
  return el('p', { class: 'archetype', 'data-colour': a.colour },
    el('span', { class: 'swatch', 'aria-hidden': 'true' }), `Archetype: ${a.label} (${a.colour}). ${a.definition}`);
}

function builderForm(near: string): HTMLElement {
  const base = near.replace(/[^#/]*$/, '');
  const choice = el('select', { name: 'archetype', required: true },
    ...kit!.archetypes.map(a => el('option', { value: a.iri }, `${a.label} (${a.colour})`)));
  const reuse = el('select', { name: 'reuse' });
  const fillReuse = () => {
    clear(reuse);
    reuse.append(el('option', { value: '' }, 'No open term'),
      ...(kit!.offered[choice.value] || []).filter(t => t.reuse !== 'Use').map(t =>
        el('option', { value: `${t.reuse}|${t.iri}` }, `${t.reuse === 'Specialise' ? 'Specialise' : 'Align to'} ${t.term}: ${t.why}`)));
  };
  choice.addEventListener('change', fillReuse);
  fillReuse();
  const form = el('form', { class: 'operation', 'aria-label': 'Add a thing by its archetype' },
    el('p', { class: 'note' }, 'Ask in this order: is it a moment or period to track (pink), a way of taking part (yellow), a catalogue-like ' +
      'description (blue)? If none, it is a party, place or thing (green).'),
    el('label', {}, 'Archetype', choice),
    el('label', {}, 'Name (letters, digits, - and _)', el('input', { name: 'name', type: 'text', required: true, pattern: '[A-Za-z0-9_\\-]+' })),
    el('label', {}, 'Label', el('input', { name: 'label', type: 'text', required: true })),
    el('label', {}, 'What it means', el('input', { name: 'definition', type: 'text', required: true })),
    el('label', {}, 'Open vocabulary term (optional)', reuse),
    el('button', { type: 'submit' }, 'Add the thing'),
    el('p', { class: 'note credit' }, kit!.credit));
  form.addEventListener('submit', event => {
    event.preventDefault();
    const data = new FormData(form);
    const name = String(data.get('name')).trim(), label = String(data.get('label')).trim(), archetype = String(data.get('archetype'));
    const chosen = kit!.archetypes.find(a => a.iri === archetype)!, cls = base + name, shape = cls + 'Usual';
    const t = (s: string, p: string, o: Part): Triple => ({ subject: { iri: s }, predicate: { iri: p }, object: o });
    const made: Triple[] = [t(cls, COMMON[2], { iri: CLASS_TYPES[0] }), t(cls, COMMON[0], { value: label }), t(cls, ARC + 'archetype', { iri: archetype }),
      t(cls, SKOS_DEFINITION, { value: String(data.get('definition')).trim() }),
      t(shape, COMMON[2], { iri: SH + 'NodeShape' }), t(shape, SH + 'targetClass', { iri: cls }), t(shape, SH + 'severity', { iri: SH + 'Warning' }),
      t(shape, SH + 'node', { iri: chosen.usual }), t(shape, COMMON[0], { value: `Usual rules of ${label}` })];
    const [how, open] = String(data.get('reuse') || '').split('|');
    if (open) {
      // An open term is declared where it is reused, never imported whole.
      made.push(t(open, COMMON[2], { iri: CLASS_TYPES[0] }), t(open, 'http://www.w3.org/2000/01/rdf-schema#isDefinedBy', { iri: open.replace(/[^#/]*$/, '') }));
      made.push(how === 'Specialise' ? t(cls, COMMON[3], { iri: open }) : t(cls, 'http://www.w3.org/2004/02/skos/core#closeMatch', { iri: open }));
    }
    void sendChange(made, [], `Add ${label}, a ${chosen.label}`, cls);
  });
  return form;
}

// The proposals of a draft: what was proposed, how sure the builder was, and the words in the document that suggested it.
async function showReview() {
  clear(reviewPanel);
  reviewPanel.hidden = true;
  const { proposals } = await api.review().catch(() => ({ proposals: [] as Proposal[] }));
  toReview = proposals.length; nameAbout();
  if (!proposals.length) return;
  reviewPanel.hidden = false;
  reviewPanel.append(el('h2', {}, `${plural(proposals.length, 'proposal')} to review`),
    el('p', { class: 'note' }, 'Accept a proposal to keep it and take its review marks away; reject it to take it away.'));
  const list = el('ul', { class: 'proposals' });
  for (const p of proposals) {
    const arche = p.archetype && kit?.archetypes.find(a => a.iri === p.archetype!.iri);
    const open = el('button', { type: 'button', class: 'link' }, p.label);
    open.addEventListener('click', () => void focusOn(p.iri));
    const item = el('li', { 'data-colour': arche ? arche.colour : '' }, open,
      ` · ${arche ? `${arche.label} (${arche.colour})` : 'no archetype'} · confidence ${p.confidence || 'not given'}`);
    if (p.quote) item.append(el('blockquote', {}, p.quote));
    if (p.document) item.append(el('p', { class: 'note' }, `From ${p.document}${p.location ? `, ${p.location}` : ''}`));
    if (fileEditable()) {
      const accept = el('button', { type: 'button' }, `Accept ${p.label}`), reject = el('button', { type: 'button', class: 'secondary' }, `Reject ${p.label}`);
      accept.addEventListener('click', () => void decide(p, 'accept'));
      reject.addEventListener('click', () => void decide(p, 'reject'));
      item.append(el('div', { class: 'decide' }, accept, reject));
    }
    list.append(item);
  }
  reviewPanel.append(list);
}

async function decide(p: Proposal, decision: 'accept' | 'reject') {
  const asTriple = (subject: string, s: Statement): Triple => ({ subject: { iri: subject }, predicate: { iri: s.predicate },
    object: s.iri ? { iri: s.iri } : s.language ? { value: s.value!, language: s.language } : s.datatype ? { value: s.value!, datatype: s.datatype } : { value: s.value! } });
  const term = await api.term(p.iri);
  let remove: Triple[];
  if (decision === 'accept') remove = term.statements.filter(s => s.predicate.startsWith(RV) && !s.blank).map(s => asTriple(p.iri, s));
  else {
    remove = term.statements.filter(s => !s.blank).map(s => asTriple(p.iri, s));
    const usual = await api.term(p.iri + 'Usual').catch(() => null);
    if (usual) remove.push(...usual.statements.filter(s => !s.blank).map(s => asTriple(usual.iri, s)));
  }
  await sendChange([], remove, `${decision === 'accept' ? 'Accept' : 'Reject'} ${p.label}`);
  await showReview();
}

void start().catch(error => say((error as Error).message));

// A graph opens on the thing in it with the most relationships among those first drawn, so there is something to follow.
async function busiest(): Promise<string | undefined> {
  const told = await api.diagram('data').catch(() => null), counts = new Map<string, number>();
  for (const e of told?.edges || []) for (const end of [e.from, e.to]) counts.set(end, (counts.get(end) || 0) + 1);
  const things = (told?.nodes || []).filter(n => n.element === 'item' && n.iri);
  return things.sort((a, b) => (counts.get(b.id) || 0) - (counts.get(a.id) || 0))[0]?.iri || undefined;
}

// The first view opens on a term of the source's own (change 064): a top it only borrows, such as a class from PROV or
// DCAT that its classes fall under, is drawn but not chosen as the place to start; its first child of the source's own is.
async function ownStart(tops: TreeItem[]): Promise<string | undefined> {
  const mine = (items: TreeItem[]) => items.find(t => t.element !== 'external');
  const top = mine(tops);
  if (top || !tops.length) return top?.iri;
  const under = await api.children(tops[0].iri).catch(() => ({ items: [] as TreeItem[] }));
  return (mine(under.items) ?? tops[0]).iri;
}
