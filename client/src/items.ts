// Editing the items of data as items, through the data's own owner (spec 002 I-01 to I-08, change 030).
//
// The form is the server's: one field per SHACL property shape that applies to the item's classes. The page holds no
// field of its own. Before anything is sent, the page asks the server to check the item as it would be after the change
// (the V-16 checker), shows a broken rule beside its field in the rule's words and sends nothing; the server checks again
// when it sends. The owner's answer is shown in the owner's words, as text. Every string here is put on the page with
// textContent or as an attribute value, never as markup.

import { api, itemChange, FieldValue, ItemAnswer, ItemField, ItemForm, Pending, Problem, Row, Triple, Part } from './api';
import { el, announce } from './dom';

export interface ItemContext {
  token: string;
  // Reopen the source at its new revision and show this item, with a notice saying what happened.
  reopen: (iri: string, notice: string) => Promise<void>;
  // Show the item again where it stands, with a notice; the data is unchanged.
  refresh: (iri: string, notice: string) => Promise<void>;
}

let serial = 0;
const XSD_STRING = 'http://www.w3.org/2001/XMLSchema#string';

// The item's panel: what is waiting for approval, and Edit, which opens the form built from the rules.
export function itemPanel(iri: string, context: ItemContext): HTMLElement {
  const box = el('section', { class: 'item-edit', 'aria-label': 'Change this item' });
  void api.item(iri).then(form => {
    if (form.pending.length) box.append(pendingList(form.pending, context, iri));
    const details = el('details', { class: 'item-form' }, el('summary', {}, 'Edit this item'));
    details.append(ownerLine(form), formView(form, context));
    box.append(details);
  }).catch(error => box.append(el('p', { class: 'warning' }, String(error.message || error))));
  return box;
}

// Add an item of a class: the same fields, empty, and an address for the new item.
export function addItemPanel(ofClass: string, label: string, context: ItemContext): HTMLElement {
  const details = el('details', { class: 'item-form add-item' }, el('summary', {}, `Add an item of ${label}`));
  void api.itemOf(ofClass).then(form => details.append(ownerLine(form), formView(form, context, ofClass)))
    .catch(error => details.append(el('p', { class: 'warning' }, String(error.message || error))));
  return details;
}

function ownerLine(form: ItemForm): HTMLElement {
  if (form.owner === 'service') return el('p', { class: 'note' }, 'Changes go to the data authoring service named for this source, which decides what happens to them.');
  if (form.owner === 'file') return el('p', { class: 'note' }, 'Changes are written to your file at once and kept in a history you can undo.');
  return el('p', { class: 'warning' }, form.refusal || 'This source cannot be changed here.');
}

function pendingList(pending: Pending[], context: ItemContext, iri: string): HTMLElement {
  const list = el('ul', {});
  for (const p of pending) {
    const forget = el('button', { type: 'button', class: 'secondary', 'aria-label': `Forget pending change ${p.reference}` }, 'Forget');
    forget.addEventListener('click', async () => {
      const answer = await itemChange(context.token, 'forget', { reference: p.reference });
      await context.refresh(iri, answer.accepted ? `No longer listing ${p.reference}.` : `Not changed: ${answer.refusal || answer.error}`);
    });
    list.append(el('li', {}, `${p.note || 'A change'} · reference ${p.reference} · to be approved by ${p.approver}` +
      ` · ${p.add.length} to add, ${p.remove.length} to remove`, p.message ? el('span', { class: 'note' }, ` · ${p.message}`) : null, ' ', forget));
  }
  return el('section', { class: 'pending', 'aria-label': 'Waiting for approval' },
    el('h3', {}, 'Waiting for approval'), el('p', { class: 'note' }, 'Proposed to the data\'s owner; what is shown here has not changed.'), list);
}

interface Control { field: ItemField; holder: HTMLElement; error: HTMLElement; inputs: () => HTMLElement[]; read: () => string[] }

const INPUT_TYPE: Record<string, string> = { date: 'date', web: 'url' };

