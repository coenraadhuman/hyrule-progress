// Markers that sit on top of each other (a chest on a Korok's rock, a side quest next to a shrine) can't all be
// clicked. So a click looks for every marker drawn near the clicked one (stack.ts). Every marker is an Item.
import type { VNode } from 'preact';
import type Overlay from 'ol/Overlay.js';
import type ImageStyle from 'ol/style/Image.js';
import { distance, fromXY, type XY } from '../coords.ts';
import type { Pos, Spot } from '../types.ts';
import { iconScale, pixelOf } from './view.ts';

// what a stacked-marker list and a popup show of it
export interface Stackable {
  icon: VNode;
  name: string;
  st: '' | 'yes' | 'found' | 'no'; // its status dot
  body: () => VNode; // its details
  pop?: () => VNode; // its own popup, instead of the name and details
  image?: string | null; // its picture, on the left of its popup or row (a boss's, a chest's contents')
  kind?: string; // what it is (Treasure chest)
  note?: string; // what sets it apart from others of its kind (Bomb Arrow x5)
  at: Spot; // where it is in the game
  start?: Pos; // where its puzzle starts (a Korok race or flower trail)
}
export interface Item {
  xy: XY;
  size: number; // px across at scale 1
  st?: Stackable;
  picture?: (px: number) => ImageStyle; // drawn on a canvas: the collectibles and your own markers
  el?: HTMLElement; // an HTML marker (quest steps, outfit sources): takes its own clicks
  ov?: Overlay;
  z?: number; // its stacking order, for an HTML one
  tip?: string; // shown under the mouse
  mine?: boolean;
  cell?: string; // its picture in the sprite sheet (sprites.ts)
}
export const items = { markers: [] as Item[], mine: [] as Item[], quests: [] as Item[], outfits: [] as Item[] };
export const stackLists = (): Item[][] => [items.markers, items.quests, items.outfits, items.mine];

export function stackable(it: Item, st: Omit<Stackable, 'at'> & { at?: Stackable['at'] }): Item {
  const g = fromXY(it.xy);
  it.st = { ...st, at: st.at ?? { x: g.x, y: null, z: g.z } };
  return it;
}
export const itemRadius = (it: Item): number => (it.el ? it.size / 2 : (it.size * iconScale()) / 2);
// The drawn marker on top at a pixel: your own markers over the collectibles, and of those the last drawn (the
// furthest south). (The HTML ones take their own clicks.)
export function itemAt(px: number[]): Item | null {
  for (const list of [items.mine, items.markers]) {
    for (let i = list.length - 1; i >= 0; i--) if (distance(pixelOf(list[i].xy), px) <= itemRadius(list[i])) return list[i];
  }
  return null;
}
