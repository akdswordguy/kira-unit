// Where answers come from: prepared text, a model in this browser, or the visitor's Ollama.
// All free, and none of them send anything to this site's server.

export class Stopped extends Error {}

export function prepared(replies) {
  return async (_need, n) => {
    if (n >= replies.length) throw new Error('The prepared answers only cover the example as it was. Pick a model instead.');
    return replies[n];
  };
}

export async function ollamaModels(host) {
  const res = await fetch(`${host}/api/tags`);
  if (!res.ok) throw new Error(`Ollama answered ${res.status}.`);
  return (await res.json()).models.map((m) => m.name);
}

export function ollama(host, name, { onProgress, signal }) {
  return async ({ system, user }) => {
    let res;
    try {
      res = await fetch(`${host}/api/chat`, {
        method: 'POST',
        signal,
        body: JSON.stringify({
          model: name,
          messages: [{ role: 'system', content: system }, { role: 'user', content: user }],
          options: { temperature: 0.1, num_ctx: 8192 },
        }),
      });
    } catch (e) {
      if (signal.aborted) throw new Stopped();
      throw new Error(`Cannot reach Ollama at ${host}. Open "Let this site use your Ollama" for the one-time setup.`);
    }
    if (res.status === 404) throw new Error(`Ollama does not have ${name}. Run: ollama pull ${name}`);
    if (!res.ok) throw new Error(`Ollama answered ${res.status}: ${(await res.text()).slice(0, 300)}`);

    let text = '';
    let rest = '';
    const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
    try {
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        const lines = (rest + value).split('\n');
        rest = lines.pop();
        for (const line of lines.filter(Boolean)) {
          const part = JSON.parse(line);
          if (part.error) throw new Error(`Ollama stopped: ${part.error}`);
          text += part.message?.content ?? '';
        }
        onProgress(`The model has written ${text.length} characters`);
      }
    } catch (e) {
      if (signal.aborted) throw new Stopped();
      throw e;
    }
    return text;
  };
}

/// Null when this browser can run a model, otherwise the reason it cannot.
export async function browserProblem() {
  if (!navigator.gpu) return 'This browser has no WebGPU. Use a recent Chrome or Edge on a computer.';
  const adapter = await navigator.gpu.requestAdapter().catch(() => null);
  if (!adapter) return 'No graphics card is available to this browser.';
  if (!adapter.features.has('shader-f16')) return 'This graphics card lacks a feature the models need (shader-f16).';
  return null;
}

let engine = null;
let loaded = '';

export function inBrowser(name, { onProgress, signal }) {
  return async ({ system, user }) => {
    if (loaded !== name) {
      const { CreateWebWorkerMLCEngine } = await import('/vendor/web-llm/index.js');
      dropBrowserModel();
      const worker = new Worker('/llm-worker.js', { type: 'module' });
      // Stopping mid-download drops the worker; a model that finished loading is kept.
      signal.addEventListener('abort', () => { if (loaded !== name) dropBrowserModel(); }, { once: true });
      const stopped = new Promise((_, reject) => signal.addEventListener('abort', () => reject(new Stopped()), { once: true }));
      const next = CreateWebWorkerMLCEngine(worker, name, {
        initProgressCallback: (p) => onProgress(p.text),
      }, { context_window_size: 8192 });
      engine = { worker };
      try {
        engine.api = await Promise.race([next, stopped]);
      } catch (e) {
        dropBrowserModel();
        throw e;
      }
      loaded = name;
    }
    const stream = await engine.api.chat.completions.create({
      stream: true,
      temperature: 0.1,
      messages: [{ role: 'system', content: system }, { role: 'user', content: user }],
    });
    let text = '';
    for await (const part of stream) {
      if (signal.aborted) {
        engine.api.interruptGenerate();
        throw new Stopped();
      }
      text += part.choices[0]?.delta?.content ?? '';
      onProgress(`The model has written ${text.length} characters`);
    }
    return text;
  };
}

function dropBrowserModel() {
  engine?.worker.terminate();
  engine = null;
  loaded = '';
}
