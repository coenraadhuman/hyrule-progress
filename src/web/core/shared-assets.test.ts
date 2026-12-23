import { beforeAll, expect, test } from 'bun:test';
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { realGames } from '../test/real-games.ts';
import type { Game } from './game.ts';

const WEB = join(import.meta.dir, '..');
const NOT_A_CATEGORY = new Set(['player']);  // the player's arrow on the map
const CATEGORY_WORD = /^(?:(?:cat|one)\.(\w+)|done\.(\w+)\.(?:yes|no))$/;
const GROUP_WORD = /^group\.(\w+)$/;
let games: Game[] = [];

beforeAll(async () => { games = await realGames(); });

const coreWords = () => Object.keys(JSON.parse(readFileSync(join(WEB, 'core', 'i18n', 'USen.json'), 'utf-8')));
const showers = (pick: (g: Game) => string[], name: string) => games.filter(g => pick(g).includes(name)).length;
const icons = (g: Game) => g.cats.map(c => c.icon);
const categories = (g: Game) => g.cats.map(c => c.key);
const groups = (g: Game) => g.cats.map(c => c.group);
const summaries = (g: Game) => g.summary(() => 0, () => 0).map(([label]) => label);

function oneGameWord(key: string) {
  const cat = key.match(CATEGORY_WORD);
  if (cat) return showers(categories, cat[1] ?? cat[2]) < 2;
  const group = key.match(GROUP_WORD);
  return group !== null && showers(groups, group[1]) < 2;
}

test('the core icons are ones more than one game shows', () => {
  const names = readdirSync(join(WEB, 'core', 'icons')).map(f => f.replace(/\.svg$/, ''));

  const oneGame = names.filter(i => !NOT_A_CATEGORY.has(i) && showers(icons, i) < 2);

  expect(oneGame).toEqual([]);
});

test('the core words for categories and groups are ones more than one game shows', () => {
  expect(coreWords().filter(oneGameWord)).toEqual([]);
});

test('the core summary words are ones the core shows or more than one game does', () => {
  const oneGame = coreWords().filter(k => k.startsWith('sum.') && showers(summaries, k) === 1);

  expect(oneGame).toEqual([]);
});

test('both games open the legend with the same group, Shrines & Koroks, its shrines first', () => {
  const firsts = games.map((g) => [g.cats[0].group, g.cats[0].key]);

  expect(firsts).toEqual([['shrines', 'shrine'], ['shrines', 'shrine']]);
});
