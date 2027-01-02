import { beforeAll, expect, test } from 'bun:test';
import { realGames } from '../test/real-games.ts';
import type { Game } from './game.ts';

let games: Game[] = [];
beforeAll(async () => { games = await realGames(); });

test("in both games, armor chests hide among the treasure chests: each kind's looksLike is one of the game's own", () => {
  const astray = games.flatMap((g) => g.cats.filter((c) => c.looksLike && !g.cats.some((o) => o.key === c.looksLike)).map((c) => `${g.id}:${c.key}`));

  expect([astray, games.map((g) => g.cats.some((c) => c.looksLike))]).toEqual([[], [true, true]]);
});

test("each game's legend lists its bosses, the Hinox, Stone Talus and Molduga both games have first", () => {
  const bosses = games.map((g) => g.cats.filter((c) => c.group === 'bosses').map((c) => `${c.key}:${c.data}:${c.icon}`));

  expect(bosses).toEqual([
    ['hinox:hinoxes:hinox', 'talus:taluses:talus', 'molduga:moldugas:molduga', 'lynel:lynels:lynel'],
    ['hinox:hinoxes:hinox', 'talus:taluses:talus', 'molduga:moldugas:molduga', 'flux_construct:flux_constructs:flux_construct',
      'frox:froxes:frox', 'gleeok:gleeoks:gleeok', 'lynel:lynels:lynel'],
  ]);
});

test('both games follow Link live; only Savage Wind teleports him (TotK Recomp only says where he is)', () => {
  expect(games.map((g) => [g.id, g.live, g.teleport])).toEqual([['botw', true, true], ['totk', true, false]]);
});
