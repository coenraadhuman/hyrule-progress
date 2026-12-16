// A made-up app for the page's tests: answers fetch() per address (and method), and notes what was asked. The real
// fetch() is back after every test (setup.ts).
type Answer = [number, unknown] | ((body: unknown) => [number, unknown]);
const realFetch = globalThis.fetch;
export const asked: { url: string; method: string; body: unknown }[] = [];

export function fakeApi(routes: Record<string, Answer>, otherwise: Answer = [404, { error: 'not found' }]): void {
  asked.length = 0;
  globalThis.fetch = (async (url: string, init?: RequestInit) => {
    const method = init?.method ?? 'GET';
    const body = init?.body ? JSON.parse(String(init.body)) : undefined;
    asked.push({ url, method, body });
    const route = routes[`${method} ${url}`] ?? routes[url] ?? otherwise;
    const [status, json] = typeof route === 'function' ? route(body) : route;
    return new Response(JSON.stringify(json), { status });
  }) as typeof fetch;
}
// The same answer to every request.
export const answerAll = (status: number, json: unknown): void => fakeApi({}, [status, json]);
export const realApi = (): void => {
  globalThis.fetch = realFetch;
};
