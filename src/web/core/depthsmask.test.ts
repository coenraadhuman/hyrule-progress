import { expect, test } from 'bun:test';
import { balls, litAlpha, MASK, type Root } from './depthsmask.ts';

const root = (x: number, lit: boolean, scales: [number, number] = [1, 1]): Root => ({ x, z: 0, lit, scales });
const off = { x: 0, z: 0, radius: 4, on: false };

test('a lit lightroot lights half the way to its nearest neighbour, times its lit scale', () => {
  const found = balls([root(0, true, [1.5, 1]), root(1000, true), root(3000, true)], []);

  expect(found.map((b) => [b.x, b.reach, b.sign])).toEqual([[0, 750, 1], [1000, 500, 1], [3000, 1000, 1]]);
});

test('an unlit lightroot pushes the light back over three tenths of that way, times its unlit scale', () => {
  const found = balls([root(0, true), root(1000, false, [1, 2])], []);

  expect(found[1]).toEqual({ x: 1000, z: 0, reach: 600, sign: -1 });
});

test('a lightroot with no neighbour within 10 km measures to 10 km', () => {
  expect(balls([root(0, true)], [])[0].reach).toBe(5000);
});

test('an extra spot lights 50 m a unit of its radius once its lightroots are lit, and nothing before', () => {
  const found = balls([], [{ ...off, x: 200, on: true }, off]);

  expect(found).toEqual([{ x: 200, z: 0, reach: 200, sign: 1 }]);
});

const at = (alpha: Uint8ClampedArray, x: number, z: number) => {
  const col = Math.floor((x - MASK.left) / MASK.metres);
  const row = Math.floor((z - MASK.top) / MASK.metres);
  return alpha[row * MASK.width + col];
};

test('the mask is lit within a lone ball and dark beyond it', () => {
  const alpha = litAlpha([{ x: 0, z: 0, reach: 1000, sign: 1 }]);

  expect(alpha.length).toBe(MASK.width * MASK.height);
  expect([at(alpha, 0, 0), at(alpha, 900, 0), at(alpha, 0, -900), at(alpha, 1100, 0), at(alpha, 4000, 3000)]).toEqual([255, 255, 255, 0, 0]);
});

test('two balls close together light the gap between them as one', () => {
  const alpha = litAlpha([{ x: -700, z: 0, reach: 600, sign: 1 }, { x: 700, z: 0, reach: 600, sign: 1 }]);

  expect(at(alpha, 0, 0)).toBe(255);
});

test('an unlit lightroot keeps its own spot dark next to a lit one', () => {
  const alpha = litAlpha([{ x: -500, z: 0, reach: 1000, sign: 1 }, { x: 500, z: 0, reach: 300, sign: -1 }]);

  expect([at(alpha, -500, 0), at(alpha, 500, 0)]).toEqual([255, 0]);
});

test('a ball of no size, from two lightroots on one spot, lights nothing', () => {
  expect(Math.max(...litAlpha([{ x: 0, z: 0, reach: 0, sign: 1 }]))).toBe(0);
});
