import { expect, test } from 'bun:test';
import TileLayer from 'ol/layer/Tile.js';
import { fakeApi } from '../../test/fake-api.ts';
import { setupTiles, showLayer } from './tiles.ts';
import { map, view } from './view.ts';

const WITH_FINEST = { lods: ['02', '01', '00'], pieces: { '00': 4 }, built: 1 };

test('zoomed in as far as the map goes, the tiles still show', async () => {
  fakeApi({ '/assets/fake/tiles/meta.json': [200, WITH_FINEST] });
  await setupTiles();
  showLayer();

  view().setResolution(view().getMinResolution());

  const shown = map.getLayers().getArray().filter((l) => l instanceof TileLayer && l.isVisible(view()));
  expect(shown).toHaveLength(1);
});
