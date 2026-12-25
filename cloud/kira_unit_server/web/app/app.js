import { python, stopPython, warmUp } from '/python.js';
import { browserProblem, inBrowser, ollama, ollamaModels, prepared, Stopped } from '/models.js';
import { deleteRun, openRun, shareRun } from '/api.js';

const $ = (id) => document.getElementById(id);
const TEXT_FIELDS = ['code', 'filename', 'inputs', 'output', 'behaviour', 'special'];
const RESULT = { passed: ['passes', 'pass'], failed: ['fails', 'fail'], error: ['error', 'fail'],
  skipped: ['skipped', 'gap'], 'not run': ['not run', 'gap'] };
const STATUS = { pass: ['PASS', 'pass'], fail: ['FAIL', 'fail'], 'not covered': ['NO TEST', 'gap'] };
const FAULTS = [['not classified', 'Not decided'], ['code bug', 'The code is wrong'],
  ['wrong test', 'The test is wrong'], ['unclear requirement', 'The description is unclear']];

let samples = [];
let sample = null;      // the example in the form, while it is unchanged
let helpers = [];
let run = null;         // { state, view, files } of the run on screen
let selected = 0;
let shared = null;      // the stored run when the page was opened from a public link
let busy = null;        // AbortController while something runs
let receipt = null;

/// Builds an element. Text always goes in as text, never as HTML.
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k.startsWith('on')) node.addEventListener(k.slice(2), v);
    else if (k in node) node[k] = v;
    else node.setAttribute(k, v);
  }
  node.append(...children.filter((c) => c !== null && c !== undefined));
  return node;
}

// ---------------------------------------------------------------- the form

function readForm() {
  const form = Object.fromEntries(TEXT_FIELDS.map((f) => [f, $(f).value]));
  return { ...form, func: $('func').value, helpers };
}

function fillForm(form) {
  for (const f of TEXT_FIELDS) $(f).value = form[f] ?? '';
  helpers = form.helpers ?? [];
  drawHelpers();
  listFunctions(form.func);
}

function listFunctions(prefer = $('func').value) {
  // A quick read for the menu. Python does the real parsing when the tests run.
  const names = [...$('code').value.matchAll(/^(?:async\s+)?(?:def|class)\s+([A-Za-z]\w*)/gm)].map((m) => m[1]);
  $('func').replaceChildren(...(names.length ? names : ['']).map((n) => el('option', { value: n }, n || 'None found yet')));
  if (names.includes(prefer)) $('func').value = prefer;
}

function drawHelpers() {
  $('helpers').replaceChildren(...helpers.map((h, i) => el('li', {}, h.name,
    el('button', { type: 'button', className: 'quiet', 'aria-label': `Remove ${h.name}`,
      onclick: () => { helpers.splice(i, 1); drawHelpers(); formChanged(); } }, 'Remove'))));
  if (helpers.length) $('helpers-box').open = true;
}

function loadSample(s) {
  leaveShared();
  sample = s;
  fillForm(s.form);
  document.querySelector('[value=prepared]').disabled = false;
  chooseEngine('prepared');
  drawSamples();
}

function drawSamples() {
  $('samples').replaceChildren(...samples.map((s) => el('button', { type: 'button', className: 'quiet',
    'aria-pressed': String(s === sample), onclick: () => loadSample(s) }, s.title, el('small', {}, s.note))));
}

function formChanged() {
  if (!sample) return;
  sample = null;
  drawSamples();
  document.querySelector('[value=prepared]').disabled = true;
  if (engineName() === 'prepared') chooseEngine('browser');
  $('status').textContent = 'You changed the example, so a model has to write the tests now.';
}

const engineName = () => document.querySelector('[name=engine]:checked')?.value;

function chooseEngine(name) {
  document.querySelector(`[name=engine][value=${name}]`).checked = true;
  $('browser-opts').hidden = name !== 'browser';
  $('ollama-opts').hidden = name !== 'ollama';
}

