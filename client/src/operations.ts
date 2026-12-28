// The operations an implementer declares, as forms (changes 036 and 097).
//
// A form is offered in three places: on a record, filled with the inputs that keep it as it is; for a new record of a class
// an operation edits; and for the source as a whole, where an operation names no class. What each form holds, what it is
// called and which values may be chosen come from the declaration and from the implementer's service. The page holds no rule
// of the implementer's and checks nothing itself: the service's answer, refusals included, is shown in its own words.
import { api, edit, Changed, Choice, Inputs, Operation } from './api';
import { el, announce, short } from './dom';

export interface OperationContext {
  token: () => string;
  // Show the source at its new revision, on the record that was made where there is one, saying what happened.
  accepted: (answer: Changed, text: string) => Promise<void>;
}

let serial = 0;

/** One operation's form. What is typed is kept when the service refuses it. */
export function operationForm(op: Operation, inputs: Inputs, revision: string, context: OperationContext, fresh = false): HTMLElement {
  const form = el('form', { class: 'operation', 'aria-label': op.title, 'data-operation': op.name });
  const required = new Set(op.input.required || []);
  const fields = Object.entries(op.input.properties).sort(([a], [b]) => Number(required.has(b)) - Number(required.has(a)));
  // On a record, inputs the service gives no value for are kept apart, so the record's own come first.
  const others = el('details', { class: 'other-inputs' }, el('summary', {}, 'Other inputs, empty for this record'));
  if (op.description) form.append(el('p', { class: 'note' }, op.description));
  if (inputs.refusal) form.append(el('p', { class: 'note' }, `The authoring service cannot save this as it stands: ${inputs.refusal}`));
  for (const [name, schema] of fields) {
    const holder = fresh || name in inputs.values || name in inputs.repeated ? form : others;
    const words = (schema.title || name.replace(/_/g, ' ')) + (required.has(name) ? ' (required)' : '');
    const many = schema.type === 'array', offered = inputs.choices?.[name];
    const hint = [schema.description, many && !offered ? 'One per line' : ''].filter(Boolean).join('. ');
    const id = `operation-${++serial}`, described: Record<string, string> = hint ? { 'aria-describedby': id } : {};
    const said = hint ? el('span', { class: 'hint', id }, hint) : '';
    const given = many ? inputs.repeated[name] || [] : [inputs.values[name] ?? ''];
    if (many && offered) {
      holder.append(el('fieldset', { class: 'choices', ...described }, el('legend', {}, words), said, ...withGiven(offered, given).map(c => {
        const box = el('input', { type: 'checkbox', name, value: c.value });
        box.checked = given.includes(c.value);
        return el('label', { class: 'check' }, box, c.label || c.value);
      })));
      continue;
    }
    let input: HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement;
    if (offered) input = el('select', { name, ...described }, el('option', { value: '' }, 'None chosen'),
      ...withGiven(offered, given).map(c => el('option', { value: c.value }, c.label || c.value)));
    else if (many || given[0].includes('\n')) input = el('textarea', { name, rows: 2, ...described });
    else input = el('input', { name, type: 'text', ...described });
    input.value = given.join('\n');
    holder.append(el('label', {}, words, input), said);
  }
  if (others.children.length > 1) form.append(others);
  const message = el('p', { class: 'message', role: 'status' }), button = el('button', { type: 'submit' }, op.title);
  form.append(button, message);
  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (button.disabled) return;
    const data = new FormData(form);
    const values: Record<string, string> = {}, repeated: Record<string, string[]> = {};
    for (const [name, schema] of fields) {
      const raw = data.getAll(name).map(String);
      if (schema.type === 'array') { const list = raw.flatMap(r => r.split('\n')).map(s => s.trim()).filter(Boolean); if (list.length) repeated[name] = list; }
      else if (raw[0]?.trim()) values[name] = raw[0].trim();
    }
    message.textContent = 'Sending to the authoring service…';
    button.disabled = true;     // a second press while the first is on its way would add the record twice
    try {
      const answer = await edit(context.token(), { operation: op.name, values, repeated, new: inputs.new, base_revision: revision });
      const text = answer.accepted ? `Accepted: ${op.title}, revision ${answer.revision?.slice(0, 12)}.` : `Refused: ${answer.refusal}`;
      message.textContent = text;
      announce(text);
      if (answer.accepted) await context.accepted(answer, text);
    } catch (error) {
      message.textContent = `Not sent: ${(error as Error).message || error}`;
      announce(message.textContent);
    } finally { button.disabled = false; }
  });
  return form;
}
// The choices, with any value the record holds that is no longer among them, so that saving it unchanged changes nothing.
function withGiven(offered: Choice[], given: string[]): Choice[] {
  return [...offered, ...given.filter(v => v && !offered.some(c => c.value === v)).map(value => ({ value }))];
}

/** A form that starts with no record chosen, asked for when it is opened, so it starts from what is there then. */
function startForm(op: Operation, words: string, context: OperationContext): HTMLElement {
  const box = el('details', { class: 'add-term start-operation', 'data-start': op.name }, el('summary', {}, words));
  let asked = false;
  box.addEventListener('toggle', async () => {
    if (!box.open || asked) return;
    asked = true;
    const waiting = el('p', { class: 'note', role: 'status' }, 'Asking the authoring service…');
    box.append(waiting);
    try {
      const start = await api.operation(op.name);
      waiting.remove();
      if (!start.given && !op.classes.length)
        box.append(el('p', { class: 'note' }, 'The authoring service does not say what these are now, so the form starts empty.'));
      box.append(operationForm(op, start, start.revision, context, true));
    } catch (error) {
      waiting.remove();
      asked = false;            // closing and opening it asks again
      box.querySelector('.warning')?.remove();
      box.append(el('p', { class: 'warning', role: 'alert' }, String((error as Error).message || error)));
    }
  });
  return box;
}
const oneOf = (names: string[]) => names.length > 1 ? `${names.slice(0, -1).join(', ')} or ${names[names.length - 1]}` : names[0];

/** The forms that add a record: of one class, called by its name on the page, or of every class the declaration names. */
export function addForms(operations: Operation[], context: OperationContext, of?: { iri: string; label: string }): HTMLElement[] {
  const adding = operations.filter(op => op.adds && (!of || op.classes.includes(of.iri)));
  const words = adding.map(op => `Add: ${of ? of.label : oneOf(op.classes.map(short))}`);
  return adding.map((op, i) => startForm(op, words.filter(w => w === words[i]).length > 1 ? `${words[i]} (${op.title})` : words[i], context));
}

const PARTS: [Operation['part'], string][] = [['records', 'Records'], ['vocabulary', 'Vocabulary'], ['taxonomy', 'Taxonomy']];
/** Everything that can be done to the source with no record chosen, by the part of it that is changed. */
export function sourceForms(operations: Operation[], context: OperationContext): HTMLElement[] {
  const out: HTMLElement[] = [];
  for (const [part, heading] of PARTS) {
    const here = operations.filter(op => op.part === part);
    const forms = [...here.filter(op => !op.classes.length).map(op => startForm(op, op.title, context)), ...addForms(here, context)];
    if (forms.length) out.push(el('h4', {}, heading), ...forms);
  }
  return out;
}
