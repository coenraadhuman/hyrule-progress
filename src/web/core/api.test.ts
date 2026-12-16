import { afterEach, describe, expect, test } from 'bun:test';
import { getJSON, post } from './api.ts';

const realFetch = globalThis.fetch;
let asked: [string, RequestInit | undefined][] = [];
function answer(status: number, body: unknown) {
  asked = [];
  globalThis.fetch = (async (url: string, init?: RequestInit) => {
    asked.push([url, init]);
    return new Response(JSON.stringify(body), { status, statusText: 'Nope' });
  }) as typeof fetch;
}
afterEach(() => {
  globalThis.fetch = realFetch;
});

describe('getJSON', () => {
  test("gives the app's answer, never from the browser's cache", async () => {
    answer(200, { ok: 1 });

    expect(await getJSON('/api/x')).toEqual({ ok: 1 });
    expect(asked[0][1]?.cache).toBe('no-store');
  });

  test("fails with the app's error, else the status", async () => {
    answer(404, { error: 'not found' });
    expect(getJSON('/api/x')).rejects.toThrow('not found');
    answer(500, {});
    expect(getJSON('/api/x')).rejects.toThrow('Nope');
  });
});

describe('post', () => {
  test("sends JSON with the header the app's guard asks for", async () => {
    answer(200, { ok: true });

    await post('/api/x', { a: 1 });
    await post('/api/y');

    const [url, init] = asked[0];
    expect(url).toBe('/api/x');
    expect(init?.headers).toMatchObject({ 'X-Hyrule-Progress': '1' });
    expect(init?.body).toBe('{"a":1}');
    expect(asked[1][1]?.body).toBe('{}');
  });
});
