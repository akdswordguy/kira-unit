// The Serverpod API for shared runs. Called only when someone presses "Create a public
// link", opens such a link, or deletes one.

let apiUrl;

async function call(method, params) {
  apiUrl ??= (await (await fetch('/config.json')).json()).apiUrl;
  const res = await fetch(`${apiUrl.replace(/\/$/, '')}/sharedRun/${method}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
  });
  if (res.ok) return res.json();
  const reason = await res.json().catch(() => null);
  throw new Error(reason?.data?.message ?? `The server answered ${res.status}. Try again in a minute.`);
}

export const shareRun = (run) => call('share', run);
export const openRun = (publicId) => call('open', { publicId });
export const deleteRun = (publicId, deleteToken) => call('delete', { publicId, deleteToken });
