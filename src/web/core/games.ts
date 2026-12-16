// The games this app shows, each with its own map, markers and settings, and showing another: the page reloads with it.
import { signal } from '@preact/signals';
import { getJSON, post } from './api.ts';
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

export async function showGame(id: string): Promise<void> {
  await post('/api/games/show', { id });
  page.reload();
}
