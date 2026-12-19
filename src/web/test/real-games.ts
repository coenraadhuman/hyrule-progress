import type { Game } from '../core/game.ts';

export const GAME_IDS = ['botw', 'totk'];
let loaded: Promise<Game[]> | null = null;  // a game.ts runs once, so later loads reuse the first

async function load(): Promise<Game[]> {
  const shown = globalThis.HYRULE_GAME;
  const games: Game[] = [];
  for (const id of GAME_IDS) {
    await import(`../games/${id}/game.ts`);
    games.push(globalThis.HYRULE_GAME as Game);
  }
  globalThis.HYRULE_GAME = shown;
  return games;
}

export const realGames = (): Promise<Game[]> => (loaded ??= load());