function pickModel(onProgress) {
  const options = { onProgress, signal: busy.signal };
  if (engineName() === 'ollama') {
    const host = $('ollama-host').value.trim().replace(/\/$/, '');
    const name = $('ollama-model').value.trim();
    return { name, host, ask: ollama(host, name, options) };
  }
  if (engineName() === 'browser') {
    const name = $('browser-model').value;
    return { name, host: 'this browser', ask: inBrowser(name, options) };
  }
  return { name: 'prepared example', host: 'no model', ask: prepared(sample?.replies ?? []) };
}

// ---------------------------------------------------------------- running

function showError(message) {
  $('error').textContent = message;
  $('error').hidden = !message;
}

/// Runs `work` with the buttons locked and Stop available.
async function whileBusy(status, first, work) {
  if (busy) return;
  busy = new AbortController();
  showError('');
  status.textContent = first;
  const locked = [...document.querySelectorAll('#run, #regen, #change-go, #detail button, #samples button')];
  locked.forEach((b) => { b.disabled = true; });
  $('stop').hidden = false;
  try {
    status.textContent = await work((text) => { status.textContent = text; }) ?? '';
  } catch (e) {
    status.textContent = '';
    if (e instanceof Stopped) status.textContent = 'Stopped.';
    else if (status === $('status')) showError(e.message || `Something went wrong (${e.name ?? 'unknown error'}). Try again.`);
    else status.textContent = e.message;
  } finally {
    busy = null;
    $('stop').hidden = true;
    locked.forEach((b) => { b.disabled = false; });
  }
}

function writeTests(status, requirements = '') {
  const form = requirements ? run.state.form : readForm();
  if (!form.code.trim()) return showError('Paste some Python code first.');
  if (![form.inputs, form.output, form.behaviour, form.special].some((t) => t.trim())) {
    return showError('Say what the code should do first. The tests are written from that.');
  }
  if (requirements && engineName() === 'prepared') {
    status.textContent = 'Pick a model under "Who writes the tests" first. Prepared answers only fit the original list.';
    return;
  }
  return whileBusy(status, 'Starting Python (about 14 MB the first time)', async (say) => {
    if (!requirements) $('results').hidden = true;
    const problem = engineName() === 'browser' && await browserProblem();
    if (problem) throw new Error(`${problem} Use your own Ollama instead.`);
    await warmUp();
    const model = pickModel(say);
    $('log-box').hidden = false;
    say('Reading your code');
    const out = await python('run', { form, model: model.name, host: model.host, attempts: 3, requirements }, {
      model: (need, n) => {
        say(model.name === 'prepared example' ? 'Running the tests' : 'The model is thinking');
        return model.ask(need, n);
      },
      onLog: (lines) => { $('log').textContent = lines.join('\n'); },
    });
    selected = firstToLookAt(out.view);
    showRun(out);
    $('verdict').focus();
    return 'Done.';
  });
}

const firstToLookAt = (view) => Math.max(0, view.tests.findIndex((t) => t.outcome !== 'passed'));

// ---------------------------------------------------------------- results

function showRun(out) {
  run = out;
  receipt = null;
  $('share-result').hidden = true;
  $('share-status').textContent = '';
  $('results').hidden = false;
  $('after').hidden = Boolean(shared);
  const { view } = run;
  const { met, failing, uncovered, total } = view.counts;

  let verdict;
  if (view.collection_error) verdict = 'The tests could not be loaded, so nothing was checked.';
  else if (failing) verdict = `${view.module} breaks ${failing} of ${total} requirements.`;
  else if (uncovered) verdict = `${met} of ${total} requirements pass. ${uncovered} ${uncovered === 1 ? 'has' : 'have'} no test.`;
  else verdict = `${view.module} meets all ${total} requirements.`;
  $('verdict').textContent = verdict;

  const passed = view.tests.filter((t) => t.outcome === 'passed').length;
  $('facts').textContent = `${passed} of ${view.tests.length} tests pass`
    + (view.coverage === null ? '' : `, ${view.coverage}% of the code was run`);
  $('origin').textContent = view.model === 'prepared example'
    ? 'These tests were prepared in advance for the example, not written by a model. The results are real: pytest just ran them.'
    : `Written by ${view.model}.` + (view.source === 'plain English'
      ? ' It also turned your description into the requirements below. Check them, because every result is measured against them.' : '');
  if (shared) $('origin').textContent = `Written by: ${view.model}. Run on ${view.created}.`;

  $('reqs').replaceChildren(...view.requirements.map(requirement), ...leftOut(view));
  drawDetail();
  if (shared) return;
  $('req-list').value = view.requirements.map((r) => `${r.id}: ${r.text}`).join('\n');
  drawKept();
}

