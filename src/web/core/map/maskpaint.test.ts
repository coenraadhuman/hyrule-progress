import { expect, test } from 'bun:test';
import { litAlpha, MASK } from '../depthsmask.ts';
import { MaskPainter } from './maskpaint.ts';

const WIDTH = 2;
const HEIGHT = 1;
const mask = { width: WIDTH, height: HEIGHT } as ImageBitmap;
const LAID = [200, 200, 200, 255, 0, 0, 0, 255]; // a pixel the masks let through, and one they don't

interface Seen {
  loads: string[];
  drawn: number;
  canvases: number;
  put: number[];
}

function madeUpCanvas(seen: Seen, paints: boolean) {
  seen.canvases++;
  const canvas = { width: WIDTH, height: HEIGHT, getContext: () => (paints ? ctx : null) };
  const ctx = {
    canvas,
    drawImage: () => seen.drawn++,
    getImageData: () => ({ data: new Uint8ClampedArray(LAID) }),
    createImageData: (width: number, height: number) => ({ data: new Uint8ClampedArray(width * height * 4) }),
    putImageData: ({ data }: { data: Uint8ClampedArray }) => (seen.put = seen.put.concat(Array.from(data))),
  };
  return canvas as unknown as OffscreenCanvas;
}

function painter(masks: Record<string, ImageBitmap>, paints = true): [MaskPainter, Seen] {
  const seen: Seen = { loads: [], drawn: 0, canvases: 0, put: [] };
  const load = async (url: string) => {
    seen.loads.push(url);
    return masks[url] ?? null;
  };
  return [new MaskPainter(() => madeUpCanvas(seen, paints), load), seen];
}

test('the masks are laid together, and what they let through comes back one value a pixel', async () => {
  const [masks, seen] = painter({ a: mask, b: mask });

  const laid = await masks.lay(['a', 'b']);

  expect([laid.width, laid.height, seen.drawn]).toEqual([WIDTH, HEIGHT, 2]);
  expect([...(laid.alpha ?? [])]).toEqual([200, 0]);
  expect(laid.image).not.toBeNull();
});

test("the laid masks' white becomes what they let through: their alpha", async () => {
  const [masks, seen] = painter({ a: mask });

  await masks.lay(['a']);

  expect(seen.put).toEqual([255, 255, 255, 200, 255, 255, 255, 0]);
});

test('each mask is loaded once, and one that will not load is left out', async () => {
  const [masks, seen] = painter({ a: mask });

  await masks.lay(['a', 'gone']);
  await masks.lay(['a', 'gone']);

  expect([seen.loads, seen.drawn]).toEqual([['a', 'gone'], 2]);
});

test('with no mask, nothing is uncovered', async () => {
  const [masks, seen] = painter({});

  const laid = await masks.lay(['gone']);

  expect([laid.image, laid.width, laid.height, [...(laid.alpha ?? [])], seen.canvases]).toEqual([null, 1, 1, [0], 0]);
});

test('a browser that cannot paint them shows the blueprint and uncovers nothing', async () => {
  const [masks] = painter({ a: mask }, false);

  const laid = await masks.lay(['a']);

  expect([laid.image, laid.alpha]).toEqual([null, undefined]);
});

const BALL = { x: 0, z: 0, reach: 500, sign: 1 };
const pixelAt = (x: number) => (MASK.height / 2) * MASK.width + (x - MASK.left) / MASK.metres;

test('the light is painted white, as see-through as the Lightroots leave it dark', async () => {
  const [masks, seen] = painter({});

  const laid = await masks.light([BALL]);

  const [lit, dark] = [pixelAt(0), pixelAt(2000)];
  expect([laid.width, laid.height, [...(laid.alpha ?? [])]]).toEqual([MASK.width, MASK.height, [...litAlpha([BALL])]]);
  expect([seen.put.slice(lit * 4, lit * 4 + 4), seen.put[dark * 4 + 3]]).toEqual([[255, 255, 255, 255], 0]);
});

test('a browser that cannot paint the light still keeps the places in the dark off the map', async () => {
  const [masks] = painter({}, false);

  const laid = await masks.light([BALL]);

  expect([laid.image, laid.alpha?.[pixelAt(0)]]).toEqual([null, 255]);
});
