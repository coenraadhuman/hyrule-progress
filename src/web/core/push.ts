// What the page shows is pushed over one WebSocket (/ws, core/api/push.py) as it changes: the save slots, the
// progress in the chosen slot, Link's live position and the setup job. The page says what it watches: in the address
// as it connects, then in a message whenever that changes. Gone (the app closed or restarting): try again, slower.
import { computed, effect } from '@preact/signals';
import { GAME } from './game.ts';
import { t } from './i18n.ts';
import { liveOn, setLive } from './live.ts';
import { slot, status } from './state.ts';

const RECONNECT_MS = [500, 1000, 2000, 4000];
type Message = Record<string, unknown> & { type: string };
const handlers: Record<string, (m: never) => void> = {};
// what to do with each type of message (main.tsx, settings/)
export const onPushed = <M>(type: string, show: (m: M) => void): void => {
  handlers[type] = show as (m: never) => void;
};

const watching = computed(() => ({ slot: slot.value, live: liveOn.value && GAME.live }));
let socket: WebSocket | null = null;
let tries = 0;
export const pushOpen = (): boolean => socket !== null;

function closed(): void {
  socket = null;
  status.value = { text: t('status.notRunning'), cls: 'err' };
  if (GAME.live && liveOn.value) setLive(null, 'missing');
  setTimeout(connectPush, RECONNECT_MS[Math.min(tries++, RECONNECT_MS.length - 1)]);
}
const address = (w: typeof watching.value): string => {
  const query = new URLSearchParams({ slot: w.slot, live: w.live ? '1' : '0' });
  return `${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws?${query}`;
};
function received(e: MessageEvent): void {
  const m = JSON.parse(e.data) as Message;
  handlers[m.type]?.(m as never);
}
export function connectPush(): void {
  const ws = new WebSocket(address(watching.value));
  socket = ws;
  ws.onopen = () => {
    tries = 0;
  };
  ws.onmessage = received;
  ws.onclose = closed;
}
// a new slot chosen, live switched: the app sends that from now on (the progress comes at once)
export const watchChanges = () => effect(() => {
  const w = JSON.stringify(watching.value);
  if (socket?.readyState === WebSocket.OPEN) socket.send(w);
});
