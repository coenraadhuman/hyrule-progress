import { expect, test } from 'bun:test';
import { realGames } from '../test/real-games.ts';

test("each game's summary counts its totals in the map data the game files gave", async () => {
  const totals = (await realGames()).map((g) => g.summary(() => 0, () => 0).map(([key, , of]) => [key, of]));

  const fixed = totals.flat().filter(([, of]) => of !== 0);

  expect(fixed).toEqual([]);
});

test("each game's summary names what it counts as the legend does (Sheikah Towers; TotK's two kinds of Korok apart)", async () => {
  const labels = (await realGames()).flatMap((g) => g.summary(() => 0, () => 0).map(([key]) => key));

  expect(labels.filter((key) => !key.startsWith('cat.'))).toEqual([]);
});
