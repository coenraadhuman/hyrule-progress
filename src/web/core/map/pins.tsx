// A few markers are HTML, styled in style.css (quest steps .qmk / .smk / .gmk, outfit sources .omk), each in an
// overlay that keeps it on its spot: an item that takes its own clicks. z: which is on top.
import { effect, signal } from '@preact/signals';
import Overlay from 'ol/Overlay.js';
import { boundingExtent, buffer } from 'ol/extent.js';
import { ptPos, ptXY, resOf, type XY } from '../coords.ts';
import { GAME } from '../game.ts';
import { t } from '../i18n.ts';
import { pieceById, sourceWhere } from '../outfits.ts';
import { OutfitImg } from '../panel/OutfitParts.tsx';
import { questText, qStatus, secretPoints, startPoints, targetPoints } from '../quests.ts';
import { layer, outfits, panelOpen, progress, qstarts, qtargets, quests } from '../state.ts';
import type { Pt, Quest } from '../types.ts';
import { lightMarker, marks } from './highlight.ts';
import { type Item, items, stackable } from './items.ts';
import { stackClick } from './stack.ts';
import { flyTo, getZoom, map, view } from './view.ts';

const FOCUS_ZOOM = 1.5;
const FLY_S = 0.6;
const ROOM = 0.3; // around several spots, of their spread
const PHONE_PX = 760; // narrower: the panel covers the map, so it closes
interface PinLook {
  text: string;
  size: number;
  z: number;
}
const LOOK = {
  goal: { text: '?', size: 22, z: 1050 }, step: { text: '', size: 26, z: 1000 },
  start: { text: '!', size: 22, z: 900 }, outfit: { text: '★', size: 22, z: 1100 },
};
const START_SPOTS = 4;

function pin(xy: XY, className: string, { text, size, z }: PinLook): Item {
  const el = document.createElement('div');
  el.className = className;
  el.textContent = text;
  const ov = new Overlay({ element: el, position: xy, positioning: 'center-center', stopEvent: true });
  map.addOverlay(ov);
  (el.parentElement as HTMLElement).style.zIndex = String(z);
  const it: Item = { xy, size, el, ov, z };
  el.addEventListener('click', () => stackClick(it));
  return it;
}
function clearPins(list: Item[]): void {
  if (marks.lit && list.includes(marks.lit)) lightMarker(null);
  for (const it of list) if (it.ov) map.removeOverlay(it.ov);
  list.length = 0;
}
const onLayer = (p: Pt) => GAME.layerOf(p[1]) === layer.value;
const giverRow = (q: Quest) => [q.giver, q.region].filter(Boolean).join(' · ');

const questFocus = signal<string | null>(null); // the quest last shown with Show on map: its spots stand out
function goalPins(q: Quest, focus: string): Item[] {
  return secretPoints(q).filter(onLayer).map((p) => stackable(pin(ptXY(p), `gmk${focus}`, LOOK.goal), {
    icon: <b class="g">?</b>, name: q.name, st: '', at: ptPos(p), body: () => <div class="row">{t('quest.goal')}</div> }));
}
function stepPins(q: Quest, focus: string): Item[] {
  return targetPoints(q).filter(onLayer).map((p) => stackable(pin(ptXY(p), `qmk${focus}`, LOOK.step), {
    icon: <b class="q" />, name: q.name, st: '', at: ptPos(p), body: () => <><div class="row">{t('quest.inProgress')}</div><div class="row">{giverRow(q)}</div></> }));
}
function startPins(q: Quest, st: string, focus: string): Item[] {
  const approx = !!q.start && !q.start.exact;
  return startPoints(q).slice(0, approx ? 1 : START_SPOTS).filter(onLayer).map((p) => stackable(pin(ptXY(p), `smk${approx ? ' approx' : ''}${focus}`, LOOK.start), {
    icon: <b class="s">!</b>, name: q.name, st: '', at: ptPos(p),
    body: () => <><div class="row">{[t(`qs.${st}`), q.giver, q.region].filter(Boolean).join(' · ')}</div><div class="row">{t(approx ? 'quest.approx' : 'quest.giverSpot')}</div></> }));
}
const showsSteps = (st: string, focus: string) => st === 'active' && (qtargets.value || !!focus);
const showsStart = (st: string, focus: string) => (st === 'available' && qstarts.value) || (['available', 'queued', 'locked'].includes(st) && !!focus);
function questPins(q: Quest): Item[] {
  const [st] = qStatus(q);
  const focus = q.id === questFocus.value ? ' focus' : '';
  const goals = goalPins(q, focus);
  if (showsSteps(st, focus)) return [...goals, ...stepPins(q, focus)];
  return showsStart(st, focus) ? [...goals, ...startPins(q, st, focus)] : goals;
}
export const drawQuestPins = () => effect(() => {
  clearPins(items.quests);
  if (!quests.value || !progress.value) return;
  items.quests.push(...quests.value.flatMap(questPins));
});

