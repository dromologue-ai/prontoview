// Proposing a change to an ontology's owner through GitHub (spec 014, change 083): sign in, pick a repository and a file,
// edit a copy with every form the page has, look at what changed, and submit it as a pull request. The local server
// makes every call to GitHub and holds the sign-in; this page is never given the token. A read-only host offers none of it.
import { announce, el, plural } from './dom';

export interface GitHubCopy { repository: string; branch: string; path: string; changed: boolean; proposal: { number: number; address: string } | null }
type Copy = Pick<GitHubCopy, 'repository' | 'branch' | 'path' | 'proposal'>;
interface Status { login: string | null; can_sign_in: boolean; copies: Copy[] }
interface Files { repository: string; branch: string; files: { path: string; size: number }[]; complete: boolean }
interface Preview extends GitHubCopy { added: number; removed: number; whole: boolean; diff: string; more_lines: number; login: string | null; direct?: boolean; moved?: boolean }

export interface GitHubContext {
  token: string;
  /** Show these in the detail panel, in place of what is there. */
  show: (...nodes: Node[]) => void;
  /** A source was opened or put back: show it, and say the note. */
  opened: (source: string, note: string) => Promise<void>;
  /** The open source's own standing changed, such as a pull request made. */
  refresh: () => Promise<void>;
}

class Refused extends Error { constructor(words: string, readonly link?: string) { super(words); } }

