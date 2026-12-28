// What the page shows of saving in an account (spec 016, change 090): a line under a draft's title, and the person's saved
// ontologies on the start page. A draft is kept in this browser first and always; the account holds a copy of it, sent
// again after each change. The rules of signing in and asking are in account.ts.
import * as account from './account';
import * as drafts from './local';
import { announce, el } from './dom';

export interface SavingContext {
  /** A draft was made, or its contents were replaced: show it, and say the note. */
  opened: (source: string, note: string) => Promise<void>;
  /** The draft in view, or null where none is. */
  shown: () => string | null;
  /** Whether the account's copy of the draft in view could not be kept in step, so the page can say so in sight. */
  unsaved: (is: boolean) => void;
  /** Say something where the person is looking. */
  say: (words: string) => void;
}
type State = { is: 'saving' | 'saved' } | { is: 'failed'; why: string } | { is: 'conflict' };
const WAIT = 1500;  // milliseconds without a change before one is sent
const states = new Map<string, State & { at?: Date }>();
const line = el('div', { class: 'note draft-note saving-line' });
let context: SavingContext, timer = 0;
const waiting = new Set<string>();

const label = () => account.offered()!.label;
const ways = () => account.offered()!.ways ? ` with ${account.offered()!.ways}` : '';
const key = (source: string) => source.slice(drafts.DRAFT.length);
const time = (at: Date) => at.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' });
function button(words: string, what: string, act: () => void | Promise<void>, attributes: Record<string, string> = {}): HTMLButtonElement {
  const made = el('button', { type: 'button', class: 'secondary', 'data-saving': what, ...attributes }, words) as HTMLButtonElement;
  made.addEventListener('click', () => void act());
  return made;
}
const signIn = async (then = '') => {
  try { await account.signIn(then); } catch (error) { context.say(`Not signed in: ${(error as Error).message || `${label()} could not be reached`}`); }
};

export function prepare(told: account.Saving | null | undefined, given: SavingContext) {
  context = given;
  account.offer(told);
  if (!account.offered()) return;
  drafts.whenChanged(source => {
    if (!account.signedIn() || !account.links()[key(source)]) return;
    waiting.add(source);
    window.clearTimeout(timer);
    timer = window.setTimeout(flush, WAIT);
  });
  // A page being left or put away sends at once what it was about to.
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') flush(); });
}
function flush() {
  window.clearTimeout(timer);
  const all = [...waiting];
  waiting.clear();
  for (const source of all) void save(source);
}
function set(source: string, state: State & { at?: Date }) {
  const before = states.get(source);
  states.set(source, state);
  if (context.shown() === source) { draw(source); context.unsaved(state.is === 'failed' || state.is === 'conflict'); }
  if (state.is === 'failed' && !(before?.is === 'failed' && before.why === state.why)) announce(`Not saved in your account: ${state.why}`);
  if (state.is === 'conflict' && before?.is !== 'conflict') announce('Not saved in your account: it was changed somewhere else');
}

// One save at a time in this browser, so two tabs, or two quick changes, never send the same revision twice.
let turn: Promise<unknown> = Promise.resolve();
function inTurn(work: () => Promise<void>): Promise<void> {
  const next = turn.then(() => navigator.locks ? navigator.locks.request('prontoview-saving', work) as Promise<void> : work());
  turn = next.catch(() => undefined);
  return next;
}
async function save(source: string): Promise<void> {
  set(source, { is: 'saving' });
  try {
    await inTurn(async () => {
      await drafts.refresh();
      const { title, kind, revision, text } = await drafts.whole(source);
      const link = account.links()[key(source)];
      if (link && link.draft === revision) return;
      let made: { id: string; revision: number } | null = null;
      if (link) {
        try { made = await account.replace(link.id, { title, kind, text, revision: link.revision }); }
        catch (error) { if (!(error instanceof account.Gone)) throw error; }
      }
      made ??= await account.add({ title, kind, text });
      account.link(key(source), { id: made.id, revision: made.revision, draft: revision });
    });
    set(source, { is: 'saved', at: new Date() });
  } catch (error) {
    if (error instanceof account.Conflict) set(source, { is: 'conflict' });
    else set(source, { is: 'failed', why: (error as Error).message });
  }
}

