import { beforeEach, expect, test } from 'bun:test';
import { fairiesRestored, greatFairies, maxLevel, oState, oStatus, outfitCounts, outfitQuest, piecesIn, pieceById, sourceWhere } from './outfits.ts';
import { data, omode, outfits, progress, quests, search } from './state.ts';
import type { MapData, OutfitSet, Piece } from './types.ts';

const piece = (id: string, levels = 1, more: Partial<Piece> = {}): Piece => ({
  id, name: `${id} Cap`, slot: 'head', levels: Array.from({ length: levels }, () => ({ mats: [] })), sources: [], ...more,
});
const SETS: OutfitSet[] = [
  { name: 'Hiker', pieces: [piece('hat', 3, { effect: 'Warm', sources: [{ type: 'shop', who: 'Ann', place: 'Town' }] }), piece('boot', 3)] },
  { name: 'Diver', pieces: [piece('mask')] },
];

beforeEach(() => {
  outfits.value = SETS;
  omode.value = 'all';
  search.value = '';
  quests.value = [];
  progress.value = { slot: 1, mtime: 1, playtime: 0, done: { great_fairy: [1, 0, 1] }, outfits: { hat: [2, 2], boot: [0, -1], mask: [0, 0] } };
});

test('a piece is missing, had, stored or at its best level', () => {
  expect(['hat', 'boot', 'mask'].map((id) => oStatus(pieceById(id) as Piece))).toEqual(['max', 'stored', 'have']);
  expect(oStatus(piece('new'))).toBe('missing');
  expect(oState(piece('new'))).toEqual([-1, -1]);
  expect(maxLevel(pieceById('hat') as Piece)).toBe(2);
});

test('a piece is found among all the sets', () => {
  expect(['hat', 'boot', 'mask'].map((id) => pieceById(id)?.name)).toEqual(['hat Cap', 'boot Cap', 'mask Cap']);
  expect(pieceById('nope')).toBeUndefined();
});

test('a piece may be led to by a side quest named after it', () => {
  quests.value = [{ id: 'q', name: 'The hat Cap hunt', category: 'side_quest', steps: [] }];

  expect(outfitQuest(pieceById('hat') as Piece)?.id).toBe('q');
  expect(outfitQuest(pieceById('mask') as Piece)).toBeUndefined();
});

test('a quest reward names the quest and how far it is, or just the quest before the quests have loaded', () => {
  const reward = { type: 'quest', quest: 'q', text: 'The Hunt' };
  expect(sourceWhere(reward)).toBe('The Hunt');

  quests.value = [{ id: 'q', name: 'The Hunt', category: 'main_quest', steps: [] }];

  expect(sourceWhere(reward)).toBe('outfit.quest');
});

test('a gift says who gives it, and where when they are on the map', () => {
  expect(sourceWhere({ type: 'gift', who: 'Ann', place: 'Town' })).toBe('outfit.gift');
  expect(sourceWhere({ type: 'gift', who: 'Ann', place: '' })).toBe('outfit.giftNoPlace');
});

test('where to get it says the shop, chest, shrine, amiibo or the words the game has', () => {
  expect(sourceWhere({ type: 'shop', who: 'Ann', place: 'Town' })).toBe('outfit.shop');
  expect(sourceWhere({ type: 'shop', who: 'Ann' })).toBe('outfit.shopNoPlace');
  expect(sourceWhere({ type: 'chest', place: 'Cave' })).toBe('outfit.chest');
  expect(sourceWhere({ type: 'shrine', place: 'Hill' })).toBe('outfit.shrine');
  expect(sourceWhere({ type: 'amiibo' })).toBe('outfit.amiibo');
  expect(sourceWhere({ type: 'other', text: 'Win a race' })).toBe('Win a race');
  expect(sourceWhere({ type: 'other' })).toBe('');
});

test('the list counts what is had, the full sets, the best levels and the fairies', () => {
  expect(outfitCounts()).toEqual({ have: 3, all: 3, sets: 2, setsAll: 2, max: 1, upgradable: 2 });
  expect(fairiesRestored()).toBe(2);
});

test("the list shows a set's pieces in the chosen filter that match the search", () => {
  const hiker = SETS[0];
  expect(piecesIn(hiker).map((p) => p.id)).toEqual(['hat', 'boot']);
  omode.value = 'upgrade';
  expect(piecesIn(hiker).map((p) => p.id)).toEqual(['boot']);
  omode.value = 'missing';
  expect(piecesIn(hiker)).toEqual([]);
  omode.value = 'have';
  search.value = 'ann';
  expect(piecesIn(hiker).map((p) => p.id)).toEqual(['hat']);
});

test('the Great Fairies to restore are the ones in the map data', () => {
  data.value = { great_fairies: [{}, {}, {}] } as unknown as MapData;

  expect(greatFairies()).toBe(3);
});
