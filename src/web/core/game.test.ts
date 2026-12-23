import { beforeAll, expect, test } from 'bun:test';
import { realGames } from '../test/real-games.ts';
import type { Game } from './game.ts';

let games: Game[] = [];
beforeAll(async () => { games = await realGames(); });

test("in both games, armor chests hide among the treasure chests: each kind's looksLike is one of the game's own", () => {
  const astray = games.flatMap((g) => g.cats.filter((c) => c.looksLike && !g.cats.some((o) => o.key === c.looksLike)).map((c) => `${g.id}:${c.key}`));

  expect([astray, games.map((g) => g.cats.some((c) => c.looksLike))]).toEqual([[], [true, true]]);
});
