import { expect, test } from 'bun:test';
import { render, screen } from '@testing-library/preact';
import { GAME } from '../game.ts';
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
