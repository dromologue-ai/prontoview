// Build your own (change 059): one panel that shows a visitor, on a hosted site as well as locally, the three ways to
// build a vocabulary, taxonomy or ontology of their own: in this browser, with an AI app that has ProntoView's skills,
// or with ProntoView on their own computer. The skills download from the release this page was built from, so what the
// page says and what the visitor downloads always agree. Each guide opens as a page of ProntoView's own site, which the
// latest release publishes (change 068), rather than as a Markdown file on GitHub.
import { el } from './dom';

// The release this page belongs to. A release raises it with the package's version, and a test fails when they differ.
export const RELEASE = '0.30.1';
const REPOSITORY = 'https://github.com/dromologue-ai/prontoview';
// ProntoView's own site, where every guide is a page (tools/official_site.py writes them).
export const SITE = 'https://dromologue.ai/prontoview/';

// The skills a release carries, each as a zip to upload to an AI app. A test fails when a skill in skills/ is missing.
export const SKILLS: [string, string][] = [
  ['create-an-agent-skill', 'Package one part of the ontology and one role as a skill an AI app can use.'],
  ['create-an-ontology', 'Build an ontology with you from a blank page, in seven tasks and one of five designs.'],
  ['create-an-ontology-from-documents', 'Draw the terms from your own documents, then build the ontology from them.'],
  ['extend-an-ontology', 'Add to an ontology you already have, and set the version the change needs.'],
  ['map-an-ontology-to-data', 'Map the ontology onto your data sources, with provenance and a check against its rules.'],
  ['prontoview-ontology-wizard', 'How to run ProntoView\'s wizard with you and show you the result, where the app can run ProntoView.'],
  ['test-an-ontology', 'Check an ontology project and report every finding with its place and its fix.'],
];

export function skillAddress(name: string, release = RELEASE): string {
  return `${REPOSITORY}/releases/download/v${release}/${name}.zip`;
}
// A guide's page on the site: guides/NAME.html, where NAME is the file's name, or its folder's for a skill's SKILL.md.
export function guideAddress(path: string): string {
  const parts = path.split('/');
  const file = parts[parts.length - 1];
  const name = file === 'SKILL.md' ? parts[parts.length - 2] : file.replace(/\.md$/, '');
  return `${SITE}guides/${name}.html`;
}

export const GUIDES: [string, string][] = [
  ['docs/introduction.md', 'An introduction to ontologies'],
  ['docs/build-your-own.md', 'Build your own ontology: a step-by-step guide'],
  ['docs/wizard.md', 'The wizard, one question at a time'],
  ['docs/using.md', 'Using ProntoView: every view and form'],
  ['skills/create-an-ontology/SKILL.md', 'The create-an-ontology method in full'],
];

function link(href: string, text: string, extra: Record<string, string> = {}): HTMLAnchorElement {
  return el('a', { href, rel: 'noopener', ...extra }, text);
}

export interface GuideActions { create: () => void; open: () => void; local: boolean }

export function guidePanel(actions: GuideActions): HTMLElement[] {
  const create = el('button', { type: 'button', class: 'action', 'data-guide': 'create' }, 'Create one now');
  const open = el('button', { type: 'button', class: 'secondary', 'data-guide': 'open' }, 'Open a file from your computer');
  create.addEventListener('click', actions.create);
  open.addEventListener('click', actions.open);
  const install = `uv tool install 'prontoview[validate] @ git+${REPOSITORY}@v${RELEASE}'`;
  const steps = (...items: (string | Node)[][]) => el('ol', { class: 'guide-steps' }, ...items.map(parts => el('li', {}, ...parts)));
  return [
    el('h2', {}, 'Build your own'),
    el('p', { class: 'note' }, 'Make a vocabulary, a taxonomy or an ontology of your own. There are three ways; each gives you ' +
      'Turtle files, the standard text form of an ontology, that open in ProntoView anywhere.'),
    el('section', { class: 'guide-way', 'aria-label': 'In this browser' },
      el('h3', {}, '1. In this browser'),
      el('p', {}, actions.local
        ? 'Start here and now. With a workspace it is a file there; otherwise it is kept in this browser until you download it.'
        : 'Start here and now. Nothing you make is sent to this site: it is kept in this browser until you download it.'),
      el('div', { class: 'guide-buttons' }, create, open),
      steps(
        ['Choose ', el('strong', {}, 'Create one now'), ', pick a vocabulary, a taxonomy or an ontology, and give it a title.'],
        ['Add terms, or classes for an ontology, with the form in this panel. Each class has forms to add a subclass, ',
         el('strong', {}, 'link it to another class'), ' and ', el('strong', {}, 'give it a detail'), ', such as a date or a number.'],
        ['Add rules a record must meet, such as a detail that is required, from the class\'s rules form.'],
        ['Open ', el('strong', {}, 'Menu'), ' and choose ', el('strong', {}, 'Download as Turtle'), ' to keep it. Next time, ',
         el('strong', {}, 'Open a file'), ' brings it back.'])),
    el('section', { class: 'guide-way', 'aria-label': 'With an AI app' },
      el('h3', {}, '2. With an AI app'),
      el('p', {}, 'Download the skills and add them to an AI app that takes Agent Skills, such as Claude. Then ask it: ' +
        '\u201CBuild an ontology with me.\u201D It asks you one question at a time, or reads a document you give it, and ' +
        'gives you the Turtle files. Open them here with Open a file.'),
      el('ul', { class: 'guide-skills' }, ...SKILLS.map(([name, words]) => el('li', {},
        link(skillAddress(name), `${name}.zip`, { 'data-skill': name, download: `${name}.zip` }), ': ', words)))),
    el('section', { class: 'guide-way', 'aria-label': 'On your computer' },
      el('h3', {}, '3. On your computer'),
      el('p', {}, 'Install ProntoView, then run its wizard, which builds the ontology with you and opens it here when you finish. ' +
        'You need Python 3.11 or later and uv.'),
      el('pre', { class: 'guide-code' }, el('code', {}, `${install}\nprontoview wizard my-ontology --workspace ~/ontologies --open`))),
    el('section', { class: 'guide-way', 'aria-label': 'Guides' },
      el('h3', {}, 'Guides'),
      el('ul', { class: 'guide-links' }, ...GUIDES.map(([path, words]) => el('li', {}, link(guideAddress(path), words, { 'data-guide-link': path }))))),
  ];
}