const outfitShown = signal<{ id: string; i: number } | null>(null); // the source picked with "Show on map"
export const drawOutfitPins = () => effect(() => {
  clearPins(items.outfits);
  const shown = outfitShown.value;
  const p = shown && outfits.value ? pieceById(shown.id) : undefined;
  const s = p?.sources[shown?.i ?? 0];
  if (!p || !s) return;
  items.outfits.push(...(s.points ?? []).filter(onLayer).map((pt) => stackable(pin(ptXY(pt), 'omk', LOOK.outfit), {
    icon: <b class="o">★</b>, name: p.name, kind: t('tab.outfits'), st: '', at: ptPos(pt), body: () => <div class="row">{sourceWhere(s)}</div>,
    pop: () => <div class="pop opop"><OutfitImg p={p} cls="pimg" /><div><h3>{p.name}</h3><div class="row">{sourceWhere(s)}</div></div></div> })));
});

// Fly to a few spots: the one, or all of them with room around.
function flyToPoints(pts: Pt[]): void {
  if (pts.length === 1) return flyTo(ptXY(pts[0]), Math.max(getZoom(), FOCUS_ZOOM), FLY_S);
  const box = boundingExtent(pts.map(ptXY));
  view().fit(buffer(box, Math.max(box[2] - box[0], box[3] - box[1]) * ROOM), { duration: FLY_S * 1000, minResolution: resOf(FOCUS_ZOOM) });
}
export const closeOnPhone = (): void => {
  if (window.innerWidth <= PHONE_PX) panelOpen.value = false;
};
export function showQuest(id: string, goal: boolean): void {
  const q = quests.value?.find((x) => x.id === id);
  const text = q && questText(q);
  const p = (goal ? text?.goal : text?.points)?.[0];
  if (!p) return;
  layer.value = GAME.layerOf(p[1]);
  questFocus.value = id;
  flyToPoints([p]);
  closeOnPhone();
}
// the layer with most of the spots (TotK's Bargainer Statues: one at Lookout Landing, six in the Depths), and only the
// spots on it; the others show when you switch layers
export function showOutfitSource(id: string, i: number): void {
  const pts = pieceById(id)?.sources[i]?.points ?? [];
  if (!pts.length) return;
  const count = new Map<string, number>();
  for (const pt of pts) count.set(GAME.layerOf(pt[1]), (count.get(GAME.layerOf(pt[1])) ?? 0) + 1);
  const best = [...count.keys()].sort((a, b) => (count.get(b) ?? 0) - (count.get(a) ?? 0) || Number(b === layer.value) - Number(a === layer.value))[0];
  outfitShown.value = { id, i };
  layer.value = best;
  flyToPoints(pts.filter((pt) => GAME.layerOf(pt[1]) === best));
  closeOnPhone();
}