/** The line under a draft's title: where it is kept, and what the person can do about it. */
export function savingLine(source: string, mapped: boolean, lasting: boolean): HTMLElement {
  const alone = lasting ? 'Kept only in this browser. Download it as Turtle to keep it safe.'
    : 'This browser does not keep it: it is lost when you close the page. Download it as Turtle to keep it.';
  if (!account.offered() || mapped) return el('p', { class: 'note draft-note' }, alone, account.offered() ? ' Data mapped onto an ontology is not saved in an account.' : '');
  draw(source);
  context.unsaved(['failed', 'conflict'].includes(states.get(source)?.is ?? ''));
  return line;
}
function draw(source: string) {
  const here = document.activeElement instanceof HTMLElement && line.contains(document.activeElement);
  const linked = !!account.links()[key(source)], state = states.get(source), its = `your ${label()} account`;
  const words = el('p', { role: 'status' }), buttons: HTMLElement[] = [];
  if (!account.signedIn()) {
    words.append(linked ? `Saved in ${its} until you signed out. Changes since then are only in this browser.` : 'Kept only in this browser.');
    buttons.push(button(linked ? 'Sign in to go on saving' : 'Sign in to save it', 'sign-in', () => signIn(source)));
    if (ways()) buttons.push(el('span', { class: 'note' }, `Sign in${ways()}, through ${label()}.`));
  } else if (state?.is === 'saving') words.append(`Saving in ${its}`);
  else if (state?.is === 'conflict') {
    words.append(`Not saved in ${its}: it was changed somewhere else since you opened it. What you have here is kept in this browser.`);
    buttons.push(button('Save mine as a new one', 'keep-both', async () => { account.link(key(source), null); await save(source); }),
      button('Open the one in my account', 'take-theirs', () => openItem(account.links()[key(source)].id, true)));
  } else if (state?.is === 'failed') {
    words.append(`Not saved in ${its}: ${state.why}. It is kept in this browser.`);
    buttons.push(button('Try again', 'save', () => save(source)));
  } else if (linked) words.append(state?.at ? `Saved in ${its} at ${time(state.at)}.` : `Saved in ${its}.`, ' Changes are saved as you make them.');
  else {
    words.append('Kept only in this browser.');
    buttons.push(button('Save to your account', 'save', () => save(source)));
  }
  line.replaceChildren(words, ...buttons);
  // A button that did its work is gone; the line takes its place, so a keyboard user is not sent to the top of the page.
  if (here) { line.tabIndex = -1; line.focus(); }
}

/** A draft was opened: bring in what was saved since from somewhere else, or send what was changed here and not yet saved. */
export async function onOpened(source: string): Promise<void> {
  const link = account.links()[key(source)];
  if (!account.signedIn() || !link || states.get(source)?.is === 'saving') return;
  try {
    const there = (await account.list()).find(item => item.id === link.id), mine = (await drafts.whole(source)).revision;
    if (!there) { account.link(key(source), null); if (context.shown() === source) draw(source); return; }
    if (there.revision === link.revision) { if (mine !== link.draft) await save(source); return; }
    if (mine !== link.draft) { set(source, { is: 'conflict' }); return; }
    if (context.shown() === source) await openItem(link.id);
  } catch (error) { set(source, { is: 'failed', why: (error as Error).message }); }
}

// Open what the account holds: in the draft already linked to it, unless that holds changes of its own, else in a new one.
async function openItem(id: string, apart = false): Promise<void> {
  try {
    const item = await account.read(id), at = Object.entries(account.links()).find(([, link]) => link.id === id);
    let into: string | null = null;
    if (at) {
      const mine = (await drafts.whole(drafts.DRAFT + at[0]).catch(() => null))?.revision;
      if (mine === undefined) account.link(at[0], null);
      else if (at[1].draft === mine) {
        into = drafts.DRAFT + at[0];
        if (at[1].revision === item.revision) { await context.opened(into, `Opened ${item.title}`); return; }
      } else if (apart) account.link(at[0], null);
      else { await context.opened(drafts.DRAFT + at[0], `Opened ${item.title}`); return; }
    }
    const answer = await drafts.openSaved(item, into);
    if (!answer.accepted) { context.say(`Not opened: ${answer.refusal}`); return; }
    account.link(key(answer.source!), { id, revision: item.revision, draft: Number(answer.revision) });
    states.delete(answer.source!);
    await context.opened(answer.source!, `Opened ${item.title} from your account`);
  } catch (error) { context.say(`Not opened: ${(error as Error).message}`); }
}

