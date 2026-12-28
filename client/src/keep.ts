// Where drafts are kept (V-55, change 087): a database in this browser, one record for each draft, which holds far more
// than the 5 MB of text the page used before. A write is told to the page only once the browser has kept it, and says so
// when it could not. Each write names the revision it was made against, so an edit in one tab never undoes one made in
// another. In a browser that offers no database the drafts last until the page closes, and `lasting()` says so.
const NAME = 'prontoview', TABLE = 'drafts';
interface Kept { id: string; revision: number }

export const NO_ROOM = 'This browser has no room left to keep it. Delete a draft you no longer need, or download this one and delete it here';
export const CHANGED = 'It was changed in another tab; it has been read again, so make the change once more';

let opening: Promise<IDBDatabase | null> | undefined;
let lasts = true;
export function lasting(): boolean { return lasts; }

function database(): Promise<IDBDatabase | null> {
  return opening ??= new Promise(resolve => {
    const none = () => { lasts = false; resolve(null); };
    try {
      const request = indexedDB.open(NAME, 1);
      request.onupgradeneeded = () => request.result.createObjectStore(TABLE, { keyPath: 'id' });
      request.onsuccess = () => {
        // Another tab may need the database closed, to change its form or delete it; the next use opens it again.
        request.result.onversionchange = () => { request.result.close(); opening = undefined; };
        resolve(request.result);
      };
      request.onerror = none;
      request.onblocked = none;
    } catch { none(); }
  });
}

function failure(error: DOMException | Error | null): Error {
  return new Error(error?.name === 'QuotaExceededError' ? NO_ROOM : `This browser could not keep it (${error?.message || 'no reason given'}). Download it to keep it`);
}

// One transaction, settled when the browser says that everything in it is kept.
async function within<T>(mode: IDBTransactionMode, work: (table: IDBObjectStore, answer: (value: T) => void, refuse: (error: Error) => void) => void, missing: T): Promise<T> {
  const db = await database();
  if (!db) return missing;
  return new Promise((resolve, reject) => {
    let value = missing, refused: Error | undefined;
    try {
      const transaction = db.transaction(TABLE, mode);
      const refuse = (error: Error) => { refused = error; try { transaction.abort(); } catch { /* it has ended */ } };
      transaction.oncomplete = () => resolve(value);
      transaction.onabort = transaction.onerror = () => reject(refused || failure(transaction.error));
      work(transaction.objectStore(TABLE), v => { value = v; }, refuse);
    } catch (error) { reject(failure(error as Error)); }
  });
}

/** Every draft kept, or null where nothing can be kept. */
export function all<T extends Kept>(): Promise<T[] | null> {
  return within<T[] | null>('readonly', (table, answer) => { const r = table.getAll(); r.onsuccess = () => answer(r.result as T[]); }, null);
}

/** Keep a draft made against `revision`, or a new one when it is null; refused when what is kept is not that revision. */
export function put<T extends Kept>(draft: T, revision: number | null): Promise<void> {
  return within<void>('readwrite', (table, _, refuse) => {
    const r = table.get(draft.id);
    r.onsuccess = () => {
      const there = r.result as Kept | undefined;
      if ((there?.revision ?? null) !== revision) { refuse(new Error(CHANGED)); return; }
      try { table.put(draft); } catch (error) { refuse(failure(error as Error)); }
    };
  }, undefined);
}

export function drop(id: string): Promise<void> {
  return within<void>('readwrite', table => { table.delete(id); }, undefined);
}

/** A file chosen or dropped on the site's front page (tools/site/start.js), which leaves it here for this page to open
 *  once. Kept apart from the drafts, and null where there is none. */
export function handedOver(): Promise<File | null> {
  return new Promise(resolve => {
    try {
      const request = indexedDB.open('prontoview-handover', 1);
      request.onupgradeneeded = () => request.result.createObjectStore('files');
      request.onerror = request.onblocked = () => resolve(null);
      request.onsuccess = () => {
        const table = request.result.transaction('files', 'readwrite').objectStore('files');
        const found = table.get('file');
        found.onsuccess = () => { table.delete('file'); request.result.close(); resolve(found.result instanceof File ? found.result : null); };
        found.onerror = () => resolve(null);
      };
    } catch { resolve(null); }
  });
}
