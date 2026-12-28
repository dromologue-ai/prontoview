// Saving in the person's own account (spec 016, change 090). A host names a service that keeps what people make
// (docs/saving.md); without one, nothing here is offered. The page speaks to that service only once the person chooses to
// sign in, and to no other address. Signing in is OAuth 2's authorisation code with PKCE: the person signs in on the
// service's own page, and this page is given a key to the ontologies they save and to nothing else.

export interface Saving { resource: string; label: string; client: string; ways?: string }
export interface Item { id: string; title: string; kind: string; revision: number; size: number; changed: number }
export interface Whole extends Item { text: string }
interface Service { resource: string; issuer: string; authorize: string; token: string; revoke?: string; scope: string }
interface Kept { service: Service; refresh: string }
interface Asked { service: Service; state: string; verifier: string; then: string }

const KEPT = 'prontoview.account', ASKED = 'prontoview.account.asked', TURN = 'prontoview-account';
export class Conflict extends Error {}
export class Gone extends Error {}
export class SignedOut extends Error {}

let saving: Saving | null = null;
let access: { value: string; until: number; refresh: string } | null = null;

/** The service this page's host names, or null; read again by each view that offers saving. */
export function offered(): Saving | null { return saving; }
export function offer(told: Saving | null | undefined) {
  saving = told && [told.resource, told.client].every(secure) && told.label ? told : null;
}
// Only HTTPS, except on the person's own computer.
function secure(address: string): boolean {
  try { const u = new URL(address); return u.protocol === 'https:' || (u.protocol === 'http:' && ['127.0.0.1', 'localhost'].includes(u.hostname)); }
  catch { return false; }
}
function kept(): Kept | null {
  try {
    const found = JSON.parse(localStorage.getItem(KEPT) || 'null') as Kept | null;
    return found && found.service?.resource === saving?.resource && found.refresh ? found : null;
  } catch { return null; }
}
export function signedIn(): boolean { return !!saving && !!kept(); }

async function told(address: string): Promise<Record<string, unknown>> {
  const response = await fetch(address, { credentials: 'omit' });
  if (!response.ok) throw new Error(`${saving!.label} did not say how to sign in`);
  return await response.json() as Record<string, unknown>;
}
// The service says where to sign in (RFC 9728), and that place says how (RFC 8414). Each must name itself.
const wellKnown = (kind: string, of: string) => { const u = new URL(of); return `${u.origin}/.well-known/${kind}${u.pathname.replace(/\/$/, '')}`; };
async function discover(): Promise<Service> {
  const { resource, label } = saving!, wrong = new Error(`${label} did not say how to sign in`);
  const about = await told(wellKnown('oauth-protected-resource', resource));
  const issuer = (about.authorization_servers as string[] | undefined)?.[0], scopes = about.scopes_supported as string[] | undefined;
  if (about.resource !== resource || !issuer || !secure(issuer) || !scopes?.length) throw wrong;
  const how = await told(wellKnown('oauth-authorization-server', issuer));
  const authorize = String(how.authorization_endpoint), token = String(how.token_endpoint);
  if (how.issuer !== issuer || !secure(authorize) || !secure(token)) throw wrong;
  const revoke = how.revocation_endpoint ? String(how.revocation_endpoint) : undefined;
  return { resource, issuer, authorize, token, scope: scopes.join(' '), ...(revoke && secure(revoke) ? { revoke } : {}) };
}
const coded = (bytes: Uint8Array) => btoa(String.fromCharCode(...bytes)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const random = () => coded(crypto.getRandomValues(new Uint8Array(32)));
const back = () => new URL('.', location.href).href;

/** Leave for the service's own page to sign in; `then` is told to the page when the person comes back. */
export async function signIn(then = ''): Promise<void> {
  const service = await discover(), state = random(), verifier = random();
  const challenge = coded(new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier))));
  sessionStorage.setItem(ASKED, JSON.stringify({ service, state, verifier, then } satisfies Asked));
  const to = new URL(service.authorize);
  for (const [name, value] of Object.entries({ response_type: 'code', client_id: saving!.client, redirect_uri: back(), state, resource: service.resource,
    scope: service.scope, code_challenge: challenge, code_challenge_method: 'S256' })) to.searchParams.set(name, value);
  location.assign(to.href);
}

/** Finish signing in when the person has come back from the service: null when they have not, else what `signIn` was told. */
export async function finish(): Promise<{ then: string; refusal?: string } | null> {
  const answer = new URLSearchParams(location.search), state = answer.get('state');
  if (!saving || !state || !(answer.has('code') || answer.has('error'))) return null;
  // The code is taken out of the address at once, so it is in no bookmark, history or copied link.
  history.replaceState(null, '', location.pathname + location.hash);
  let asked: Asked | null = null;
  try { asked = JSON.parse(sessionStorage.getItem(ASKED) || 'null') as Asked | null; sessionStorage.removeItem(ASKED); } catch { /* none */ }
  const { label } = saving;
  if (!asked || asked.state !== state || asked.service.resource !== saving.resource || (answer.get('iss') ?? asked.service.issuer) !== asked.service.issuer)
    return { then: '', refusal: 'Not signed in: the answer was not to a sign-in this page started. Sign in again' };
  if (answer.has('error')) return { then: '', refusal: answer.get('error') === 'access_denied' ? 'Not signed in: you did not allow it' : `Not signed in: ${label} refused it` };
  try {
    await exchange(asked.service, { grant_type: 'authorization_code', code: answer.get('code')!, redirect_uri: back(), code_verifier: asked.verifier });
    return { then: asked.then };
  } catch (error) { return { then: '', refusal: `Not signed in: ${(error as Error).message}` }; }
}

