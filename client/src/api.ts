import type { Rules } from './rules';
import * as drafts from './local';

// The server's answers, as the client reads them. Every string here is source text: it is only ever put on the page
// with textContent or as an attribute value, never as markup.

export interface Brief { iri: string; label: string; kind?: string | null; children?: number; namespace?: string; deprecated?: boolean }
export interface Member { iri: string; label: string }
export interface Range { label: string; start: number; end: number; count: number; open?: boolean }
export interface Group { predicate: string; label: string; count: number; hierarchy: boolean; members?: Member[]; groups?: Range[] }
export interface Literal { predicate: string; label: string; value: string; language?: string | null; datatype?: string | null }
export interface Focus {
  focus: Brief & { parents: number; out_degree: number; in_degree: number; definition?: string | null };
  parents: Brief[]; children: { total: number; items: Brief[] }; out: Group[]; in: Group[]; literals: Literal[];
}
export interface Statement { predicate: string; predicate_label: string; value?: string; language?: string | null; datatype?: string | null; iri?: string; label?: string; blank?: string }
export interface Detail extends Brief { definition?: string | null; statements: Statement[]; types: string[]; shapes: string[]; provenance: Statement[];
  rules?: Rules }
export interface ShapeBrief { iri: string; label: string; targets: Member[] }
export interface Operation { name: string; kind: string; classes: string[]; permission: string; refusals: string[];
  input: { properties: Record<string, { type: string }> } }
export interface Inputs { values: Record<string, string>; repeated: Record<string, string[]>; new: boolean; refusal?: string }
export interface ProntoRecord { found: boolean; revision?: string; kind?: string; id?: string; classes?: string[];
  operations?: Record<string, Inputs> }
export interface SourceInfo { name: string; pronto: boolean; editable: boolean; file_editable?: boolean; triples: number; terms: number;
  title?: string; description?: string | null; kind?: 'ontology' | 'vocabulary' | 'taxonomy'; draft?: boolean }
export interface FrameLink { href: string; label: string; current?: boolean }
// How the host draws its own site round the viewer: the brand, the product, its sections and the section's pages.
export interface Frame { brand: string; product?: string; href?: string; nav?: FrameLink[]; section?: FrameLink[] }
export interface SessionInfo { contract: { version: string; vocabulary: { version: string } }; sources: SourceInfo[]; read_only: boolean;
  home?: { href: string; label: string } | null; workspace?: boolean; frame?: Frame | null }
export interface Row { iri: string; label: string; kind?: string | null; definition?: string | null; synonyms: string[]; deprecated: boolean }

let source = '';
export function useSource(name: string) { source = name; }

async function get<T>(path: string, params: Record<string, string | number> = {}): Promise<T> {
  // A draft kept in this browser answers here; nothing about it goes to the server.
  if (drafts.isDraft(source) && path !== 'session') return drafts.answer(source, path, params) as T;
  const query = new URLSearchParams();
  if (source) query.set('source', source);
  for (const [key, value] of Object.entries(params)) query.set(key, String(value));
  const response = await fetch(`api/${path}?${query}`, { credentials: 'same-origin' });
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || `The server answered ${response.status}`);
  return body as T;
}

export const api = {
  // The server's sources, then the drafts kept in this browser.
  session: async () => {
    const kept = source; source = '';
    try { const told = await get<SessionInfo>('session'); told.sources = [...told.sources, ...drafts.sources()]; return told; }
    finally { source = kept; }
  },
  overview: () => get<{ triples: number; terms: number; kinds: { iri: string; label: string; count: number }[];
    roots: { total: number; items: Brief[] }; header?: string | null; namespace?: string; namespaces?: [string, number][];
    shapes?: { total: number; items: ShapeBrief[] } }>('overview'),
  search: (q: string) => get<{ results: Brief[] }>('search', { q, limit: 12 }),
  table: (q: string, offset = 0) => get<{ total: number; offset: number; rows: Row[] }>('search', { q, table: 1, offset, limit: 100 }),
  roots: (offset = 0) => get<{ total: number; items: Brief[] }>('roots', { offset }),
  children: (iri: string, offset = 0) => get<{ total: number; items: (Brief & { other_parents: number })[] }>('children', { iri, offset }),
  focus: (iri: string) => get<Focus>('focus', { iri }),
  groups: (iri: string, predicate: string, direction: 'in' | 'out', start: number, end: number, depth: number) =>
    get<{ groups?: Range[]; members?: Member[]; count: number; more?: number }>('groups', { iri, predicate, direction, start, end, depth }),
  map: (iri?: string, limit = 2000) => get<{ centre: Brief | null; total: number; shown: number; outside: { namespace: string; count: number }[];
    items: { iri: string; label: string; size: number; children: number }[] }>('map', iri ? { iri, limit } : { limit }),
  term: (iri: string) => get<Detail>('term', { iri }),
  operations: () => get<{ operations: Operation[]; editable: boolean }>('operations'),
  record: (iri: string) => get<ProntoRecord>('record', { iri }),
  changes: () => get<{ revision: string; changes: { number: number; at: string; note: string; undone?: boolean; undoes?: number }[] }>('changes'),
};

// A part of a statement as a change names it: an IRI, or a value with a language or a datatype.
export type Part = { iri: string } | { value: string; language?: string; datatype?: string };
export interface Triple { subject: Part; predicate: Part; object: Part }

export async function change(token: string, path: 'change' | 'undo' | 'new', body: Record<string, unknown>):
    Promise<{ accepted: boolean; refusal?: string; revision?: string; number?: number; source?: string }> {
  return edit(token, body, path);
}

export async function edit(token: string, body: Record<string, unknown>, path = 'edit'): Promise<{ accepted: boolean; refusal?: string; revision?: string }> {
  if (drafts.isDraft(source) && (path === 'change' || path === 'undo')) return drafts.change(source, path, body);
  const response = await fetch(`api/${path}`, {
    method: 'POST', credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json', 'X-ProntoView-Token': token },
    body: JSON.stringify({ ...body, source }),
  });
  const answer = await response.json();
  if (answer.accepted === undefined) return { accepted: false, refusal: answer.error || 'The edit was refused' };
  return answer;
}
