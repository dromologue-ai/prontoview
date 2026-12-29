// Every view has an address (spec 005 V-18 to V-20, change 039). What the page shows is written into the part of the
// address after #, so a person can bookmark it, send it, reload it, or go back and forward through what they looked at.
// The part after # never reaches a server: the session token and the host's own address are untouched.

export interface Address {
  source?: string;   // the source shown
  layer?: string;    // ontology or data
  view?: string;     // picture (the VOWL diagram), uml, map, outline, text, table, questions or compare
  perspective?: string; // vocabulary, links or rules; the hierarchy when none is given (change 060)
  focus?: string;    // the term at the centre
  class?: string;    // the class the data table shows
  q?: string;        // the words the table is filtered by
  question?: string; // the question open in the questions view
  other?: string;    // the source compared with
  reading?: string;  // ontology, when a source its publisher opens as data is read with every view (change 082)
  sort?: string;     // the column the data reading's table is sorted by, with - before it for the other way round
  where?: string;    // the things its columns must link to, as pairs of a column and an address
  items?: string;    // the items marked together, their addresses parted by spaces (change 100)
  back?: string;     // the page to go back to, relative and on this site (change 100)
  'back-label'?: string; // what the link to it says
  form?: string;     // compact, for a view inside a page of the host's own (change 100)
}

const KEYS: (keyof Address)[] = ['source', 'layer', 'view', 'perspective', 'focus', 'class', 'q', 'question', 'other', 'reading', 'sort', 'where', 'items', 'back', 'back-label', 'form'];
// Cut short, these would name another item or lead to another page, so what reads them (arrival.ts) judges them whole.
const WHOLE = new Set<keyof Address>(['items', 'back']);

export function read(hash = location.hash): Address {
  const out: Address = {};
  const params = new URLSearchParams(hash.replace(/^#/, ''));
  for (const key of KEYS) {
    const value = params.get(key);
    if (value) out[key] = WHOLE.has(key) ? value : value.slice(0, 2000);
  }
  return out;
}

export function format(address: Address): string {
  const params = new URLSearchParams();
  for (const key of KEYS) if (address[key]) params.set(key, address[key]!);
  const text = params.toString();
  return text ? `#${text}` : '';
}

// Write the address: a new entry in the browser's history when the person moved somewhere (push), or the same entry
// changed when only a detail of the same place changed. Nothing is written when the address is already this one.
export function write(address: Address, push: boolean) {
  const next = format(address);
  if (next === location.hash || (!next && !location.hash)) return;
  const url = location.pathname + location.search + next;
  if (push) history.pushState(null, '', url); else history.replaceState(null, '', url);
}
