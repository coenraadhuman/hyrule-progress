// Link's position: live from the running PC port when its control port answers (the app pushes it, push.ts), else
// where the game last saved (PlayerStatus.SavePos). And Play: starting the port with its control port
// (server.Game); the page never says which file.
import { computed, effect, signal } from '@preact/signals';
import { getJSON, post } from './api.ts';
import { REMOTE } from './env.ts';
import { GAME } from './game.ts';
import { t, tMsg } from './i18n.ts';
import { persisted, progress } from './state.ts';
import { toast } from './toast.ts';
import type { Player } from './types.ts';

const GAME_LOAD_MS = 20000; // Starting… until then, or until the game answers
export const liveOn = persisted('live', true);
export const live = signal<Player | null>(null);
export const liveReason = signal('missing'); // live, missing, not_in_world, off
export const follow = signal(false); // the map keeps Link in the middle as he moves
export const playerPos = computed<Player | null>(() => live.value ?? progress.value?.player ?? null);

const moved = (a: Player | null, b: Player | null) =>
  !a || !b ? a !== b : a.x !== b.x || a.y !== b.y || a.z !== b.z || a.heading !== b.heading;
export function setLive(p: Player | null, reason?: string): void {
  if (moved(live.value, p)) live.value = p;
  liveReason.value = p ? 'live' : reason || 'missing';
  document.body.classList.toggle('game-live', !!p && !REMOTE && GAME.teleport); // (shows the Teleport buttons)
  if (p) gameStarting.value = false;
}
interface Pushed extends Partial<Player> {
  live?: boolean;
  reason?: string;
}
export function showLive(r: Pushed): void {
  if (!liveOn.value) return; // (sent before the server heard it was switched off)
  setLive(r.live ? { x: r.x ?? 0, y: r.y ?? 0, z: r.z ?? 0, heading: r.heading } : null, r.reason);
}
// switched off: no position (the app stops asking: push.ts tells it what the page watches)
export const watchLive = () => effect(() => {
  if (GAME.live && !liveOn.value) setLive(null, 'off');
});

// ---------- Play
export const gameInfo = signal<{ exe?: string } | null>(null);
export const gameStarting = signal(false);
export const gameMsg = signal('');
// The chip at the top of the map: ▶ Play, Starting…, Load a save (the game answers, no save loaded) or Live.
export const gameChip = computed(() => {
  if (live.value) return 'live';
  if (liveOn.value && liveReason.value === 'not_in_world') return 'open';
  return gameStarting.value ? 'starting' : 'play';
});

export async function loadGame(): Promise<void> {
  if (REMOTE || !GAME.live) return;
  gameInfo.value = await getJSON<{ exe?: string }>('/api/game').catch(() => null);
}
const failed = (e: unknown) => {
  gameMsg.value = tMsg((e as Error).message);
  toast(gameMsg.value);
};
export async function chooseGame(): Promise<boolean> {
  gameMsg.value = t('setup.browseNote');
  try {
    gameInfo.value = await post('/api/game/choose');
    gameMsg.value = '';
  } catch (e) {
    failed(e);
  }
  return !!gameInfo.value?.exe;
}
// not known yet: pick it once, then start
async function knownGame(): Promise<boolean> {
  if (!gameInfo.value) await loadGame();
  if (gameInfo.value?.exe) return true;
  toast(t('game.pickFirst'));
  return chooseGame();
}
const startingOver = () => {
  gameStarting.value = false;
  gameMsg.value = '';
};
async function startGame(): Promise<void> {
  try {
    gameInfo.value = await post('/api/game/start');
    liveOn.value = true;
    toast(t('game.starting'));
    setTimeout(startingOver, GAME_LOAD_MS);
  } catch (e) {
    gameStarting.value = false;
    failed(e);
  }
}
export async function playGame(): Promise<void> {
  if (!(await knownGame())) return;
  gameStarting.value = true;
  gameMsg.value = t('game.starting');
  await startGame();
}
