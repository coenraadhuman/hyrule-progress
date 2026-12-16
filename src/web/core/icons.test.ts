import { expect, test } from 'bun:test';
import { answerAll as answer } from '../test/fake-api.ts';
import { iconSrc, loadIcons } from './icons.ts';


test("an icon is the game's own when setup took it from the game files, else the app's", async () => {
  answer(200, { icons: ['gem'], built: 7 });
  await loadIcons();

  expect(iconSrc('gem')).toBe('/assets/fake/gameicons/gem.png?v=7');
  expect(iconSrc('camp')).toBe('/icons/camp.svg');
});

test("every icon is the app's when setup took none", async () => {
  answer(404, { error: 'not found' });
  await loadIcons();

  expect(iconSrc('gem')).toBe('/icons/gem.svg');
});
