// A handle on the page for the scripts that drive it in a headless browser (hyrule_screenshots, hyrule_bench and
// browser checks): window.hyrule. Read and move only; what a player does, they do with clicks.
import { CATS, placesOf } from './cats.ts';
import { distance, fromXY, toXY, type XY } from './coords.ts';
import { GAME } from './game.ts';
import { playerPos } from './live.ts';
import { mine } from './mine.ts';
import { items } from './map/items.ts';
import { closePopup } from './map/popup.ts';
import { spritesReady } from './map/sprites.ts';
import { map, mapEl, pixelOf, view } from './map/view.ts';
import * as state from './state.ts';
import type { Mine, Place } from './types.ts';

const link = (): XY | null => (playerPos.value ? toXY(playerPos.value) : null);
// the nearest not-done one of a category to Link, on a layer (the one shown); with `having`, one with that field
function nearest(key: string, layer = state.layer.value, having: keyof Place | '' = ''): XY | null {
  const cat = CATS.find((c) => c.key === key);
  const from = link();
  if (!cat || !from) return null;
  const done = state.progress.value?.done[key] ?? [];
  const left = placesOf(state.data.value, cat).filter(
    (o, i) => !done[i] && GAME.layerOf(o.position.y) === layer && (!having || o[having]),
  );
  return left.map((o) => toXY(o.position)).sort((a, b) => distance(a, from) - distance(b, from))[0] ?? null;
}
// a spot on the map in the page's pixels (for a mouse click)
function screenXY(xy: number[]): [number, number] {
  const p = pixelOf(xy);
  const r = mapEl.getBoundingClientRect();
  return [p[0] + r.left, p[1] + r.top];
}

export function exposeForTests(): void {
  Object.assign(window, {
    hyrule: {
      map, view, toXY, fromXY, screenXY, link, nearest, closePopup, state, items,
      ready: () => !!(state.data.value && state.progress.value && spritesReady.value),
      target: () => (state.target.value ? toXY(state.target.value) : null),
      setMine: (list: Mine[]) => { mine.value = list; }, // shown, not saved
    },
  });
}
