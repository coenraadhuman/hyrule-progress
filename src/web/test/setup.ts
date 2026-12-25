// Before every test file (bunfig.toml): a made-up game shown, no app to read from at once and no worker (the masks are
// laid on the page, map/maskcomposer.ts); after each test, the DOM emptied and fetch() answered by no app again.
import { afterEach } from 'bun:test';
import { cleanup } from '@testing-library/preact';
import { noApp } from './fake-api.ts';
import { fakeGame } from './fake-game.ts';

globalThis.HYRULE_GAME = fakeGame;
// no app to read from at once (api.ts readNow): every module starts from its fallback, and no request leaves the test
globalThis.XMLHttpRequest = class {
  open(): void {}
  send(): void {
    throw new Error('no app in the tests');
  }
} as unknown as typeof XMLHttpRequest;
noApp();
delete (globalThis as { Worker?: unknown }).Worker;
afterEach(() => {
  cleanup();
  noApp();
});
