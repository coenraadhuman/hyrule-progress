import { expect, test } from 'bun:test';
import TileLayer from 'ol/layer/Tile.js';
import type TileImage from 'ol/source/TileImage.js';
import { fakeApi } from '../../test/fake-api.ts';
import { revealable } from '../reveal.ts';
import { layer, reveal } from '../state.ts';
import { setupTiles, showLayer } from './tiles.ts';
import { map, PROJ, view } from './view.ts';

const WITH_FINEST = { lods: ['02', '01', '00'], pieces: { '00': 4 }, built: 1 };

test('zoomed in as far as the map goes, the tiles still show', async () => {
  fakeApi({ '/assets/fake/tiles/meta.json': [200, WITH_FINEST] });
  await setupTiles();
  showLayer();

  view().setResolution(view().getMinResolution());

  const shown = map.getLayers().getArray().filter((l) => l instanceof TileLayer && l.isVisible(view()));
  expect(shown).toHaveLength(1);
});

const shownLayers = () => map.getLayers().getArray().filter((l) => l instanceof TileLayer && l.getVisible());

const REVEALED = { ...WITH_FINEST, reveal: { surface: ['Tower01'] } };
const url = (l: unknown) => ((l as TileLayer).getSource() as TileImage).getTileUrlFunction()([0, 0, 0], 1, PROJ);
async function revealedMap(on: boolean): Promise<string[]> {
  fakeApi({ '/assets/fake/tiles/meta.json': [200, REVEALED] });
  layer.value = 'surface';
  reveal.value = on;
  await setupTiles();
  showLayer();
  return shownLayers().map((l) => url(l)?.split('?')[0] ?? '');
}

test('with the towers drawn at setup, the blueprint lies under the map the towers uncover', async () => {
  const shown = await revealedMap(true);

  expect(revealable.value).toEqual({ surface: ['Tower01'] });
  expect(shown).toEqual(['/assets/fake/tiles/blueprint/surface/02/0-0.webp', '/assets/fake/tiles/surface/02/0-0.webp']);
});

test('with the reveal off, the whole map shows and no blueprint', async () => {
  expect(await revealedMap(false)).toEqual(['/assets/fake/tiles/surface/02/0-0.webp']);
});

test('the lit layer has no blueprint under it, and its own canvas for the light to cut', async () => {
  fakeApi({ '/assets/fake/tiles/meta.json': [200, REVEALED] });
  layer.value = 'below';
  reveal.value = true;
  await setupTiles();
  showLayer();

  const shown = shownLayers();
  expect(shown.map((l) => url(l)?.split('?')[0])).toEqual(['/assets/fake/tiles/below/02/0-0.webp']);
  expect(shown[0].getClassName()).toBe('ol-layer reveal-below');
});