function requirement(r) {
  const [word, tone] = STATUS[r.status];
  const kinds = Object.entries(r.cases);
  const tried = kinds.filter(([, v]) => v !== 'none').map(([k]) => k);
  const missing = kinds.filter(([, v]) => v === 'none').map(([k]) => k);
  return el('li', {},
    el('div', { className: 'req-head' },
      el('span', { className: `state ${tone}` }, word),
      el('p', {}, el('span', { className: 'req-id' }, `${r.id} `), ...withCode(r.text))),
    r.warning ? el('p', { className: 'warn' }, `May not match your description: ${r.warning}`) : null,
    el('p', { className: 'cases' }, tried.length ? `Tried ${tried.join(', ')} input.` : 'No input tried.',
      missing.length && tried.length ? ` Not tried: ${missing.join(', ')}.` : ''),
    el('ul', { className: 'tests' }, ...r.tests.map((i) => testButton(i))));
}

/// Requirements mark names with backticks; show those as code.
const withCode = (text) => text.split('`').map((part, i) => (i % 2 ? el('code', {}, part) : part));

/// Tests that no requirement counts: rejected ones, and ones without a requirement tag.
function leftOut(view) {
  const counted = new Set(view.requirements.flatMap((r) => r.tests));
  const rest = view.tests.map((_, i) => i).filter((i) => !counted.has(i));
  return rest.length ? [el('li', {}, el('p', { className: 'left-out' }, 'Not counted: rejected, or not tied to a requirement'),
    el('ul', { className: 'tests' }, ...rest.map(testButton)))] : [];
}

function testButton(i) {
  const t = run.view.tests[i];
  const [word, tone] = t.decision === 'reject' ? ['rejected', 'gap'] : RESULT[t.outcome];
  return el('li', {}, el('button', { type: 'button', 'aria-current': String(i === selected), 'data-test': i,
    onclick: () => select(i) }, el('span', {}, t.name), el('span', { className: tone }, word)));
}

function select(i) {
  selected = i;
  document.querySelectorAll('[data-test]').forEach((b) => b.setAttribute('aria-current', String(Number(b.dataset.test) === i)));
  drawDetail();
  if (matchMedia('(max-width:860px)').matches) $('detail').scrollIntoView({ block: 'start' });
}

function drawDetail() {
  const t = run.view.tests[selected];
  if (!t) return $('detail').replaceChildren(el('p', {}, 'The model wrote no tests. Run it again, or pick a larger model.'));
  const [word, tone] = RESULT[t.outcome];
  const code = el('textarea', { id: 'test-code', className: 'code', spellcheck: false, readOnly: Boolean(shared), value: t.code });
  tabKey(code);
  const facts = [t.reqs.join(', ') || 'no requirement', t.case, t.cases].filter(Boolean).join(', ');
  const parts = [
    el('h3', {}, t.name),
    el('p', { className: 'hint' }, el('span', { className: tone }, word), `, checks ${facts}`,
      t.rewritten ? ', changed by the model on request' : ''),
    el('label', { htmlFor: 'test-code' }, shared ? 'Test' : 'Test (you can edit it)'), code,
  ];
  if (t.output) parts.push(el('p', { className: 'hint' }, 'What pytest said'), el('pre', { className: 'output', tabIndex: 0 }, t.output));

  if (shared) {
    if (t.note) parts.push(el('p', {}, `Reviewer: ${t.note}`));
  } else {
    const fault = el('select', { id: 'fault' }, ...FAULTS.map(([v, label]) => el('option', { value: v }, label)));
    fault.value = t.kind || 'not classified';
    const note = el('input', { id: 'note', value: t.note, autocomplete: 'off', placeholder: 'Why, in a sentence. It goes in the report.' });
    if (t.outcome !== 'passed') parts.push(el('label', { htmlFor: 'fault' }, 'Whose fault is it?'), fault);
    parts.push(el('label', { htmlFor: 'note' }, 'Note'), note);
    const status = el('p', { className: 'hint', role: 'status' }, decisionText(t.decision));
    const act = (decision) => () => whileBusy(status, 'Saving', async () => {
      const index = selected;
      const out = await python('decide', { state: run.state, index, decision, code: code.value, kind: fault.value, note: note.value });
      const next = out.view.tests.findIndex((x, i) => i > index && !x.decision);
      if (out.state.tests[index].decision !== 'edit' && next >= 0) selected = next;
      const name = out.view.tests[index].name;
      showRun(out);
      $('kept-note').textContent += ` Last: ${name}. ${out.message}`;
    });
    parts.push(el('div', { className: 'buttons' },
      el('button', { type: 'button', className: 'quiet', 'aria-pressed': String(['keep', 'edit'].includes(t.decision)), onclick: act('keep') }, 'Keep this test'),
      el('button', { type: 'button', className: 'quiet danger', 'aria-pressed': String(t.decision === 'reject'), onclick: act('reject') }, 'Reject it')), status);
  }
  $('detail').replaceChildren(...parts);
}