/** The start page's part: sign in, or what the person has saved. `mine` is the list of this browser's drafts beside it. */
export function savedSection(mine: HTMLElement | null): HTMLElement[] {
  if (!account.offered()) return [];
  const section = el('section', { class: 'start-saved', id: 'account', 'aria-label': 'Your account', tabindex: '-1' });
  if (!account.signedIn()) {
    section.append(el('h2', {}, 'Your account'), el('p', {}, `Sign in${ways()} to save what you make and open it on any computer. ${label()} keeps it, and it is free.`),
      button('Sign in', 'sign-in', () => signIn()));
    return [section];
  }
  const list = el('ul', { class: 'start-list' }), words = el('p', { class: 'note', role: 'status' }, 'Reading your account');
  const out = button('Sign out', 'sign-out', async () => {
    out.disabled = true;
    await account.signOut();
    announce('Signed out');
    const next = savedSection(mine)[0];
    if (mine) { mine.hidden = false; mine.querySelectorAll<HTMLElement>('li').forEach(li => { li.hidden = false; }); }
    next.append(el('p', { class: 'note' }, 'You are signed out. Work you opened is still kept in this browser: on a computer you share, delete it there.'));
    section.replaceWith(next);
    next.focus();
  });
  section.append(el('h2', {}, `Saved in your ${label()} account`), words, list, out);
  // A draft that is also in the account is listed once, with the account's.
  const listed = (items: account.Item[]) => {
    const linked = Object.entries(account.links()).filter(([, link]) => items.some(item => item.id === link.id)).map(([draft]) => drafts.DRAFT + draft);
    if (!mine) return;
    const rows = [...mine.querySelectorAll<HTMLElement>('li')];
    for (const li of rows) li.hidden = linked.includes(li.dataset.source || '');
    mine.hidden = rows.every(li => li.hidden);
  };
  const show = (items: account.Item[]) => {
    words.textContent = items.length ? '' : 'Nothing is saved yet. Open something you made, then choose Save to your account.';
    words.hidden = !!items.length;
    list.replaceChildren(...items.map(item => {
      const remove = button('Delete', 'delete', async () => {
        if (remove.dataset.armed !== 'yes') {
          remove.dataset.armed = 'yes'; remove.textContent = 'Delete it: press again';
          window.setTimeout(() => { remove.dataset.armed = ''; remove.textContent = 'Delete'; }, 5000);
          return;
        }
        try { await account.remove(item.id); }
        catch (error) { if (!(error instanceof account.Gone)) { context.say(`Not deleted: ${(error as Error).message}`); return; } }
        const at = Object.entries(account.links()).find(([, link]) => link.id === item.id);
        if (at) account.link(at[0], null);
        show(items.filter(other => other !== item));
        context.say(`Deleted ${item.title} from your account${at ? '. The copy in this browser is still here' : ''}`);
        section.focus();
      }, { 'aria-label': `Delete: ${item.title}` });
      const when = new Date(item.changed * 1000).toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' });
      return el('li', {}, el('div', {}, el('strong', {}, item.title), el('span', { class: 'note' }, `Saved ${when}`)),
        el('div', { class: 'start-row-buttons' }, button('Open', 'open', () => openItem(item.id), { 'aria-label': `Open: ${item.title}` }), remove));
    }));
    listed(items);
  };
  account.list().then(show, error => {
    words.textContent = `Your saved ontologies could not be read: ${(error as Error).message}`;
    if (error instanceof account.SignedOut) section.replaceWith(...savedSection(mine));
  });
  return [section];
}

/** The person has come back from signing in: null when they have not, else what to say on the start page, or `opened`
 *  when the draft they signed in to save has been opened and saved. */
export async function returned(): Promise<{ opened: boolean; words: string } | null> {
  const back = await account.finish();
  if (!back) return null;
  if (back.refusal) return { opened: false, words: back.refusal };
  if (!drafts.isDraft(back.then) || !drafts.isHeld(back.then)) return { opened: false, words: `Signed in to ${label()}` };
  await context.opened(back.then, `Signed in to ${label()}`);
  if (!account.links()[key(back.then)]) await save(back.then);
  return { opened: true, words: '' };
}
/** Whether a draft is also in the account of the person signed in. */
export const isSaved = (source: string) => account.signedIn() && !!account.links()[key(source)];
