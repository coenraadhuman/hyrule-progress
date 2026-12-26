// The map as uncovered in the save: blueprint where no opened tower uncovers it (maptiles.py), dark where no lit place
// lights it (the Depths, lit_spots), and none of the places there you haven't found; map/reveal.ts lays the masks.
import { signal } from '@preact/signals';
import { CATS, layerOfPlace } from './cats.ts';
import { toXY, type XY } from './coords.ts';
import { type Ball, balls } from './depthsmask.ts';
import { GAME } from './game.ts';
import { data, progress, reveal } from './state.ts';
import type { Place, Pos } from './types.ts';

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

interface LitPlace extends Place {
  metaball?: [number, number];
}
interface LitSpot {
  position: Pos;
  radius: number;
  lightroots: string[]; // the places that light it, all of them
}
const NO_SCALE: [number, number] = [1, 1];
const litSpots = () => data.value?.lit_spots as LitSpot[] | undefined;
const builtWithLight = () => litSpots() !== undefined;
const lightsUp = (layer: string): boolean => layer === GAME.lit?.layer && builtWithLight();

export const revealing = (layer: string): boolean =>
  reveal.value && ((revealable.value[layer]?.length ?? 0) > 0 || lightsUp(layer));

function lightingPlaces(): { roots: LitPlace[]; done: (boolean | number)[] } {
  const cat = CATS.find((c) => c.key === GAME.lit?.cat);
  if (!cat) return { roots: [], done: [] };
  return { roots: (data.value?.[cat.data] ?? []) as LitPlace[], done: progress.value?.done[cat.key] ?? [] };
}

export function lightBalls(): Ball[] {
  const { roots, done } = lightingPlaces();
  const lit = new Set(roots.filter((_, i) => done[i]).map((r) => r.internal_name));
  const root = (r: LitPlace, i: number) => ({ x: r.position.x, z: r.position.z, lit: !!done[i], scales: r.metaball ?? NO_SCALE });
  const spot = (s: LitSpot) => ({ x: s.position.x, z: s.position.z, radius: s.radius, on: s.lightroots.every((n) => lit.has(n)) });
  return balls(roots.map(root), (litSpots() ?? []).map(spot));
}

export function lightKey(): string {
  const { roots, done } = lightingPlaces();
  return `${roots.length}:${roots.map((_, i) => (done[i] ? 1 : 0)).join('')}`;
}

export function openedTowers(): string[] {
  const cat = CATS.find((c) => c.key === GAME.towers);
  if (!cat) return [];
  const done = progress.value?.done[cat.key] ?? [];
  const towers = (data.value?.[cat.data] ?? []) as Place[];
  return towers.filter((_, i) => done[i]).flatMap((t) => (t.internal_name ? [t.internal_name] : []));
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
