// Link: one HTML marker (style.css: .mk.player), in an overlay that keeps it on its spot as the map moves; live, it
// glides between the 4-a-second updates (.player-pin.live).
import { effect } from '@preact/signals';
import Overlay from 'ol/Overlay.js';
import { linear } from 'ol/easing.js';
import { toXY } from '../coords.ts';
import { coords } from '../format.ts';
import { GAME } from '../game.ts';
import { locale, t } from '../i18n.ts';
import { iconSrc } from '../icons.ts';
import { follow, live, playerPos } from '../live.ts';
import { layer, progress } from '../state.ts';
import type { Player } from '../types.ts';
import { layerNote } from './PlaceDetails.tsx';
import { closePopup, openPopup, popupOwner, updatePopup } from './popup.ts';
import { flyTo, getZoom, map, view } from './view.ts';

const PLAYER_SIZE = 30;
const PLAYER_Z = '10000';
const GLIDE_MS = 250;
const FOCUS_ZOOM = 1.5;
const FLY_S = 0.8;
const POPUP_AFTER_MS = 900;
const el = document.createElement('div');
el.innerHTML = '<img alt="">';
const img = el.querySelector('img') as HTMLImageElement;
const pin = new Overlay({ element: el, positioning: 'center-center', stopEvent: true });
map.addOverlay(pin);
const holder = el.parentElement as HTMLElement;
holder.classList.add('player-pin');
holder.style.zIndex = PLAYER_Z;

function PlayerPopup({ p }: { p: Player }) {
  const saved = progress.value?.mtime;
  const when = !live.value && saved ? new Date(saved * 1000).toLocaleString(locale()) : '';
  return (
    <div class="pop">
      <h3>{t('link')}</h3>
      <div class="row">{t(live.value ? 'player.whereLive' : 'player.where')}{layerNote(p.y)}</div>
      {when && <div class="row">{t('player.saved', { when })}</div>}
      <div class="row">{coords(p)}</div>
    </div>
  );
}
let shown = ''; // 'live', 'saved' or '' (not on this layer)
function openPlayerPopup(): void {
  const p = playerPos.value;
  if (p && shown) openPopup(toXY(p), <PlayerPopup p={p} />, { above: PLAYER_SIZE / 2, owner: 'player' });
}
el.addEventListener('click', openPlayerPopup);

// The arrow points up (north) in the icon. Live, it turns the way the camera looks (heading: degrees clockwise from
// north, from the yaw of Savage Wind's `pos`), which while playing is the way Link goes. The angle is kept unwrapped
// so the short glide between updates never spins the long way round (359 -> 1 turns by 2 degrees). A save has no
// facing: the arrow then points north.
let turn: number | null = null;
function turnPlayer(p: Player) {
  if (typeof p.heading !== 'number') {
    img.style.transform = '';
    turn = null;
    return;
  }
  turn = turn === null ? p.heading : turn + ((((p.heading - turn) % 360) + 540) % 360) - 180;
  img.style.transform = `rotate(${turn}deg)`;
}

function move(p: Player) {
  const xy = toXY(p);
  pin.setPosition(xy);
  if (popupOwner() === 'player') updatePopup(xy, <PlayerPopup p={p} />);
  turnPlayer(p);
  if (follow.value) view().animate({ center: xy, duration: GLIDE_MS, easing: linear });
}
// 'live' or 'saved' while Link is on the layer shown, else ''
const keyOf = (p: Player | null) => (p && GAME.layerOf(p.y) === layer.value ? (live.value ? 'live' : 'saved') : '');
function showPlayer(p: Player) {
  el.className = `mk player${live.value ? ' live' : ''}`;
  holder.classList.toggle('live', !!live.value);
  img.src = iconSrc('player');
  turn = null;
  move(p);
}
export const drawPlayer = () => effect(() => {
  const p = playerPos.value;
  const key = keyOf(p);
  if (p && key && key === shown) return move(p); // same marker: just move it (live updates, 4 a second)
  shown = key;
  if (popupOwner() === 'player') closePopup();
  if (!p || !key) return pin.setPosition(undefined);
  showPlayer(p);
});

// The Link button: fly to Link. While the game is live it also keeps the map on him as he moves (the button stays
// lit), until it is clicked again, the map is dragged, or the live position ends.
export function focusLink(): void {
  const p = playerPos.value;
  if (!p) return;
  if (follow.value) {
    follow.value = false;
    return;
  }
  layer.value = GAME.layerOf(p.y);
  flyTo(toXY(p), Math.max(getZoom(), FOCUS_ZOOM), FLY_S);
  if (live.value) map.once('moveend', () => { if (live.value) follow.value = true; });
  else setTimeout(openPlayerPopup, POPUP_AFTER_MS);
}
export const unfollowWhenNotLive = () => effect(() => {
  if (!live.value) follow.value = false;
});
