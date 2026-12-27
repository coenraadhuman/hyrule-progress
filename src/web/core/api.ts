// The app's API (core/api/ in the Python package). A POST carries the header core/api/guard.py asks for, so another
// web page can't send one.
export const HEADERS = { 'Content-Type': 'application/json', 'X-Hyrule-Progress': '1' };

async function answer<T>(r: Response): Promise<T> {
  const j = await r.json();
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j as T;
}
const reading = (cache: RequestCache) => async <T = Record<string, unknown>>(url: string): Promise<T> =>
  answer<T>(await fetch(url, { cache }));
export const getJSON = reading('no-store');
export const getBuilt = reading('no-cache'); // a file built at setup: "not modified" while unchanged (core/served.py)
export const post = async <T = Record<string, unknown>>(url: string, body: unknown = {}): Promise<T> =>
  answer<T>(await fetch(url, { method: 'POST', headers: HEADERS, body: JSON.stringify(body) }));

// What the page needs before it starts, read at once (a synchronous request: nothing can be drawn before it anyway,
// and the app answers from this PC); `fallback` when the app doesn't answer.
export function readNow<T>(url: string, fallback: T): T {
  try {
    const x = new XMLHttpRequest();
    x.open('GET', url, false);
    x.send();
    if (x.status === 200) return (JSON.parse(x.responseText) as T) ?? fallback;
  } catch {
    // the app not answering: the page says so once it starts
  }
  return fallback;
}
