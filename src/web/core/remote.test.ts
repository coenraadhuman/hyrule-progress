import { expect, test } from 'bun:test';
import { remoteOf } from './remote.ts';

test('this PC behind a domain of its own (a tunnel, a proxy) is this PC: the app says so, not the address', () => {
  expect(remoteOf({ remote: false }, 'maps.example.org')).toBe(false);
});

test('the phone view is the phone view whatever its address', () => {
  expect(remoteOf({ remote: true }, 'localhost')).toBe(true);
});

test("while the app doesn't answer, the address decides", () => {
  expect(remoteOf(null, '127.0.0.1')).toBe(false);
  expect(remoteOf(null, '192.168.1.20')).toBe(true);
});