async function read<T>(what: string, params: Record<string, string> = {}): Promise<T> {
  const response = await fetch(`api/github/${what}?${new URLSearchParams(params)}`, { credentials: 'same-origin' });
  const body = await response.json();
  if (!response.ok) throw new Refused(body.error || `The server answered ${response.status}`);
  return body as T;
}
async function tell<T>(token: string, what: string, body: Record<string, unknown> = {}): Promise<T> {
  const response = await fetch(`api/github/${what}`, { method: 'POST', credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json', 'X-ProntoView-Token': token }, body: JSON.stringify(body) });
  const answer = await response.json();
  if (!answer.accepted) throw new Refused(answer.refusal || answer.error || 'The request was refused', answer.link || undefined);
  return answer as T;
}

function web(href: string, text: string, extra: Record<string, string> = {}): HTMLElement {
  return /^https?:\/\//i.test(href) ? el('a', { href, target: '_blank', rel: 'noopener noreferrer', ...extra }, text) : el('span', {}, text);
}
function heading(text: string): HTMLHeadingElement { return el('h2', { tabindex: '-1' }, text); }
const message = () => el('p', { class: 'message', role: 'status' });
/** Say why something failed, with a way on where GitHub leaves one. */
function fail(where: HTMLElement, error: unknown) {
  const refused = error as Refused;
  where.replaceChildren(refused.message, ...(refused.link ? [' ', web(refused.link, 'Open the pull request on GitHub')] : []));
}
/** Run one step with its button held, so it is not sent twice. */
async function step(button: HTMLButtonElement, where: HTMLElement, doing: string, act: () => Promise<void>) {
  button.disabled = true; where.textContent = doing;
  try { await act(); } catch (error) { fail(where, error); }
  button.disabled = false;
}
const placeOf = (c: Copy) => `${c.path} in ${c.repository}, branch ${c.branch}`;

/** The panel that opens an ontology from GitHub: signing in first, then the repository and the file. */
export async function openFromGitHub(context: GitHubContext) {
  const title = heading('Open from GitHub'), said = message();
  context.show(title, el('p', { class: 'note' }, 'Edit an ontology kept in a GitHub repository, and send your change to its owner to review. ' +
    'You edit a copy on this computer; nothing is sent until you submit it, and the owner decides whether to take it.'), said);
  title.focus();
  let status: Status;
  said.textContent = 'Asking GitHub who is signed in…';
  try { status = await read<Status>('status'); } catch (error) { fail(said, error); return; }
  if (!title.isConnected) return;
  said.textContent = '';
  if (status.login) choose(context, status, title); else signIn(context, status, title);
}

function signIn(context: GitHubContext, status: Status, title: HTMLElement) {
  const said = message();
  if (!status.can_sign_in) {
    title.parentElement!.append(el('p', { class: 'warning' }, 'This copy of ProntoView is not registered with GitHub, so it cannot sign you in. ' +
      'Start it with a GitHub token in PRONTOVIEW_GITHUB_TOKEN, or with --github-client and the client ID of an OAuth app of your own.'));
    return;
  }
  const hidden = el('input', { type: 'checkbox', name: 'private' });
  const start = el('button', { type: 'submit' }, 'Sign in with GitHub');
  const form = el('form', { class: 'operation', 'aria-label': 'Sign in with GitHub' },
    el('p', { class: 'note' }, 'GitHub will ask you to let ProntoView write to your public repositories, which is the least it allows for a pull request. ' +
      'ProntoView uses it only when you press Submit. The sign-in is kept in memory and ends when ProntoView stops.'),
    el('label', { class: 'check' }, hidden, 'Include private repositories'), start, said);
  form.addEventListener('submit', event => {
    event.preventDefault();
    void step(start, said, 'Asking GitHub for a code…', async () => {
      const told = await tell<{ code: string; address: string; interval: number }>(context.token, 'sign-in', { private: hidden.checked });
      const code = el('output', { class: 'github-code' }, told.code), waiting = message();
      const steps = el('div', { class: 'operation github-steps' },
        el('p', {}, 'Type this code into GitHub\'s own page, then come back here:'), code,
        el('p', {}, web(told.address, 'Open GitHub to enter the code', { class: 'action', 'data-github': 'enter' })), waiting);
      form.replaceWith(steps);
      waiting.textContent = 'Waiting for you to finish on GitHub…';
      announce(`Your code is ${told.code.split('').join(' ')}`);
      const again = async () => {
        if (!steps.isConnected) return;       // the person went elsewhere in the page
        try {
          const now = await tell<{ waiting?: boolean; interval?: number }>(context.token, 'check');
          if (now.waiting) { window.setTimeout(() => void again(), (now.interval || 5) * 1000 + 200); return; }
          if (steps.isConnected) await openFromGitHub(context);
        } catch (error) {
          fail(waiting, error);
          const retry = el('button', { type: 'button', class: 'secondary' }, 'Start again');
          retry.addEventListener('click', () => void openFromGitHub(context));
          steps.append(retry);
        }
      };
      window.setTimeout(() => void again(), told.interval * 1000 + 200);
    });
  });
  title.parentElement!.append(form);
}

function choose(context: GitHubContext, status: Status, title: HTMLElement) {
  const panel = title.parentElement!, said = message();
  const out = el('button', { type: 'button', class: 'link' }, 'Sign out');
  out.addEventListener('click', () => void step(out, said, 'Signing out…', async () => { await tell(context.token, 'sign-out'); await openFromGitHub(context); }));
  panel.append(el('p', { class: 'github-who' }, el('span', {}, `Signed in as ${status.login}.`), ' ', out));
  const open = (button: HTMLButtonElement, where: HTMLElement, copy: { repository: string; branch: string; path: string }) => step(button, where, `Opening ${copy.path}…`, async () => {
    const told = await tell<{ source: string; resumed: boolean }>(context.token, 'open', copy);
    await context.opened(told.source, told.resumed ? `Carried on with your change to ${copy.path}` : `Opened ${copy.path} to edit`);
  });
  if (status.copies.length) panel.append(el('h3', {}, 'Carry on with a change'), el('ul', { class: 'github-copies' }, ...status.copies.map(copy => {
    const go = el('button', { type: 'button', class: 'link' }, placeOf(copy));
    go.addEventListener('click', () => void open(go, said, copy));
    return el('li', {}, go);
  })));
  const known = el('datalist', { id: 'github-repositories' });
  const name = el('input', { name: 'repository', type: 'text', list: 'github-repositories', required: true, autocomplete: 'off', spellcheck: 'false', placeholder: 'owner/name' });
  const branch = el('input', { name: 'branch', type: 'text', autocomplete: 'off', spellcheck: 'false' });
  const find = el('button', { type: 'submit' }, 'Find its ontologies');
  const found = el('div', { class: 'github-files' });
  const form = el('form', { class: 'operation', 'aria-label': 'Choose the repository' },
    el('label', {}, 'Repository: choose one of yours, or give any repository\'s name or address', name), known,
    el('label', {}, 'Branch (optional; the main one when left empty)', branch), find);
  void read<{ repositories: { name: string; description: string | null }[] }>('repositories')
    .then(told => known.append(...told.repositories.map(r => el('option', { value: r.name }, r.description || ''))))
    .catch(error => fail(said, error));
  form.addEventListener('submit', event => {
    event.preventDefault();
    found.replaceChildren();
    void step(find, said, 'Looking for Turtle and N-Triples files…', async () => {
      const told = await read<Files>('files', { repository: name.value, branch: branch.value });
      said.textContent = told.files.length ? '' : `${told.repository} has no Turtle (.ttl) or N-Triples (.nt) file on its branch ${told.branch}.`;
      if (!told.files.length) return;
      const list = heading(`${plural(told.files.length, 'file')} in ${told.repository}`);
      const narrow = el('input', { type: 'search', 'aria-label': 'Filter the files', placeholder: 'Filter the files' });
      const rows = told.files.map(file => {
        const go = el('button', { type: 'button', class: 'link' }, file.path);
        go.addEventListener('click', () => void open(go, said, { repository: told.repository, branch: told.branch, path: file.path }));
        return el('li', {}, go);
      });
      narrow.addEventListener('input', () => rows.forEach((row, i) => { row.hidden = !told.files[i].path.toLowerCase().includes(narrow.value.trim().toLowerCase()); }));
      found.replaceChildren(list, el('p', { class: 'note' }, `Branch ${told.branch}. Choose the one to edit.` +
        (told.complete ? '' : ' The repository is too large for GitHub to list whole, so some files may be missing.')),
        ...(rows.length > 12 ? [narrow] : []), el('ul', {}, ...rows));
      list.focus();
    });
  });
  panel.append(form, said, found);
  name.focus();
}

/** The line above the views for a source opened from GitHub: where it is from, and the way to submit the change. */
export function githubStrip(strip: HTMLElement, name: string, copy: GitHubCopy | null | undefined, context: GitHubContext) {
  strip.replaceChildren();
  strip.hidden = !copy;
  if (!copy) return;
  const review = el('button', { type: 'button', class: 'action', 'data-github': 'review' }, copy.proposal ? 'Review and submit again' : 'Review and submit');
  review.hidden = !copy.changed;
  review.addEventListener('click', () => void reviewChange(name, context));
  // Putting the copy back asks twice, on the button itself, as deleting a draft does.
  const back = el('button', { type: 'button', class: 'secondary', 'data-github': 'discard' }, 'Throw my change away');
  back.hidden = !copy.changed;
  back.addEventListener('click', () => {
    if (back.dataset.armed !== 'yes') {
      back.dataset.armed = 'yes'; back.textContent = 'Throw it away: press again';
      window.setTimeout(() => { back.dataset.armed = ''; back.textContent = 'Throw my change away'; }, 5000);
      return;
    }
    void tell(context.token, 'discard', { source: name }).then(() => context.opened(name, 'Your change was thrown away')).catch(error => fail(where, error));
  });
  const where = el('p', { class: 'github-state', role: 'status' }, copy.proposal ? 'Sent to the owner as ' : copy.changed ? 'Changed on this computer, not submitted.' : 'No change yet.');
  if (copy.proposal) where.append(web(copy.proposal.address, `pull request ${copy.proposal.number}`), '.');
  strip.append(el('p', { class: 'note' }, `A copy of ${placeOf(copy)} on GitHub.`), where, el('div', { class: 'github-buttons' }, review, back));
}

async function reviewChange(name: string, context: GitHubContext) {
  const title = heading('Submit your change'), said = message();
  context.show(title, said);
  title.focus();
  said.textContent = 'Comparing your copy with the owner\'s…';
  let told: Preview;
  try { told = await read<Preview>('preview', { source: name }); } catch (error) { fail(said, error); return; }
  if (!title.isConnected) return;
  said.textContent = '';
  const panel = title.parentElement!, diff = el('pre', { class: 'github-diff', tabindex: '0', role: 'region', 'aria-label': 'What the owner will see' });
  for (const line of told.diff.split('\n').slice(2))
    diff.append(el('span', { class: line[0] === '+' ? 'added' : line[0] === '-' ? 'removed' : '' }, line + '\n'));
  panel.append(el('p', {}, `${plural(told.added, 'statement')} added and ${told.removed.toLocaleString('en-GB')} removed in ${placeOf(told)}.`));
  if (told.whole) panel.append(el('p', { class: 'warning' }, 'ProntoView could not follow how this file is laid out, so it is sent in a normal form: more lines differ than you changed, and comments are lost.'));
  if (told.moved) panel.append(el('p', { class: 'warning' }, 'The owner\'s file has changed since you opened it. You can still submit; GitHub will tell the owner if the two changes clash.'));
  panel.append(diff);
  if (told.more_lines) panel.append(el('p', { class: 'note' }, `${plural(told.more_lines, 'more line')} not shown.`));
  if (!told.login) {
    const go = el('button', { type: 'button', class: 'action' }, 'Sign in to submit');
    go.addEventListener('click', () => void openFromGitHub(context));
    panel.append(go);
    return;
  }
  const send = el('button', { type: 'submit' }, told.proposal ? `Submit to pull request ${told.proposal.number}` : 'Submit to the owner');
  const form = el('form', { class: 'operation', 'aria-label': 'Submit your change' },
    el('label', {}, 'What the change does, in a few words', el('input', { name: 'title', type: 'text', required: true, maxlength: 200 })),
    el('label', {}, 'Why, for the owner to read (optional)', el('textarea', { name: 'words', rows: 4 })),
    el('p', { class: 'note' }, (told.proposal ? 'This adds to your pull request while it is open. ' : told.direct
      ? `This makes a new branch in ${told.repository} and a pull request from it. `
      : `This makes a copy of ${told.repository} in your GitHub account, ${told.login}, if you have none, and a pull request from it. `) +
      'Anyone who can see the repository can read it, under your GitHub name.'), send, said);
  form.addEventListener('submit', event => {
    event.preventDefault();
    const data = new FormData(form);
    void step(send, said, 'Submitting. A first copy of a repository can take half a minute…', async () => {
      const made = await tell<{ number: number; address: string; new: boolean }>(context.token, 'submit',
        { source: name, title: String(data.get('title') ?? ''), words: String(data.get('words') ?? '') });
      await context.refresh();
      const done = heading('Submitted for review');
      context.show(done, el('p', { class: 'notice' }, web(made.address, `Pull request ${made.number}`, { 'data-github': 'pull' }),
        made.new ? ` is with the owner of ${told.repository}. ` : ' now has your latest change. ',
        'GitHub tells you when they answer. If they ask for a change, edit here and submit again: it joins the same pull request.'));
      done.focus();
      announce(`Submitted as pull request ${made.number}`);
    });
  });
  panel.append(form);
}
