// Runs Python for the page. It is a separate worker so that an endless loop in someone's
// code can be stopped by throwing the worker away.
import { loadPyodide } from '/vendor/pyodide/pyodide.mjs';

const WHEELS = [
  'coverage-7.18.0-py3-none-any.whl', 'iniconfig-2.3.1-py3-none-any.whl',
  'packaging-26.4-py3-none-any.whl', 'pluggy-1.7.0-py3-none-any.whl',
  'pygments-2.21.1-py3-none-any.whl', 'pytest-9.2.0-py3-none-any.whl',
];

async function bytes(url, options) {
  const res = await fetch(url, options);
  if (!res.ok) throw new Error(`${url} answered ${res.status}`);
  return res.arrayBuffer();
}

const ready = (async () => {
  const [py, agent, ...wheels] = await Promise.all([
    loadPyodide({ indexURL: '/vendor/pyodide/' }),
    bytes('/agent.zip'),
    ...WHEELS.map((w) => bytes(`/vendor/wheels/${w}`)),
  ]);
  for (const w of wheels) py.unpackArchive(w, 'whl');
  py.FS.mkdirTree('/app');
  py.unpackArchive(agent, 'zip', { extractDir: '/app' });
  py.runPython("import sys; sys.path.insert(0, '/app')");
  return py.pyimport('kira_web');
})();

ready.then(() => postMessage({ ready: true }), (e) => postMessage({ failed: String(e) }));

onmessage = async ({ data }) => {
  const web = await ready;
  postMessage({ id: data.id, result: web.call(data.request) });
};
