import { expect, test } from 'bun:test';
import { answerAll as answer } from '../test/fake-api.ts';
import { loadPictures, pictureOf } from './pictures.ts';

const at = { x: 0, y: 0, z: 0 };

test("a marker's picture is its chest's contents', else its own kind's, as setup took them", async () => {
  answer(200, { pictures: { Enemy_Ogre_AllDay: 'Enemy_Ogre', Item_Apple: 'Item_Apple' }, built: 7 });
  await loadPictures();

  expect(pictureOf({ position: at, actor: 'Box_Small', drop: 'Item_Apple' })).toBe('/assets/fake/pictures/Item_Apple.webp?v=7');
  expect(pictureOf({ position: at, actor: 'Enemy_Ogre_AllDay' })).toBe('/assets/fake/pictures/Enemy_Ogre.webp?v=7');
  expect(pictureOf({ position: at, actor: 'Box_Small', drop: 'Item_Pear' })).toBeNull();
  expect(pictureOf({ position: at })).toBeNull();
});

test('no marker has a picture when setup took none (an older setup)', async () => {
  answer(404, { error: 'not found' });
  await loadPictures();

  expect(pictureOf({ position: at, actor: 'Enemy_Ogre_AllDay' })).toBeNull();
});
