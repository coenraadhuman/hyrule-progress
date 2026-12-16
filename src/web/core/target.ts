// The target (from Hyrule Compass): pick any place (a popup's "Set as target", or a right-click on the map) and a
// dashed line from Link plus an arrow at the top (ui/TargetHud.tsx) show the way and how far. While the game is live
// the arrow turns with the camera, so straight up is straight ahead; from a save it points on the map (north up).
// Reached while live (within TARGET_REACHED m): gone, with a note.
import { computed, effect } from '@preact/signals';
import { fmtDist } from './format.ts';
import { t } from './i18n.ts';
import { live, playerPos } from './live.ts';
import { target } from './state.ts';
import { toast } from './toast.ts';
import type { Player, Spot } from './types.ts';

const TARGET_REACHED = 15;
const DY_SHOWN = 15; // a height difference smaller than this isn't shown
const DEG = 180 / Math.PI;

export interface TargetView {
  name: string;
  dist: string;
  dy: string;
  turn: number | null; // the arrow's angle, degrees clockwise
  live: boolean; // turned with the camera
  metres: number;
}
// a spot picked on the map has no height: none shown
const rise = (tg: Spot, p: Player): number => (tg.y === null || tg.y === undefined ? 0 : Math.round(tg.y - p.y));
function heightNote(dy: number): string {
  if (Math.abs(dy) < DY_SHOWN) return '';
  return dy > 0 ? `▲ ${dy} m` : `▼ ${-dy} m`;
}
function viewFrom(p: Player, tg: Spot, name: string): TargetView {
  const dx = tg.x - p.x;
  const dz = tg.z - p.z;
  const bearing = Math.atan2(dx, -dz) * DEG; // clockwise from north (-z), like heading
  const turned = !!live.value && typeof p.heading === 'number';
  const metres = Math.hypot(dx, dz);
  return { name, dist: fmtDist(metres), dy: heightNote(rise(tg, p)), turn: turned ? bearing - (p.heading ?? 0) : bearing, live: turned, metres };
}
export const targetView = computed<TargetView | null>(() => {
  const tg = target.value;
  if (!tg) return null;
  const name = tg.name || t('target.spot');
  const p = playerPos.value;
  return p ? viewFrom(p, tg, name) : { name, dist: '', dy: '', turn: null, live: false, metres: Infinity };
});
export const watchArrival = () => effect(() => {
  const v = targetView.value;
  if (!v || !live.value || v.metres >= TARGET_REACHED) return;
  toast(t('target.arrived', { name: v.name }));
  target.value = null;
});
