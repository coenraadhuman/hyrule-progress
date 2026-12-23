import { expect, test } from 'bun:test';
import { LongPress, later } from './longpress.ts';

const HOLD_MS = 500;
const SLOP_PX = 10;

class Clock {
  private due: { run: () => void; at: number } | null = null;
  private now = 0;
  schedule = (run: () => void, ms: number): (() => void) => {
    this.due = { run, at: this.now + ms };
    return () => { this.due = null; };
  };
  pass(ms: number): void {
    this.now += ms;
    const due = this.due;
    if (due && due.at <= this.now) { this.due = null; due.run(); }
  }
}

function finger(clientX: number, clientY: number, pointerType = 'touch') {
  return { pointerType, clientX, clientY };
}

function pressed() {
  const clock = new Clock();
  const held: number[][] = [];
  const press = new LongPress((x, y) => held.push([x, y]), clock.schedule);
  return { clock, held, press };
}

test('a finger held still opens the menu where it is', () => {
  const { clock, held, press } = pressed();
  press.down(finger(100, 200));
  clock.pass(HOLD_MS);
  expect(held).toEqual([[100, 200]]);
});

test('a finger lifted sooner is a tap', () => {
  const { clock, held, press } = pressed();
  press.down(finger(100, 200));
  clock.pass(HOLD_MS - 1);
  press.up();
  clock.pass(HOLD_MS);
  expect(held).toEqual([]);
});

test('a finger moved further than a wobble drags the map', () => {
  const { clock, held, press } = pressed();
  press.down(finger(100, 200));
  press.move(finger(100 + SLOP_PX + 1, 200));
  clock.pass(HOLD_MS);
  expect(held).toEqual([]);
});

test('a wobbling finger still counts as held', () => {
  const { clock, held, press } = pressed();
  press.down(finger(100, 200));
  press.move(finger(100 + SLOP_PX, 200));
  clock.pass(HOLD_MS);
  expect(held).toEqual([[100, 200]]);
});

test('a second finger is a pinch', () => {
  const { clock, held, press } = pressed();
  press.down(finger(100, 200));
  press.down(finger(300, 200));
  clock.pass(HOLD_MS);
  expect(held).toEqual([]);
});

test('a mouse held down is not a hold: it has its right button for that', () => {
  const { clock, held, press } = pressed();
  press.down(finger(100, 200, 'mouse'));
  clock.pass(HOLD_MS);
  expect(held).toEqual([]);
});

test("the clicks on lifting it (the map's and a pin's) are the hold's, so the menu stays open", () => {
  const { clock, press } = pressed();
  press.down(finger(100, 200));
  clock.pass(HOLD_MS);
  press.up();
  expect([press.wasHeld(), press.wasHeld()]).toEqual([true, true]);
});

test('the click of a tap is a click', () => {
  const { press } = pressed();
  press.down(finger(100, 200));
  press.up();
  expect(press.wasHeld()).toBe(false);
});

test('the touch after a hold is a new one', () => {
  const { clock, press } = pressed();
  press.down(finger(100, 200));
  clock.pass(HOLD_MS);
  press.up();
  press.down(finger(100, 200));
  press.up();
  expect(press.wasHeld()).toBe(false);
});

test("the browser's own long-press menu is the same press, while the finger is down or once it is held", () => {
  const { clock, press } = pressed();
  press.down(finger(100, 200));
  const down = press.touching();
  clock.pass(HOLD_MS);
  expect([down, press.touching()]).toEqual([true, true]);
});

test('after a tap, nothing is being touched', () => {
  const { press } = pressed();
  press.down(finger(100, 200));
  press.up();
  expect(press.touching()).toBe(false);
});

test('the page clock runs what is due, unless it was called off', async () => {
  const ran: string[] = [];
  later(() => ran.push('kept'), 1);
  later(() => ran.push('called off'), 1)();

  await Bun.sleep(5);

  expect(ran).toEqual(['kept']);
});

test('a touch on the menu a hold opened is a tap on it: the hold is over, and no new one starts', () => {
  const { clock, held, press } = pressed();
  press.down(finger(100, 200));
  clock.pass(HOLD_MS);
  press.up();

  press.forget();
  clock.pass(HOLD_MS);

  expect([press.wasHeld(), held.length]).toEqual([false, 1]);
});
