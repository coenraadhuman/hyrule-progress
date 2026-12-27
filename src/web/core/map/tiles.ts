// The game's own map tiles, cut at setup (maptiles.py): 12 x 10 tiles of 1000 world units (125 map units here), rows
// starting 125 units down (z -5000), at three detail levels: 300 px tiles, 840 px tiles and the game's own 3000 px
// tiles cut into 4 x 4 pieces of 750 px (maptiles.PIECES). One tile grid has a level for each: OpenLayers takes the
// next sharper level as soon as the one shown would be stretched (zDirection -1: 840 px from zoom 1.27, 3000 px from
// 2.75), and keeps the blurrier tiles on screen while the sharper ones load. A layer the towers uncover has the
// blueprint under it, and a lit layer (the Depths) the dark, where they are not uncovered (reveal.ts).
import { computed, effect } from '@preact/signals';
import TileLayer from 'ol/layer/Tile.js';
import TileImage from 'ol/source/TileImage.js';
import TileGrid from 'ol/tilegrid/TileGrid.js';
import { getJSON } from '../api.ts';
import { MAP_AREA, type XY } from '../coords.ts';
import { ASSETS, GAME } from '../game.ts';
import { revealable, revealing, uncovered } from '../reveal.ts';
import { layer } from '../state.ts';
import { maskComposer } from './maskcomposer.ts';
import { clipToLight, clipToTowers } from './reveal.ts';
import { needsTile, type Part } from './tilecover.ts';
import { makeView, map, PROJ, view } from './view.ts';

interface TilesMeta {
  lods?: string[];
  pieces?: Record<string, number>;
  built?: number;
  version?: number;
  reveal?: Record<string, string[]>;
}
const TILE_PX: Record<string, number> = { '02': 300, '01': 840, '00': 750 };
const TILE_LEVELS = ['02', '01', '00']; // blurriest first
const OLD_LEVELS = ['02', '01'];
const TILE_UNITS = 125;
// The 3000 px level is sharp to zoom log2(3000 / 125) = 4.6; without it (tiles from an older version) the map stops at 3
const MAX_ZOOM = { withFinest: 5, without: 3 };
const layers: Record<string, TileLayer> = {};
const blueprints: Record<string, TileLayer> = {};
let stopSkipping: (() => void)[] = [];
let asked = 0;
// How far in the view may zoom: kept here, as a layer's own `maxZoom` hides it past that zoom (counted in
// OpenLayers' levels, from the widest view), which turned the map black zoomed in.
const deepestZoom = (lods: string[]): number => (lods.includes('00') ? MAX_ZOOM.withFinest : MAX_ZOOM.without);
const levelsOf = (meta: TilesMeta | null): string[] => TILE_LEVELS.filter((l) => (meta?.lods ?? OLD_LEVELS).includes(l));

function tileGridOf(lods: string[], meta: TilesMeta | null): TileGrid {
  const span = (lod: string) => TILE_UNITS / (meta?.pieces?.[lod] ?? 1); // map units across one tile (or piece)
  return new TileGrid({ origin: [0, MAP_AREA[3]], extent: MAP_AREA, resolutions: lods.map((l) => span(l) / TILE_PX[l]), tileSizes: lods.map((l) => TILE_PX[l]) });
}
// ?v=: a new address after the tiles are drawn again, so the browser doesn't keep showing cached old tiles
const stampOf = (meta: TilesMeta | null) => (meta ? (meta.built ?? meta.version ?? 1) : 1);
function tileSource(name: string, lods: string[], meta: TilesMeta | null): TileImage {
  const stamp = stampOf(meta);
  return new TileImage({
    projection: PROJ, tileGrid: tileGridOf(lods, meta), zDirection: -1,
    tileUrlFunction: ([z, x, y]) => `${ASSETS}/tiles/${name}/${lods[z]}/${x}-${y}.webp?v=${stamp}`,
  });
}
function gameTileLayer(name: string, meta: TilesMeta | null, className = 'ol-layer'): TileLayer {
  return new TileLayer({ source: tileSource(name, levelsOf(meta), meta), preload: 1, visible: false, zIndex: 0, className });
}
function askOnlyForNeededTiles(tiles: TileLayer, l: string, part: Part): TileLayer {
  const source = tiles.getSource() as TileImage;
  const [url, grid, area] = [source.getTileUrlFunction(), source.getTileGrid() as TileGrid, computed(() => uncovered.value[l])];
  let leftOut = false; // some tile may have been: a new key asks for them all again
  source.setTileUrlFunction((...a) => (needsTile(l, part, grid.getTileCoordExtent(a[0])) ? url(...a) : undefined));
  stopSkipping.push(effect(() => {
    const skips = revealing(l) && !!area.value;
    if (leftOut) source.setTileUrlFunction(source.getTileUrlFunction(), `${++asked}`);
    leftOut = skips;
  }));
  return tiles;
}
// The blueprint, and the uncovered map on its own canvas (the masks would cut the blueprint too on a shared one)
function addRevealed(l: string, meta: TilesMeta | null): TileLayer {
  blueprints[l] = askOnlyForNeededTiles(gameTileLayer(`blueprint/${l}`, meta), l, 'blueprint');
  map.addLayer(blueprints[l]);
  const tiles = askOnlyForNeededTiles(gameTileLayer(l, meta, `ol-layer reveal-${l}`), l, 'map');
  const url = (tower: string) => `${ASSETS}/tiles/reveal/${l}/${tower}.png?v=${stampOf(meta)}`;
  clipToTowers(tiles, { layer: l, area: MAP_AREA, url }, maskComposer());
  return tiles;
}
function addLit(l: string, meta: TilesMeta | null): TileLayer {
  const tiles = askOnlyForNeededTiles(gameTileLayer(l, meta, `ol-layer reveal-${l}`), l, 'map');
  clipToLight(tiles, l, maskComposer());
  return tiles;
}
function addLayer(l: string, meta: TilesMeta | null): void {
  const add = revealable.value[l] ? addRevealed : l === GAME.lit?.layer ? addLit : gameTileLayer;
  layers[l] = add(l, meta);
  map.addLayer(layers[l]);
}

// Tiles drawn from the player's game files at setup; without them the map stays blank but markers still work.
export async function setupTiles(): Promise<void> {
  const meta = await getJSON<TilesMeta>(`${ASSETS}/tiles/meta.json`).catch(() => null);
  for (const old of [...Object.values(layers), ...Object.values(blueprints)]) map.removeLayer(old);
  for (const stop of stopSkipping) stop();
  stopSkipping = [];
  revealable.value = meta?.reveal ?? {};
  for (const l of GAME.layers) addLayer(l, meta);
  const v = view();
  map.setView(makeView(deepestZoom(levelsOf(meta)), v.getCenter() as XY, v.getResolution()));
}
// only the layer shown (sky, surface, depths), with its blueprint while the reveal is on
export const showLayer = () => effect(() => {
  for (const [name, tiles] of Object.entries(layers)) tiles.setVisible(name === layer.value);
  for (const [name, tiles] of Object.entries(blueprints)) tiles.setVisible(name === layer.value && revealing(name));
});