const decisionText = (d) => ({ keep: 'You kept this test.', edit: 'You kept this test with your edit.', reject: 'You rejected this test.' }[d] ?? '');

function drawKept() {
  const { tests } = run.view;
  const kept = tests.filter((t) => ['keep', 'edit'].includes(t.decision)).length;
  const open = tests.filter((t) => !t.decision).length;
  $('kept-note').textContent = kept ? `${kept} kept, ${open} not reviewed yet.` : 'Keep at least one test above to download a test file.';
  $('dl-tests').disabled = !kept;
}

function download(name, text) {
  const link = el('a', { href: URL.createObjectURL(new Blob([text], { type: 'text/plain' })), download: name });
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

// ---------------------------------------------------------------- public links

async function createLink() {
  $('share').disabled = true;
  $('share-status').textContent = 'Creating the link';
  try {
    const { view, state } = run;
    receipt = await shareRun({
      module: view.module, model: view.model, requirementsMet: view.counts.met,
      requirementsTotal: view.counts.total, content: JSON.stringify({ view, form: state.form }),
    });
    $('share-url').value = `${location.origin}/r/${receipt.publicId}`;
    $('share-result').hidden = false;
    $('share-status').textContent = 'You can delete it until you close this page or start another run.';
  } catch (e) {
    $('share-status').textContent = e.message;
  }
  $('share').disabled = false;
}

async function deleteLink() {
  try {
    await deleteRun(receipt.publicId, receipt.deleteToken);
    $('share-result').hidden = true;
    $('share-status').textContent = 'The link no longer works.';
  } catch (e) {
    $('share-status').textContent = e.message;
  }
}

async function openShared(id) {
  $('form').hidden = true;
  $('shared-bar').hidden = false;
  $('shared-open').hidden = true;
  $('shared-text').textContent = 'Opening the shared run';
  try {
    const found = await openRun(id);
    if (!found) throw new Error('This link does not exist or was deleted.');
    shared = JSON.parse(found.content);
    $('shared-text').textContent = `Someone shared this run of ${found.module}. You are reading saved results.`;
    $('shared-open').hidden = false;
    selected = firstToLookAt(shared.view);
    showRun({ view: shared.view });
  } catch (e) {
    $('shared-text').textContent = e.message;
    $('shared-open').hidden = false;
    $('shared-open').textContent = 'Start a run of your own';
  }
}

function leaveShared() {
  if ($('form').hidden) history.replaceState(null, '', '/');
  shared = null;
  $('shared-bar').hidden = true;
  $('form').hidden = false;
  $('results').hidden = true;
}

// ---------------------------------------------------------------- wiring

function tabKey(box) {
  let leaving = false;
  box.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') { leaving = true; return; }
    if (e.key === 'Tab' && !e.shiftKey && !leaving && !box.readOnly) {
      e.preventDefault();
      box.setRangeText('    ', box.selectionStart, box.selectionEnd, 'end');
      box.dispatchEvent(new Event('input', { bubbles: true }));
    }
    if (e.key !== 'Shift') leaving = false;
  });
}

