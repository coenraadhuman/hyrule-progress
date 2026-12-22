// The map as uncovered as it is in the save: the game's blueprint wherever the tower that uncovers it isn't opened
// yet, and none of the places there you haven't found. Setup drew the blueprint tiles and a mask of what each tower
// uncovers (maptiles.py, meta.json `reveal`); map/reveal.ts lays the opened towers' masks over the map.
import { signal } from '@preact/signals';
import { CATS, layerOfPlace } from './cats.ts';
import { toXY, type XY } from './coords.ts';
import { GAME } from './game.ts';
import { data, progress, reveal } from './state.ts';
import type { Place } from './types.ts';

// {layer: the towers with a mask of it}, from the tiles' meta.json: none when the tiles are older than the reveal
export const revealable = signal<Record<string, string[]>>({});

// What the opened towers uncover of a layer, as map/reveal.ts laid their masks: alpha per pixel, row by row
export interface Uncovered {
  alpha: Uint8ClampedArray;
  width: number;
  height: number;
  extent: number[]; // the map units the pixels cover: [left, bottom, right, top]
}
export const uncovered = signal<Record<string, Uncovered>>({});
const HALF = 128;

export const revealing = (layer: string): boolean => reveal.value && (revealable.value[layer]?.length ?? 0) > 0;

export function openedTowers(): string[] {
  const cat = CATS.find((c) => c.key === GAME.towers);
  if (!cat) return [];
  const done = progress.value?.done[cat.key] ?? [];
  const towers = (data.value?.[cat.data] ?? []) as Place[];
  return towers.filter((_, i) => done[i]).flatMap((t) => (t.internal_name ? [t.internal_name] : []));
}

const RGBA = 4;
// a mask's white turned into its alpha, which also comes back on its own
export function toAlpha(px: Uint8ClampedArray): Uint8ClampedArray {
  const alpha = new Uint8ClampedArray(px.length / RGBA);
  for (let i = 0; i < alpha.length; i++) {
    const at = i * RGBA;
    alpha[i] = px[at + 3] = px[at];
    px[at] = px[at + 1] = px[at + 2] = 255;
  }
  return alpha;
}

function uncoveredAt(area: Uncovered, [x, y]: XY): boolean {
  const [left, bottom, right, top] = area.extent;
  const col = Math.floor(((x - left) / (right - left)) * area.width);
  const row = Math.floor(((top - y) / (top - bottom)) * area.height);
  const inside = col >= 0 && row >= 0 && col < area.width && row < area.height;
  return inside && area.alpha[row * area.width + col] >= HALF;
}

function blueprintAt(layer: string, xy: XY): boolean {
  if (!revealing(layer)) return false;
  const area = uncovered.value[layer];
  return !area || !uncoveredAt(area, xy);
}

// Where no opened tower has uncovered the map yet (all of a layer while its masks load)
export const inBlueprint = (o: Place): boolean => blueprintAt(layerOfPlace(o), toXY(o.position));

// A line's stretches the towers have uncovered, each one unbroken
export function uncoveredRuns(layer: string, xys: XY[]): XY[][] {
  const runs: XY[][] = [];
  let run: XY[] = [];
  for (const xy of xys) {
    if (!blueprintAt(layer, xy)) run.push(xy);
    else if (run.length) {
      runs.push(run);
      run = [];
    }
  }
  return run.length ? [...runs, run] : runs;
}

// A place the save hasn't found there: the game shows the ones you have
export function beyondTowers(key: string, i: number, o: Place): boolean {
  const p = progress.value;
  return !p?.done[key]?.[i] && !p?.found?.[key]?.[i] && inBlueprint(o);
}
