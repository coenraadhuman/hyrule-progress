// Before every test file (bunfig.toml): a made-up game shown; after each test, the DOM emptied and the real fetch().
import { afterEach } from 'bun:test';
import { cleanup } from '@testing-library/preact';
import { realApi } from './fake-api.ts';
import { fakeGame } from './fake-game.ts';

globalThis.HYRULE_GAME = fakeGame;
afterEach(() => {
  cleanup();
  realApi();
});