async function readFiles(input) {
  const files = await Promise.all([...input.files].map(async (f) => ({ name: f.name, text: await f.text() })));
  input.value = '';
  return files;
}

tabKey($('code'));
$('code').addEventListener('input', () => listFunctions());
for (const f of [...TEXT_FIELDS, 'func']) $(f).addEventListener('input', formChanged);
$('upload').onclick = () => $('upload-input').click();
$('upload-input').onchange = async (e) => {
  const [file] = await readFiles(e.target);
  if (!file) return;
  $('code').value = file.text;
  $('filename').value = file.name;
  listFunctions();
  formChanged();
};
$('helpers-add').onclick = () => $('helpers-input').click();
$('helpers-input').onchange = async (e) => {
  helpers = [...helpers, ...await readFiles(e.target)];
  drawHelpers();
  formChanged();
};
document.querySelectorAll('[name=engine]').forEach((r) => { r.onchange = () => chooseEngine(r.value); });
$('form').onsubmit = (e) => { e.preventDefault(); writeTests($('status')); };
$('stop').onclick = () => { busy?.abort(); stopPython(new Stopped()); };
$('regen').onclick = () => writeTests($('change-status'), $('req-list').value);
$('change-go').onclick = () => {
  const text = $('change').value.trim();
  if (!text) { $('change-status').textContent = 'Type what you want changed first.'; return; }
  if (engineName() === 'prepared') {
    $('change-status').textContent = 'Pick a model under "Who writes the tests" first. Prepared answers cannot take requests.';
    return;
  }
  whileBusy($('change-status'), 'The model is thinking', async (say) => {
    const model = pickModel(say);
    const out = await python('change', { state: run.state, text, model: model.name, host: model.host }, { model: model.ask });
    if (out.focus === null) return out.message;
    if (out.focus >= 0) selected = out.focus;
    showRun(out);
    $('change').value = '';
    return out.message.replaceAll('`', '');
  });
};
$('dl-tests').onclick = () => download(`test_${run.view.module}.py`, run.files.tests);
$('dl-report').onclick = () => download(`${run.view.module}_report.md`, run.files.report);
$('share').onclick = createLink;
$('share-delete').onclick = deleteLink;
$('share-copy').onclick = async () => {
  $('share-url').select();
  try {
    await navigator.clipboard.writeText($('share-url').value);
    $('share-status').textContent = 'Copied.';
  } catch {
    $('share-status').textContent = 'Press Ctrl+C to copy the selected link.';
  }
};
$('shared-open').onclick = async () => {
  const form = shared?.form;
  if (!form) {
    await samplesReady;
    return loadSample(samples[0]);
  }
  leaveShared();
  sample = null;
  fillForm(form);
  drawSamples();
  document.querySelector('[value=prepared]').disabled = true;
  chooseEngine('browser');
};
$('ollama-check').onclick = async () => {
  $('ollama-status').textContent = 'Checking';
  try {
    const names = await ollamaModels($('ollama-host').value.trim().replace(/\/$/, ''));
    $('ollama-models').replaceChildren(...names.map((n) => el('option', { value: n })));
    $('ollama-status').textContent = names.length ? `Connected. Models: ${names.join(', ')}` : 'Connected, but it has no models. Run: ollama pull qwen2.5-coder:7b';
  } catch {
    $('ollama-status').textContent = 'No answer. Check that Ollama is running and that it allows this site.';
    $('ollama-help').open = true;
  }
};
$('ollama-cmd').textContent = `setx OLLAMA_ORIGINS "${location.origin}"`;

browserProblem().then((problem) => {
  if (problem) $('browser-note').textContent = `${problem} Use your Ollama instead.`;
});

const link = location.pathname.match(/^\/r\/([0-9a-f-]{36})$/i);
if (link) openShared(link[1]); // does not wait for the examples below
const samplesReady = fetch('/samples.json').then((r) => r.json()).then((list) => { samples = list; });
await samplesReady;
if (link) {
  drawSamples();
} else {
  loadSample(samples[0]);
  warmUp().catch(() => {}); // the run reports it properly if it still fails
}
