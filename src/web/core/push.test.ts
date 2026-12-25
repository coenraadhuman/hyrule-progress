import { afterAll, afterEach, beforeAll, beforeEach, expect, test } from 'bun:test';
import { liveOn, setLive } from './live.ts';
import { connectPush, onPushed, pushOpen, watchChanges } from './push.ts';
import { slot, status } from './state.ts';

class FakeSocket {
  static OPEN = 1;
  static last: FakeSocket;
  readyState = 0;
  sent: string[] = [];
  onopen = () => {};
  onmessage = (_e: { data: string }) => {};
  onclose = () => {};
  constructor(readonly url: string) {
    FakeSocket.last = this;
  }
  send(s: string) {
    this.sent.push(s);
  }
  open() {
    this.readyState = FakeSocket.OPEN;
    this.onopen();
  }
}
const realSocket = globalThis.WebSocket;
beforeAll(() => {
  globalThis.WebSocket = FakeSocket as unknown as typeof WebSocket;
});
afterAll(() => {
  globalThis.WebSocket = realSocket;
});
const watchDefaults = () => {
  slot.value = 'latest';
  liveOn.value = true;
};
beforeEach(watchDefaults);
afterEach(watchDefaults);

test('says what it watches as it connects, and whenever that changes', () => {
  slot.value = '2';
  connectPush();
  const ws = FakeSocket.last;
  const stop = watchChanges();

  expect(ws.url).toBe('ws://localhost:8790/ws?slot=2&live=1');
  ws.open();
  liveOn.value = false;
  expect(ws.sent.at(-1)).toBe('{"slot":"2","live":false}');
  stop();
});

test("hands each message to what shows its type, and ignores types it doesn't know", () => {
  const got: unknown[] = [];
  onPushed<{ n: number }>('count', (m) => got.push(m.n));
  connectPush();

  FakeSocket.last.onmessage({ data: '{"type":"count","n":3}' });
  FakeSocket.last.onmessage({ data: '{"type":"other"}' });

  expect(got).toEqual([3]);
});

test('says the app is gone when the socket closes, and tries again', async () => {
  connectPush();
  setLive({ x: 1, y: 1, z: 1 });
  const gone = FakeSocket.last;
  gone.open();

  gone.onclose();

  expect([pushOpen(), status.value.cls]).toEqual([false, 'err']);
  await Bun.sleep(600);
  expect(FakeSocket.last).not.toBe(gone);
});
