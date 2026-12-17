// Before every test file (bunfig.toml): a made-up game shown and no app to read from at once; after each test, the
// DOM emptied and the real fetch().
import { afterEach } from 'bun:test';
import { cleanup } from '@testing-library/preact';
import { realApi } from './fake-api.ts';
import { fakeGame } from './fake-game.ts';

globalThis.HYRULE_GAME = fakeGame;
// no app to read from at once (api.ts readNow): every module starts from its fallback, and no request leaves the test
globalThis.XMLHttpRequest = class {
  open(): void {}
  send(): void {
    throw new Error('no app in the tests');
  }
} as unknown as typeof XMLHttpRequest;
afterEach(() => {
  cleanup();
  realApi();
});
