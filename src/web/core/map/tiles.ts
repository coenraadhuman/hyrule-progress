// The game's own map tiles, cut at setup (maptiles.py): 12 x 10 tiles of 1000 world units (125 map units here), rows
// starting 125 units down (z -5000), at three detail levels: 300 px tiles, 840 px tiles and the game's own 3000 px
// tiles cut into 4 x 4 pieces of 750 px (maptiles.PIECES). One tile grid has a level for each: OpenLayers takes the
// next sharper level as soon as the one shown would be stretched (zDirection -1: 840 px from zoom 1.27, 3000 px from
// 2.75), and keeps the blurrier tiles on screen while the sharper ones load.
import { effect } from '@preact/signals';
import TileLayer from 'ol/layer/Tile.js';
import TileImage from 'ol/source/TileImage.js';
import TileGrid from 'ol/tilegrid/TileGrid.js';
import { getJSON } from '../api.ts';
import { SIZE, type XY } from '../coords.ts';
import { ASSETS, GAME } from '../game.ts';
import { layer } from '../state.ts';
import { makeView, map, PROJ, view } from './view.ts';

interface TilesMeta {
  lods?: string[];
  pieces?: Record<string, number>;
  built?: number;
  version?: number;
}
const TILE_PX: Record<string, number> = { '02': 300, '01': 840, '00': 750 };
const TILE_LEVELS = ['02', '01', '00']; // blurriest first
const OLD_LEVELS = ['02', '01'];
const TILE_UNITS = 125;
const TILE_AREA = [0, -1375, SIZE, -125];
// The 3000 px level is sharp to zoom log2(3000 / 125) = 4.6; without it (tiles from an older version) the map stops at 3
const MAX_ZOOM = { withFinest: 5, without: 3 };
const layers: Record<string, TileLayer> = {};
// How far in the view may zoom: kept here, as a layer's own `maxZoom` hides it past that zoom (counted in
// OpenLayers' levels, from the widest view), which turned the map black zoomed in.
const deepestZoom = (lods: string[]): number => (lods.includes('00') ? MAX_ZOOM.withFinest : MAX_ZOOM.without);
const levelsOf = (meta: TilesMeta | null): string[] => TILE_LEVELS.filter((l) => (meta?.lods ?? OLD_LEVELS).includes(l));

function tileGridOf(lods: string[], meta: TilesMeta | null): TileGrid {
  const span = (lod: string) => TILE_UNITS / (meta?.pieces?.[lod] ?? 1); // map units across one tile (or piece)
  return new TileGrid({ origin: [0, TILE_AREA[3]], extent: TILE_AREA, resolutions: lods.map((l) => span(l) / TILE_PX[l]), tileSizes: lods.map((l) => TILE_PX[l]) });
}
function tileSource(name: string, lods: string[], meta: TilesMeta | null): TileImage {
  // ?v=: a new address after the tiles are drawn again, so the browser doesn't keep showing cached old tiles
  const stamp = meta ? (meta.built ?? meta.version ?? 1) : 1;
  return new TileImage({
    projection: PROJ, tileGrid: tileGridOf(lods, meta), zDirection: -1,
    tileUrlFunction: ([z, x, y]) => `${ASSETS}/tiles/${name}/${lods[z]}/${x}-${y}.webp?v=${stamp}`,
  });
}
function gameTileLayer(name: string, meta: TilesMeta | null): TileLayer {
  return new TileLayer({ source: tileSource(name, levelsOf(meta), meta), preload: 1, visible: false, zIndex: 0 });
}

// Tiles drawn from the player's game files at setup; without them the map stays blank but markers still work.
export async function setupTiles(): Promise<void> {
  const meta = await getJSON<TilesMeta>(`${ASSETS}/tiles/meta.json`).catch(() => null);
  for (const l of GAME.layers) {
    layers[l] = gameTileLayer(l, meta);
    map.addLayer(layers[l]);
  }
  const v = view();
  map.setView(makeView(deepestZoom(levelsOf(meta)), v.getCenter() as XY, v.getResolution()));
}
// only the layer shown (sky, surface, depths)
export const showLayer = () => effect(() => {
  for (const [name, tiles] of Object.entries(layers)) tiles.setVisible(name === layer.value);
});
