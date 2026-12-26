// A popup kept clear of the buttons over the map (the Play / Link pill...): OpenLayers' auto-pan knows nothing of them.
const MARGIN = 12;

export interface Box { left: number; top: number; right: number; bottom: number }

const across = (a: Box, b: Box): boolean => a.left < b.right && b.left < a.right;

function shiftInto([low, high]: number[], [from, to]: number[]): number {
  if (low < from) return from - low;
  return high > to ? Math.max(to - high, from - low) : 0;
}

function roomFor(popup: Box, map: Box, buttons: Box[]): [number, number] {
  const middle = (map.top + map.bottom) / 2;
  const over = buttons.filter((b) => across(b, popup));
  const top = Math.max(map.top, ...over.filter((b) => b.bottom <= middle).map((b) => b.bottom));
  const bottom = Math.min(map.bottom, ...over.filter((b) => b.top > middle).map((b) => b.top));
  return [top + MARGIN, bottom - MARGIN];
}

/** the map moved this far on the screen, [right, down], shows the popup */
export function panToShow(popup: Box, map: Box, buttons: Box[]): [number, number] {
  const dx = shiftInto([popup.left, popup.right], [map.left + MARGIN, map.right - MARGIN]);
  const moved = { ...popup, left: popup.left + dx, right: popup.right + dx };
  return [dx, shiftInto([popup.top, popup.bottom], roomFor(moved, map, buttons))];
}

const middleIfOut = (v: number, [from, to]: number[]): number => (v < from || v > to ? (from + to) / 2 - v : 0);

export function panToSpot([x, y]: number[], map: Box, buttons: Box[]): [number, number] {
  const [top, bottom] = roomFor({ left: x, right: x, top: y, bottom: y }, map, buttons);
  return [middleIfOut(x, [map.left + MARGIN, map.right - MARGIN]), middleIfOut(y, [top, bottom])];
}
