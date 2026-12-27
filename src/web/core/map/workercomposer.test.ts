import { expect, test } from 'bun:test';
import { type Asked, type MaskComposer, type Port, WorkerComposer } from './workercomposer.ts';
import type { Laid } from './maskpaint.ts';

const laidOf = (width: number): Laid => ({ image: null, width, height: 1, alpha: new Uint8ClampedArray(width) });

class FakeWorker implements Port {
  asked: Asked[] = [];
  private on: Record<string, (e: { data?: unknown }) => void> = {};
  postMessage(message: Asked): void {
    this.asked.push(message);
  }
  addEventListener(type: 'message' | 'error', listener: (e: { data?: unknown }) => void): void {
    this.on[type] = listener;
  }
  answer(ask: number, laid: Laid): void {
    this.on.message({ data: { ask, ...laid } });
  }
  fail(): void {
    this.on.error({});
  }
}

const onPage = (asked: string[][]): MaskComposer => ({
  lay: async (urls) => {
    asked.push(urls);
    return laidOf(urls.length);
  },
  light: async (balls) => laidOf(balls.length * 10),
});
const BALL = { x: 0, z: 0, reach: 500, sign: 1 };

test('the worker lays the masks, and each answer goes to the ask it is for', async () => {
  const worker = new FakeWorker();
  const masks = new WorkerComposer(worker, onPage([]));

  const first = masks.lay(['a']);
  const second = masks.lay(['a', 'b']);
  worker.answer(worker.asked[1].ask, laidOf(2));
  worker.answer(worker.asked[0].ask, laidOf(1));

  expect([(await first).width, (await second).width]).toEqual([1, 2]);
  expect(worker.asked.map((a) => 'urls' in a && a.urls)).toEqual([['a'], ['a', 'b']]);
});

test("if the worker can't run, the page lays the masks it was asked for, and all after", async () => {
  const worker = new FakeWorker();
  const asked: string[][] = [];
  const masks = new WorkerComposer(worker, onPage(asked));

  const waiting = masks.lay(['a']);
  worker.fail();
  const after = await masks.lay(['a', 'b']);

  expect([(await waiting).width, after.width]).toEqual([1, 2]);
  expect([asked, worker.asked.length]).toEqual([[['a'], ['a', 'b']], 1]);
});

test('the worker lights the Depths from the balls it is sent', async () => {
  const worker = new FakeWorker();
  const masks = new WorkerComposer(worker, onPage([]));

  const lit = masks.light([BALL]);
  worker.answer(worker.asked[0].ask, laidOf(7));

  expect([(await lit).width, worker.asked[0]]).toEqual([7, { ask: 1, balls: [BALL] }]);
});

test("if the worker can't run, the page lights the Depths", async () => {
  const worker = new FakeWorker();
  const masks = new WorkerComposer(worker, onPage([]));

  const waiting = masks.light([BALL]);
  worker.fail();

  expect([(await waiting).width, (await masks.light([BALL, BALL])).width]).toEqual([10, 20]);
});
