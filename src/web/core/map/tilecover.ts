import { revealing, type Uncovered, uncovered } from '../reveal.ts';

type Cover = 'hidden' | 'shown' | 'mixed';
export type Part = 'map' | 'blueprint';
type Range = [number, number];

const [NONE, ALL] = [0, 255];
const MARGIN = 1; // the masks are drawn smoothed, so a pixel either side reaches into the tile
const UNWANTED: Record<Part, Cover> = { map: 'hidden', blueprint: 'shown' };

const rangeOf = (from: number, to: number, size: number): Range =>
  [Math.max(Math.floor(from * size) - MARGIN, 0), Math.min(Math.ceil(to * size) + MARGIN, size)];

function pixelsOf(area: Uncovered, [left, bottom, right, top]: number[]): [Range, Range] {
  const [aLeft, aBottom, aRight, aTop] = area.extent;
  const across = (x: number) => (x - aLeft) / (aRight - aLeft);
  const down = (y: number) => (aTop - y) / (aTop - aBottom);
  return [rangeOf(across(left), across(right), area.width), rangeOf(down(top), down(bottom), area.height)];
}

function alphaRange(area: Uncovered, [[firstCol, lastCol], rows]: [Range, Range]): Range {
  let [low, high] = [ALL, NONE];
  for (let row = rows[0]; row < rows[1] && (low === ALL || high === NONE); row++) {
    for (let at = row * area.width + firstCol; at < row * area.width + lastCol; at++) {
      [low, high] = [Math.min(low, area.alpha[at]), Math.max(high, area.alpha[at])];
    }
  }
  return [low, high];
}

function coverOf(area: Uncovered, extent: number[]): Cover {
  const [low, high] = alphaRange(area, pixelsOf(area, extent));
  return high === NONE ? 'hidden' : low === ALL ? 'shown' : 'mixed';
}

export function needsTile(layer: string, part: Part, extent: number[]): boolean {
  if (!revealing(layer)) return true;
  const area = uncovered.value[layer];
  return !area || coverOf(area, extent) !== UNWANTED[part];
}
