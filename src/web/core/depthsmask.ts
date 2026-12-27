// The Depths map lit as the game's program does it: metaballs added up, lit past a half (scales from depthsmask.py).
export interface Root {
  x: number;
  z: number;
  lit: boolean;
  scales: [number, number]; // the game's metaball scales: [lit, unlit]
}
export interface Spot {
  x: number;
  z: number;
  radius: number;
  on: boolean; // all its Lightroots are lit
}
export interface Ball {
  x: number;
  z: number;
  reach: number; // metres to where a ball on its own meets the edge
  sign: number; // 1 lights, -1 keeps dark
}

export const MASK = { width: 500, height: 400, left: -5000, top: -4000, metres: 20 };
const FARTHEST = 10000; // metres a Lightroot measures to when no other one is nearer
const LIT_SHARE = 0.5;
const UNLIT_SHARE = 0.3;
const SPOT_METRES = 50; // per unit of a spot's radius
const PEAK = 1.09; // a ball's value at its middle
const EDGE = 0.5;
const FALL = Math.log(PEAK / EDGE); // a ball's value is PEAK * exp(-FALL * distance / reach)
const EDGE_BAND = 0.04; // the value over which the edge fades: about a pixel
const REACH = 3500; // metres beyond which a ball adds nothing, as the game takes balls from 3 tiles of 1000 m around
const REACH_SQUARED = REACH * REACH;

function nearest(roots: Root[], r: Root): number {
  let best = FARTHEST;
  for (const o of roots) if (o !== r) best = Math.min(best, Math.hypot(o.x - r.x, o.z - r.z));
  return best;
}

function rootBall(r: Root, apart: number): Ball {
  const [lit, unlit] = r.scales;
  return { x: r.x, z: r.z, reach: (r.lit ? LIT_SHARE * lit : UNLIT_SHARE * unlit) * apart, sign: r.lit ? 1 : -1 };
}

export function balls(roots: Root[], spots: Spot[]): Ball[] {
  const lit = spots.filter((s) => s.on).map((s) => ({ x: s.x, z: s.z, reach: s.radius * SPOT_METRES, sign: 1 }));
  return [...roots.map((r) => rootBall(r, nearest(roots, r))), ...lit];
}

function pixelsInReach(centre: number, start: number, count: number): [number, number] {
  const from = Math.floor((centre - REACH - start) / MASK.metres);
  return [Math.max(0, from), Math.min(count, Math.ceil((centre + REACH - start) / MASK.metres))];
}

function rowAdder(field: Float32Array, b: Ball): (row: number) => void {
  const [from, to] = pixelsInReach(b.x, MASK.left, MASK.width);
  const [fall, peak] = [-FALL / b.reach, b.sign * PEAK];
  return (row) => {
    const dz = MASK.top + (row + 0.5) * MASK.metres - b.z;
    for (let col = from; col < to; col++) {
      const dx = MASK.left + (col + 0.5) * MASK.metres - b.x;
      const squared = dx * dx + dz * dz; // not Math.hypot: several times slower, and this runs millions of times
      if (squared < REACH_SQUARED) field[row * MASK.width + col] += peak * Math.exp(fall * Math.sqrt(squared));
    }
  };
}

export function litAlpha(found: Ball[]): Uint8ClampedArray {
  const field = new Float32Array(MASK.width * MASK.height);
  for (const b of found) {
    const [from, to] = pixelsInReach(b.z, MASK.top, MASK.height);
    const add = rowAdder(field, b);
    for (let row = from; row < to; row++) add(row);
  }
  const alpha = new Uint8ClampedArray(field.length);
  for (let i = 0; i < field.length; i++) alpha[i] = ((field[i] - EDGE) / EDGE_BAND + 0.5) * 255;
  return alpha;
}
