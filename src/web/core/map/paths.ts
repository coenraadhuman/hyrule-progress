// Lines on the map: a Korok's puzzle (the flowers to follow, a race, the loop a light flies) and a dragon's routes.
import Feature from 'ol/Feature.js';
import LineString from 'ol/geom/LineString.js';
import Point from 'ol/geom/Point.js';
import CircleStyle from 'ol/style/Circle.js';
import Fill from 'ol/style/Fill.js';
import Stroke from 'ol/style/Stroke.js';
import Style from 'ol/style/Style.js';
import { type Cat, GAME } from '../game.ts';
import { toXY, type XY } from '../coords.ts';
import { withAlpha } from '../format.ts';
import type { Place, Pos } from '../types.ts';

// how a dashed line looks: colour, width, opacity, dash
interface LineLook {
  color: string;
  width: number;
  opacity: number;
  dash: number[];
}
export function line(xys: XY[], { color, width, opacity, dash }: LineLook): Feature {
  const f = new Feature(new LineString(xys));
  f.setStyle(new Style({ stroke: new Stroke({ color: withAlpha(color, opacity), width, lineDash: dash }) }));
  return f;
}
// a dot on a Korok's flower trail
const FLOWER = new Style({ image: new CircleStyle({ radius: 2.5, fill: new Fill({ color: '#f5a3d0' }) }) });
function flower(xy: XY): Feature {
  const f = new Feature(new Point(xy));
  f.setStyle(FLOWER);
  return f;
}
const ROUTE = { color: '#9fd3b4', width: 2, opacity: 0.7, dash: [6, 6] };
const PUZZLE = { width: 2, opacity: 0.8, dash: [4, 4] };
const PUZZLE_COLOR = { loop: '#f3e39a', carried: '#e3c27a', other: '#6fd3c2' };

function puzzlePoints(o: Place): Pos[] | null {
  const p = o.path;
  if (!p) return null;
  if (p.flowers) return p.flowers.map((f) => f.position);
  return p.loop ?? (p.start && p.end ? [p.start, p.end] : null);
}
function routeLines(o: Place): Feature[] {
  const look = { ...ROUTE, color: GAME.routeColors[o.kind ?? ''] ?? ROUTE.color };
  return (o.route ?? []).map((r) => line(r.map(([x, z]) => toXY({ x, z })), look));
}
const puzzleColor = (cat: Cat, o: Place) => (o.path?.loop ? PUZZLE_COLOR.loop : cat.key === 'carry_korok' ? PUZZLE_COLOR.carried : PUZZLE_COLOR.other);
function puzzleLines(cat: Cat, o: Place): Feature[] {
  const pts = puzzlePoints(o);
  if (!pts) return [];
  const trail = line(pts.map(toXY), { ...PUZZLE, color: puzzleColor(cat, o) });
  return o.path?.flowers ? [trail, ...pts.map((pt) => flower(toXY(pt)))] : [trail];
}
// a dragon's routes in its own colour, and a Korok's puzzle while it's still to do
export const pathsOf = (cat: Cat, o: Place, done: boolean): Feature[] => [...routeLines(o), ...(done ? [] : puzzleLines(cat, o))];
