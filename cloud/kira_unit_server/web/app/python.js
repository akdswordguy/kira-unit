// The page's side of the Python worker: start it, ask it things, replace it when it hangs.

const STEP_LIMIT = 60_000; // one step is reading code or running its tests; normally under 5 s

let worker = null;
let started = null;
let pending = null;

function start() {
  worker = new Worker('/py-worker.js', { type: 'module' });
  started = new Promise((resolve, reject) => {
    worker.onerror = (e) => reject(new Error(e.message || 'Python could not start.'));
    worker.onmessage = ({ data }) => {
      if (data.ready) resolve();
      else if (data.failed) reject(new Error(`Python could not start: ${data.failed}`));
      else if (pending?.id === data.id) pending.resolve(JSON.parse(data.result));
    };
  });
  started.catch(() => { worker = null; });
  return started;
}

export function warmUp() {
  return worker ? started : start();
}

export function stopPython(reason) {
  worker?.terminate();
  worker = null;
  pending?.reject(reason);
}

let lastId = 0;

async function ask(op, args, replies) {
  await warmUp();
  const id = ++lastId;
  const timer = setTimeout(() => stopPython(new Error(
    'Your code or a test ran for over a minute, so it was stopped. Look for an endless loop.')), STEP_LIMIT);
  try {
    return await new Promise((resolve, reject) => {
      pending = { id, resolve, reject };
      worker.postMessage({ id, request: JSON.stringify({ op, args, replies }) });
    });
  } finally {
    clearTimeout(timer);
    pending = null;
  }
}

/// Runs one operation, asking `model` each time Python needs an answer from it.
export async function python(op, args, { model, onLog } = {}) {
  const replies = [];
  for (;;) {
    const out = await ask(op, args, replies);
    onLog?.(out.log);
    if (out.error) throw new Error(out.error);
    if (!out.need) return out;
    if (!model) throw new Error('This step needs a model. Pick one under "Who writes the tests".');
    replies.push(await model(out.need, replies.length));
  }
}