async function exchange(service: Service, form: Record<string, string>): Promise<string> {
  let response: Response;
  try {
    response = await fetch(service.token, { method: 'POST', credentials: 'omit',
      body: new URLSearchParams({ ...form, client_id: saving!.client, resource: service.resource }) });
  } catch { throw new Error(`${saving!.label} could not be reached`); }
  if (response.status === 400 || response.status === 401) { forget(); throw new SignedOut('You are signed out. Sign in again'); }
  if (!response.ok) throw new Error(`${saving!.label} could not answer`);
  const made = await response.json() as { access_token: string; refresh_token: string; expires_in: number };
  localStorage.setItem(KEPT, JSON.stringify({ service, refresh: made.refresh_token } satisfies Kept));
  access = { value: made.access_token, until: Date.now() + (made.expires_in - 60) * 1000, refresh: made.refresh_token };
  return access.value;
}
function forget() { access = null; localStorage.removeItem(KEPT); }

// One tab at a time renews the key, since each renewal ends the one before it, and a second use of one ends them all.
function inTurn<T>(work: () => Promise<T>): Promise<T> {
  return navigator.locks ? navigator.locks.request(TURN, work) as Promise<T> : work();
}
function key(renew = false): Promise<string> {
  const now = kept();
  if (!now) { access = null; return Promise.reject(new SignedOut('You are signed out. Sign in again')); }
  if (!renew && access && access.until > Date.now()) return Promise.resolve(access.value);
  const spent = renew ? access?.value : undefined;
  return inTurn(async () => {
    if (access && access.until > Date.now() && access.value !== spent) return access.value;
    const held = kept();
    if (!held) throw new SignedOut('You are signed out. Sign in again');
    return exchange(held.service, { grant_type: 'refresh_token', refresh_token: held.refresh });
  });
}

async function ask<T>(path: string, body?: unknown, again = false): Promise<T> {
  const value = await key(again);
  let response: Response;
  try {
    response = await fetch(saving!.resource + path, { method: body === undefined ? 'GET' : 'POST', credentials: 'omit',
      headers: { Authorization: `Bearer ${value}`, ...(body === undefined ? {} : { 'Content-Type': 'application/json' }) },
      ...(body === undefined ? {} : { body: JSON.stringify(body) }) });
  } catch { throw new Error(`${saving!.label} could not be reached`); }
  if (response.status === 401) {
    if (!again) return ask<T>(path, body, true);
    forget();
    throw new SignedOut('You are signed out. Sign in again');
  }
  if (response.status === 404) throw new Gone('It is no longer in your account');
  if (response.status === 409) throw new Conflict('It was changed somewhere else since you opened it');
  const answer = await response.json().catch(() => ({})) as T & { detail?: string };
  if (!response.ok) throw new Error(answer.detail || `${saving!.label} could not answer`);
  return answer;
}

export const list = async () => (await ask<{ saved: Item[] }>('')).saved;
export const read = (id: string) => ask<Whole>(`/${encodeURIComponent(id)}`);
export const add = (sent: { title: string; kind: string; text: string }) => ask<{ id: string; revision: number }>('', sent);
export const replace = (id: string, sent: { title: string; kind: string; text: string; revision: number }) =>
  ask<{ id: string; revision: number }>(`/${encodeURIComponent(id)}`, sent);
export const remove = (id: string) => ask<unknown>(`/${encodeURIComponent(id)}/delete`, {});

/** Sign out here, and tell the service to end the key. The page forgets it even when the service cannot be reached. */
export async function signOut(): Promise<void> {
  const now = kept();
  forget();
  if (!now?.service.revoke) return;
  await fetch(now.service.revoke, { method: 'POST', credentials: 'omit', body: new URLSearchParams({ token: now.refresh, client_id: saving!.client }) }).catch(() => undefined);
}

// Which draft is which saved ontology, and the draft's revision when they were last the same. Kept apart from the drafts,
// so saving one never counts as an edit of it, and read afresh each time, since another tab may have saved.
export interface Link { id: string; revision: number; draft: number }
const LINKS = 'prontoview.account.saved';
export function links(): Record<string, Link> {
  try { return JSON.parse(localStorage.getItem(LINKS) || '{}') as Record<string, Link>; } catch { return {}; }
}
export function link(draft: string, to: Link | null) {
  const all = links();
  if (to) all[draft] = to; else delete all[draft];
  localStorage.setItem(LINKS, JSON.stringify(all));
}
