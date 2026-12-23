import { beforeEach, expect, spyOn, test } from 'bun:test';
import { fireEvent, render, screen } from '@testing-library/preact';
import { commands } from '../commands.ts';
import { data, hideArmor, omode, oopen, openOutfit, outfits, progress, quests, search } from '../state.ts';
import type { OutfitSet } from '../types.ts';
import { OutfitSummary, Outfits } from './Outfits.tsx';

const P: [number, number, number] = [1, 2, 3];
const SETS: OutfitSet[] = [{
  name: 'Hiker',
  pieces: [
    {
      id: 'hat', name: 'Hiker Hat', slot: 'head', effect: 'Warm', icon: true,
      levels: [{ mats: [] }, { mats: [['m1', 'Moss', 2]], rupees: 10 }, { mats: [['m1', 'Moss', 5]] }],
      sources: [
        { type: 'shop', who: 'Ann', points: [P, P], price: 120, rebuy: true, later: true },
        { type: 'shop', who: 'Bo', place: 'Port', currency: 'poe', price: 5 },
      ],
    },
    { id: 'boot', name: 'Hiker Boots', slot: 'legs', bonus: true, levels: [{ mats: [] }], sources: [] },
  ],
}];

beforeEach(() => {
  outfits.value = SETS;
  omode.value = 'all';
  oopen.value = {};
  openOutfit.value = null;
  search.value = '';
  hideArmor.value = false;
  quests.value = [{ id: 'q', name: 'Hiker Hat hunt', category: 'side_quest', steps: [] }];
  progress.value = { slot: 1, mtime: 1, playtime: 1, done: { great_fairy: [1] }, outfits: { hat: [1, 1] }, materials: { m1: 3 } };
});

test('the list says when there is no outfit list', () => {
  outfits.value = null;
  render(<Outfits />);

  expect(screen.getByText(/outfits.noData/)).toBeTruthy();
});

test('the list shows each piece with its stars, status and where it goes', () => {
  render(<Outfits />);

  const hat = screen.getByText('Hiker Hat').closest('.outfit') as HTMLElement;
  expect(hat.classList.contains('have')).toBe(true);
  expect(hat.querySelector('.stars')?.textContent).toBe('★★');
  expect(hat.querySelector('img.oimg')?.getAttribute('src')).toBe('/assets/fake/outfiticons/hat.webp?v=0');
  expect(screen.getByText('oslot.legs · outfit.bonus')).toBeTruthy();
});

test('the list says when nothing is in the filter, or nothing matches the search', () => {
  omode.value = 'missing';
  search.value = 'hat';
  render(<Outfits />);

  expect(screen.getByText('outfits.noneSearch')).toBeTruthy();
});

test('the list keeps which sets are open', () => {
  render(<Outfits />);
  const set = document.querySelector('details.qgroup') as HTMLDetailsElement;

  set.open = false;
  fireEvent(set, new Event('toggle'));

  expect(oopen.value.Hiker).toBe(false);
});

test('a piece, opened, says where to get it, what upgrading takes and the quest named after it', () => {
  render(<Outfits />);
  fireEvent.click(screen.getByText('Hiker Hat'));

  expect(openOutfit.value).toBe('hat');
  expect(screen.getByText('outfit.spots.other · outfit.price · outfit.rebuy · outfit.later')).toBeTruthy();
  expect(screen.getByText('outfit.poes')).toBeTruthy();
  expect(screen.getByText('outfit.quest')).toBeTruthy();
  expect(screen.getByText('Moss 3/5').className).toBe('short');
  expect(document.querySelector('.lv.done')?.textContent).toContain('Moss ×2');
});

test('a piece, opened, shows a source on the map', () => {
  const show = spyOn(commands, 'showOutfitSource');
  render(<Outfits />);

  fireEvent.click(screen.getAllByText('goto.outfit')[0]);

  expect(show).toHaveBeenLastCalledWith('hat', 0);
  expect(openOutfit.value).toBeNull();
});

test('a piece, opened, says when where to get it is not known', () => {
  render(<Outfits />);

  expect(screen.getByText('outfit.unknown')).toBeTruthy();
});

test('the summary counts the pieces had, full sets, best levels and the fairies in the map data', () => {
  data.value = { great_fairies: [{}, {}, {}] };

  render(<OutfitSummary />);

  expect([...document.querySelectorAll('.big b')].map((b) => b.textContent)).toEqual(['1 / 2', '0 / 1', '0 / 1', '1 / 3']);
});

test('the summary is empty without an outfit list', () => {
  outfits.value = null;
  const { container } = render(<OutfitSummary />);

  expect(container.textContent).toBe('');
});

test("a piece only the DLC adds says so, and the base game's say nothing of it", () => {
  outfits.value = [{ name: 'Hiker', pieces: [{ ...SETS[0].pieces[0], dlc: true }, SETS[0].pieces[1]] }];
  oopen.value = { Hiker: true };
  render(<Outfits />);

  const badges = [...document.querySelectorAll('.outfit')].map((p) => p.querySelector('.badge')?.textContent ?? '');
  expect(badges).toEqual(['pop.dlc', '']);
});

test("with armor you don't have hidden, a piece not got yet is a ? with only its slot, and doesn't open", () => {
  hideArmor.value = true;
  render(<Outfits />);
  const secret = document.querySelector('[data-id="boot"]') as HTMLElement;
  fireEvent.click(secret);

  expect([screen.queryByText('Hiker Boots'), secret.textContent, openOutfit.value]).toEqual([null, '?oslot.legs', null]);
});

test("with armor you don't have hidden and none got, the list says armor shows once you have it", () => {
  hideArmor.value = true;
  progress.value = { slot: 1, mtime: 1, playtime: 1, done: {}, outfits: {} };
  render(<Outfits />);

  expect(screen.getByText('outfits.noneHidden')).toBeTruthy();
});
