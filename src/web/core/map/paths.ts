// Lines on the map: a Korok's puzzle (the flowers to follow, a race, the loop a light flies) and a dragon's routes.
import Feature from 'ol/Feature.js';
import LineString from 'ol/geom/LineString.js';
import Point from 'ol/geom/Point.js';
import CircleStyle from 'ol/style/Circle.js';
import Fill from 'ol/style/Fill.js';
import Stroke from 'ol/style/Stroke.js';
import Style from 'ol/style/Style.js';
import type { Cat } from '../game.ts';
import { GAME } from '../game.ts';
import { toXY, type XY } from '../coords.ts';
import { withAlpha } from '../format.ts';
import type { Place, Pos } from '../types.ts';

// a dashed line: colour, width, opacity, dash
export function line(xys: XY[], color: string, width: number, opacity: number, dash: number[]): Feature {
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
const PUZZLE = { loop: '#f3e39a', carried: '#e3c27a', other: '#6fd3c2', width: 2, opacity: 0.8, dash: [4, 4] };

function puzzlePoints(o: Place): Pos[] | null {
  const p = o.path;
  if (!p) return null;
  if (p.flowers) return p.flowers.map((f) => f.position);
  return p.loop ?? (p.start && p.end ? [p.start, p.end] : null);
}
// a dragon's routes in its own colour, and a Korok's puzzle while it's still to do
export function pathsOf(cat: Cat, o: Place, done: boolean): Feature[] {
  const color = GAME.routeColors[o.kind ?? ''] ?? ROUTE.color;
  const out = (o.route ?? []).map((r) => line(r.map(([x, z]) => toXY({ x, z })), color, ROUTE.width, ROUTE.opacity, ROUTE.dash));
  const pts = done ? null : puzzlePoints(o);
  if (!pts) return out;
  const puzzle = o.path?.loop ? PUZZLE.loop : cat.key === 'carry_korok' ? PUZZLE.carried : PUZZLE.other;
  out.push(line(pts.map(toXY), puzzle, PUZZLE.width, PUZZLE.opacity, PUZZLE.dash));
  if (o.path?.flowers) out.push(...pts.map((pt) => flower(toXY(pt))));
  return out;
}
