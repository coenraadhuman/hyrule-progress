// The games this app shows, each with its own map, markers and settings, and showing another: the page reloads with it.
// This PC asks the app to show it (for every page); another device (the phone view) only looks at it itself, by a
// cookie the app reads its requests by (core/api/context.py), and never changes what this PC shows.
import { signal } from '@preact/signals';
import { getJSON, post } from './api.ts';
import { REMOTE } from './env.ts';
import { page } from './page.ts';

export interface GameChoice {
  id: string;
  name: string;
  set_up: boolean;
  shown: boolean;
}
export const games = signal<GameChoice[]>([]);

export async function loadGames(): Promise<void> {
  games.value = await getJSON<{ games: GameChoice[] }>('/api/games').then((r) => r.games, () => []);
}

const GAME_COOKIE = 'hyrule_game';
const YEAR_S = 365 * 24 * 3600;

export async function showGame(id: string, remote = REMOTE): Promise<void> {
  if (remote) document.cookie = `${GAME_COOKIE}=${encodeURIComponent(id)}; path=/; max-age=${YEAR_S}; SameSite=Lax`;
  else await post('/api/games/show', { id });
  page.reload();
}
