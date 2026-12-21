// The mini map (https://github.com/phatnguyen-v1/botw-progress/issues/5, app window only): the window shrinks to a
// corner of the screen and stays on top of the game (appwindow.AppWindow.set_view), showing only the map following
// Link and the zoom buttons. Back to the full window with the button at the top right, or Esc. The browser (and the packaged
// Linux build, which always uses it) has no window to shrink: no button there.
import { effect } from '@preact/signals';
import { getJSON, post } from '../api.ts';
import { resOf, toXY } from '../coords.ts';
import { GAME } from '../game.ts';
import { tMsg } from '../i18n.ts';
import { sharePop } from '../lan.ts';
import { follow, live, playerPos } from '../live.ts';
import { layer, mini, panelOpen } from '../state.ts';
import { toast } from '../toast.ts';
import { getZoom, map, onDragEnd, onDragStart, view } from './view.ts';
import { closePopup } from './popup.ts';

const REFOLLOW_MS = 5000; // dragged away: back on Link after this long (or at the next save)
const RESIZED_MS = 200;
const MINI_ZOOM = 1;
let busy = false;
let timer: ReturnType<typeof setTimeout> | undefined;
let dragged = 0;
let at = '';

function showMini(on: boolean) {
  mini.value = on;
  if (!on) return;
  panelOpen.value = false;
  sharePop.value = false;
}
// Centre on Link (live, or where the game last saved), on his layer, and while the game is live keep following him.
function miniFollow(): void {
  const p = playerPos.value;
  if (!mini.value || !p) return;
  at = `${p.x},${p.y},${p.z}`;
  layer.value = GAME.layerOf(p.y);
  view().setCenter(toXY(p));
  view().setResolution(resOf(Math.max(getZoom(), MINI_ZOOM)));
  if (live.value) follow.value = true;
}
// asks the app for the new window size: refused, the page goes back as it was
async function askWindow(on: boolean): Promise<void> {
  try {
    await post('/api/window', { mode: on ? 'mini' : 'normal' });
  } catch (e) {
    showMini(!on);
    toast(tMsg((e as Error).message));
  } finally {
    busy = false;
  }
}
function fillAndFollow(): void {
  map.updateSize();
  miniFollow();
}
export async function setMini(on: boolean): Promise<void> {
  if (busy || mini.value === on) return;
  busy = true;
  clearTimeout(timer);
  closePopup();
  showMini(on);
  await askWindow(on);
  // the window has its new size now: let the map fill it, then go to Link
  setTimeout(fillAndFollow, RESIZED_MS);
}
// Link has moved (a new save) while the game isn't live: follow him, unless the map was just dragged.
function track(): void {
  const p = playerPos.value;
  if (!mini.value || live.peek() || !p || `${p.x},${p.y},${p.z}` === at) return;
  const wait = dragged + REFOLLOW_MS - Date.now();
  clearTimeout(timer);
  if (wait > 0) timer = setTimeout(track, wait);
  else miniFollow();
}
// dragged away while live: back on Link after a while, unless already following him again
function refollowLater(): void {
  dragged = Date.now();
  clearTimeout(timer);
  if (mini.value && live.value) timer = setTimeout(() => { if (mini.value && live.value && !follow.value) miniFollow(); }, REFOLLOW_MS);
}
export function watchMini(): void {
  effect(track);
  effect(() => {
    if (live.value && mini.peek()) miniFollow(); // the game came up while the mini map is open
  });
  onDragStart.push(() => { dragged = Date.now(); });
  onDragEnd.push(refollowLater);
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && mini.value) void setMini(false); });
}
// reloaded while mini (e.g. a language change): stay mini
export async function keepMini(): Promise<void> {
  const w = await getJSON<{ view?: string }>('/api/window').catch(() => ({ view: '' }));
  if (w.view !== 'mini') return;
  showMini(true);
  miniFollow();
}