function fieldControl(field: ItemField, id: string): Control {
  const holder = el('div', { class: 'field', 'data-path': field.path });
  const error = el('p', { class: 'field-error', id: `${id}-error`, hidden: true });
  const hints: string[] = [];
  if (field.required) hints.push('required');
  hints.push(field.single ? 'one value' : 'any number of values');
  if (field.kind === 'link' && field.classes?.length) hints.push(`an item of ${field.classes.map(c => c.label).join(' or ')}`
    + (field.placeholders?.length ? `, or ${field.placeholders.map(p => `"${p.label}"`).join(' or ')}` : ''));
  else if (field.kind === 'link' && field.class_label) hints.push(`an item of ${field.class_label}`);
  else if (field.datatype && field.datatype !== XSD_STRING) hints.push(field.datatype.replace(/^.*[#/]/, ''));
  if (field.pattern) hints.push(`matching ${field.pattern}`);
  const hint = el('span', { class: 'hint', id: `${id}-hint` }, hints.join(', ') + (field.description ? `. ${field.description}` : ''));
  const describedBy = `${id}-hint ${id}-error`;
  const label = (target: string) => el('label', { for: target }, field.label, field.required ? el('span', { class: 'required' }, ' (required)') : null);

  if (field.read_only) {
    holder.append(el('p', {}, el('strong', {}, field.label), `: ${field.values.map(v => v.label).join(', ') || 'none'}`),
                  el('span', { class: 'hint' }, 'Stated by other items, so not changed here.'));
    return { field, holder, error, inputs: () => [], read: () => [] };
  }
  if (field.kind === 'choice' && field.single) {
    const select = el('select', { id, name: field.path, 'aria-describedby': describedBy, 'aria-required': String(field.required) });
    select.append(el('option', { value: '' }, 'Not set'), ...(field.choices || []).map(c => el('option', { value: c.key }, c.label)));
    select.value = field.values[0]?.key ?? '';
    holder.append(label(id), select, hint, error);
    return { field, holder, error, inputs: () => [select], read: () => select.value ? [select.value] : [] };
  }
  if (field.kind === 'choice') {
    const boxes = (field.choices || []).map((c, i) => {
      const box = el('input', { type: 'checkbox', id: `${id}-${i}`, value: c.key, 'aria-describedby': describedBy });
      box.checked = field.values.some(v => v.key === c.key);
      return el('label', { class: 'check', for: `${id}-${i}` }, box, c.label);
    });
    const set = el('fieldset', { id, 'aria-describedby': describedBy }, el('legend', {}, field.label), ...boxes);
    holder.append(set, hint, error);
    const inputs = () => [...set.querySelectorAll('input')] as HTMLInputElement[];
    return { field, holder, error, inputs, read: () => inputs().filter(b => b.checked).map(b => b.value) };
  }
  if (field.kind === 'boolean') {
    const select = el('select', { id, name: field.path, 'aria-describedby': describedBy, 'aria-required': String(field.required) },
      el('option', { value: '' }, 'Not set'), el('option', { value: 'true' }, 'Yes'), el('option', { value: 'false' }, 'No'));
    select.value = field.values[0]?.key ?? '';
    holder.append(label(id), select, hint, error);
    return { field, holder, error, inputs: () => [select], read: () => select.value ? [select.value] : [] };
  }
  // Text, numbers, dates, web addresses and references to other items: one input per value.
  const rows = el('div', { class: 'values' });
  const list = field.kind === 'link' ? el('datalist', { id: `${id}-items` }) : null;
  const addRow = (value: FieldValue | null, first: boolean) => {
    const n = rows.children.length;
    const input = el('input', { id: first ? id : `${id}-${n}`, name: field.path, type: INPUT_TYPE[field.kind] || 'text', autocomplete: 'off',
                                'aria-describedby': describedBy, 'aria-required': String(field.required && first),
                                ...(first ? {} : { 'aria-label': `${field.label}, value ${n + 1}` }),
                                ...(list ? { list: list.id, placeholder: `Search the items of ${field.class_label || 'its class'}` } : {}),
                                ...(field.kind === 'number' ? { inputmode: 'decimal' } : field.kind === 'whole' ? { inputmode: 'numeric' } : {}) });
    input.value = value?.key ?? '';
    if (list && field.class) {
      // A reference is chosen by search among the items of the right classes; the input holds the item's IRI. A value
      // the rules allow in place of a reference, such as "unknown", is offered as one more choice.
      const classes = field.classes?.length ? field.classes.map(c => c.iri) : [field.class];
      const stated = (field.placeholders || []).map(p => el('option', { value: p.key }, `${p.label} (no item yet)`));
      list.replaceChildren(...stated.map(o => o.cloneNode(true)));
      let timer = 0;
      input.addEventListener('input', () => {
        window.clearTimeout(timer);
        timer = window.setTimeout(async () => {
          const found = await Promise.all(classes.map(c => api.itemsOf(input.value.trim(), c).catch(() => ({ rows: [] as Row[] }))));
          list.replaceChildren(...found.flatMap(f => f.rows).map(r => el('option', { value: r.iri }, r.label)),
                               ...stated.map(o => o.cloneNode(true)));
        }, 150);
      });
    }
    const row = el('div', { class: 'value-row' }, input);
    if (value && list) row.append(el('span', { class: 'hint' }, value.label));
    if (!field.single && !first) {
      const remove = el('button', { type: 'button', class: 'remove', 'aria-label': `Remove ${field.label} value ${n + 1}` }, 'Remove');
      remove.addEventListener('click', () => { row.remove(); });
      row.append(remove);
    }
    rows.append(row);
    return input;
  };
  const values = field.values.length ? field.values : [null];
  values.forEach((v, i) => addRow(v, i === 0));
  holder.append(label(id), rows);
  if (list) holder.append(list);
  if (!field.single) {
    const more = el('button', { type: 'button', class: 'secondary' }, `Add another ${field.label}`);
    more.addEventListener('click', () => addRow(null, false).focus());
    holder.append(more);
  }
  holder.append(hint, error);
  const inputs = () => [...rows.querySelectorAll('input')] as HTMLInputElement[];
  return { field, holder, error, inputs, read: () => inputs().map(i => i.value.trim()).filter(Boolean) };
}

function formView(form: ItemForm, context: ItemContext, ofClass = ''): HTMLFormElement {
  const id = `item-${++serial}`;
  const name = ofClass ? `Add an item of ${form.classes[0]?.label || ''}` : 'Edit this item';
  const element = el('form', { class: 'operation item-form', 'aria-label': name, novalidate: true });
  const summary = el('div', { class: 'problems', role: 'alert', tabindex: '-1', hidden: true });
  element.append(summary);
  let address: HTMLInputElement | null = null;
  if (ofClass) {
    address = el('input', { id: `${id}-iri`, type: 'url', autocomplete: 'off', 'aria-required': 'true', 'aria-describedby': `${id}-iri-hint` });
    address.value = form.namespace || '';
    element.append(el('div', { class: 'field' }, el('label', { for: `${id}-iri` }, 'Address of the new item (IRI)', el('span', { class: 'required' }, ' (required)')),
      address, el('span', { class: 'hint', id: `${id}-iri-hint` }, 'Not yet used in this source.')));
  }
  const controls = form.fields.map((f, i) => fieldControl(f, `${id}-f${i}`));
  if (!controls.length) element.append(el('p', { class: 'note' }, 'No rule describes the items of this class, so the form has no fields; plain statements can still be added.'));
  element.append(...controls.map(c => c.holder));
  // Statements no rule describes: removed and added as plain statements, as a file's statements are.
  const removals: { box: HTMLInputElement; statement: Triple }[] = [];
  if (form.other.length) {
    const set = el('fieldset', { class: 'other' }, el('legend', {}, 'Other statements, which no rule describes'));
    form.other.forEach((o, i) => {
      if (!o.editable) { set.append(el('p', {}, `${o.predicate_label}: ${o.label}`)); return; }
      const box = el('input', { type: 'checkbox', id: `${id}-o${i}` });
      removals.push({ box, statement: o.statement });
      set.append(el('label', { class: 'check', for: `${id}-o${i}` }, box, `Remove ${o.predicate_label}: ${o.label}`));
    });
    element.append(set);
  }
  const plainPredicate = el('input', { id: `${id}-pp`, type: 'url', autocomplete: 'off' });
  const plainValue = el('input', { id: `${id}-pv`, type: 'text', autocomplete: 'off' });
  const plainKind = el('select', { id: `${id}-pk` }, el('option', { value: 'text' }, 'text'), el('option', { value: 'iri' }, 'a link to an IRI'));
  element.append(el('details', { class: 'plain-add' }, el('summary', {}, 'Add a plain statement'),
    el('label', { for: `${id}-pp` }, 'Property (IRI)'), plainPredicate, el('label', { for: `${id}-pk` }, 'Value is'), plainKind,
    el('label', { for: `${id}-pv` }, 'Value'), plainValue));
  const note = el('textarea', { id: `${id}-note`, rows: 2, maxlength: 500 });
  element.append(el('label', { for: `${id}-note` }, 'Note for the data\'s owner (optional)'), note);
  const message = el('p', { class: 'message', role: 'status' });
  element.append(el('button', { type: 'submit' }, form.owner === 'file' ? 'Save the change' : 'Send the change'), message);

  const clearProblems = () => {
    summary.hidden = true; summary.replaceChildren();
    for (const c of controls) { c.error.hidden = true; c.error.textContent = ''; for (const i of c.inputs()) i.removeAttribute('aria-invalid'); }
  };
  const showProblems = (problems: Problem[], refusal?: string) => {
    const violations = problems.filter(p => p.severity === 'Violation');
    summary.append(el('p', {}, violations.length ? `Not sent: the change breaks ${violations.length === 1 ? 'a rule' : `${violations.length} rules`}.`
                                                 : `Not sent: ${refusal || 'the change was refused'}`));
    if (violations.length) summary.append(el('ul', {}, ...violations.map(p => el('li', {}, p.message))));
    summary.hidden = false;
    for (const p of violations) {
      const control = controls.find(c => c.field.path === p.path);
      if (!control) continue;
      control.error.hidden = false;
      control.error.textContent = control.error.textContent ? `${control.error.textContent} ${p.message}` : p.message;
      for (const i of control.inputs()) i.setAttribute('aria-invalid', 'true');
    }
    summary.focus();
  };

  element.addEventListener('submit', async event => {
    event.preventDefault();
    clearProblems();
    const values: Record<string, string[]> = {};
    for (const c of controls) if (!c.field.read_only) values[c.field.path] = c.read();
    const remove = removals.filter(r => r.box.checked).map(r => r.statement);
    const add: Triple[] = [];
    const subject = ofClass ? (address?.value.trim() || '') : (form.item || '');
    if (plainPredicate.value.trim() && plainValue.value.trim()) {
      const object: Part = plainKind.value === 'iri' ? { iri: plainValue.value.trim() } : { value: plainValue.value.trim() };
      add.push({ subject: { iri: subject }, predicate: { iri: plainPredicate.value.trim() }, object });
    }
    if (ofClass && !subject) { showProblems([], 'give the new item an address (IRI)'); return; }
    const body: Record<string, unknown> = { iri: subject, base_revision: form.revision, values, add, remove, note: note.value.trim(),
                                            ...(ofClass ? { class: ofClass } : {}) };
    message.textContent = 'Checking the change against the rules…';
    const checked = await itemChange(context.token, 'item', { ...body, check_only: true });
    if (checked.outcome !== 'checked') { message.textContent = ''; showProblems(checked.problems || [], checked.refusal || checked.error); announce(summary.textContent || ''); return; }
    const warned = (checked.warnings || []).map(w => w.message);
    message.textContent = form.owner === 'file' ? 'Writing the change to the file…' : 'Sending the change to the data\'s owner…';
    const answer = await itemChange(context.token, 'item', body);
    await answered(answer, subject, warned, message, context, showProblems);
  });
  return element;
}

async function answered(answer: ItemAnswer, iri: string, warned: string[], message: HTMLElement, context: ItemContext,
                        showProblems: (problems: Problem[], refusal?: string) => void) {
  const said = answer.message ? ` It said: ${answer.message}` : '';
  const warnings = warned.length ? ` Warnings, which the rules allow: ${warned.join('; ')}.` : '';
  if (answer.outcome === 'applied') {
    const text = answer.from === 'service' ? `Applied by the data's owner as revision ${answer.revision}.${said}${warnings}`
                                           : `Saved to the file as revision ${(answer.revision || '').slice(0, 12)}. Undo is in the panel.${warnings}`;
    message.textContent = text; announce(text);
    await context.reopen(iri, text);
  } else if (answer.outcome === 'proposed') {
    const text = `Proposed to the data's owner as ${answer.reference}; ${answer.approver} must approve it. Nothing shown here has changed.${said}`;
    message.textContent = text; announce(text);
    await context.refresh(iri, text);
  } else if (answer.outcome === 'refused') {
    const text = answer.from === 'service' ? `Refused by the data's owner: ${answer.reason}${said}` : `Not sent: ${answer.reason}`;
    message.textContent = text; announce(text);
  } else {
    message.textContent = '';
    showProblems(answer.problems || [], answer.refusal || answer.error);
  }
}
