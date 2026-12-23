import { expect, test } from 'bun:test';
import { render, screen } from '@testing-library/preact';
import { GAME } from '../game.ts';
import { hideHints, hideLoot } from '../state.ts';
import { PlaceDetails } from './PlaceDetails.tsx';

const GEM = GAME.cats[0];
const AT = { x: 1, y: 2, z: 3 };

test('a place only the DLC adds says so', () => {
  render(<PlaceDetails cat={GEM} o={{ position: AT, dlc: true }} done={false} found={false} />);

  expect(screen.getByText('pop.dlc')).toBeTruthy();
});

test("the base game's places say nothing of the DLC", () => {
  render(<PlaceDetails cat={GEM} o={{ position: AT }} done={false} found={false} />);

  expect(screen.queryByText('pop.dlc')).toBeNull();
});

const CHEST = { position: AT, hint: 'camp' };
const DRAGON = { position: AT, drops: [] };
function hintsShown(): boolean[] {
  render(<><PlaceDetails cat={GEM} o={CHEST} done={false} found={false} /><PlaceDetails cat={GEM} o={DRAGON} done={false} found={false} /></>);
  return [!!screen.queryByText('hint.chest.camp'), !!screen.queryByText('hint.dragon')];
}

test('a chest says how to get at it, and a dragon gives its tip', () => {
  hideHints.value = false;

  expect(hintsShown()).toEqual([true, true]);
});

test('with hints hidden, neither does', () => {
  hideHints.value = true;

  expect(hintsShown()).toEqual([false, false]);
  hideHints.value = false;
});

const LOOT = { position: AT, drop: 'Gem_01', display_name: 'Ruby' };
const HINOX = { position: AT, necklace: ['Topaz'] };
const DRAKE = { position: AT, drops: ['Scale'] };
function lootShown(done: boolean): boolean[] {
  render(<>{[LOOT, HINOX, DRAKE].map((o, i) => <PlaceDetails key={i} cat={GEM} o={o} done={done} found={false} />)}</>);
  return ['pop.contains', 'pop.necklace', 'pop.dragonDrops'].map((k) => !!screen.queryByText(k));
}

test("a chest says what it holds, a Hinox what its necklace carries, a dragon what it drops", () => {
  hideLoot.value = false;

  expect(lootShown(false)).toEqual([true, true, true]);
});

test('with loot hidden, none of them says, until opened or beaten', () => {
  hideLoot.value = true;

  expect([lootShown(false), lootShown(true)]).toEqual([[false, false, false], [true, true, true]]);
  hideLoot.value = false;
});
