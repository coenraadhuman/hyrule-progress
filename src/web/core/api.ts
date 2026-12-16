// The app's API (core/api/ in the Python package). A POST carries the header core/api/guard.py asks for, so another
// web page can't send one.
export const HEADERS = { 'Content-Type': 'application/json', 'X-Hyrule-Progress': '1' };

async function answer<T>(r: Response): Promise<T> {
  const j = await r.json();
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j as T;
}
export const getJSON = async <T = Record<string, unknown>>(url: string): Promise<T> =>
  answer<T>(await fetch(url, { cache: 'no-store' }));
export const post = async <T = Record<string, unknown>>(url: string, body: unknown = {}): Promise<T> =>
  answer<T>(await fetch(url, { method: 'POST', headers: HEADERS, body: JSON.stringify(body) }));
