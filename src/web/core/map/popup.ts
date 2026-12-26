// One popup at a time, in an OpenLayers overlay (style.css: .popup) or a sheet on an upright phone, its content Preact.
// It closes with its ×, a click on the map or another popup, and then lets go of the marker a stacked list lit up.
import { effect, signal } from '@preact/signals';
import { type ComponentChild, render } from 'preact';
import Overlay from 'ol/Overlay.js';
import type { XY } from '../coords.ts';
import { t } from '../i18n.ts';
import { pullable, settleOf, sheet } from '../layout.ts';
import { panelOpen } from '../state.ts';
import { type Box, panToShow, panToSpot } from './popupfit.ts';
import { map, panBy, viewport } from './view.ts';

const POPUP_PAN_MS = 250;
const el = document.createElement('div');
el.innerHTML = '<button type="button" class="sheet-handle"></button><button type="button" class="popup-close">×</button><div class="popup-body"></div><div class="popup-tip"></div>';
const body = el.querySelector('.popup-body') as HTMLElement;
const closeButton = el.querySelector('.popup-close') as HTMLButtonElement;
const handle = el.querySelector('.sheet-handle') as HTMLButtonElement;
const onMap = document.createElement('div');
onMap.append(el);
const popup = new Overlay({ element: onMap, positioning: 'bottom-center', stopEvent: true });
const full = signal(false);
effect(() => { el.classList.toggle('full', full.value); });
pullable(handle, settleOf(full, () => closePopup()));
map.addOverlay(popup);
closeButton.onclick = () => closePopup();
const onClose: (() => void)[] = [];
export const whenClosed = (f: () => void): void => {
  onClose.push(f);
};
let shown = false;
let owner: string | null = null; // what it shows, to keep up to date: 'player' (Link's, while he moves)
export const popupOwner = (): string | null => owner;

export interface PopupOptions {
  above?: number; // how far above the spot the tip ends (a marker's radius)
  className?: string;
  maxHeight?: number; // scrolls a long list
  minWidth?: number;
  closeButton?: boolean;
  owner?: string | null;
}
const MIN_WIDTH = 50;
function dress(o: PopupOptions): void {
  el.className = `popup ${o.className ?? ''}${sheet.value ? ' in-sheet' : ''}`;
  closeButton.hidden = o.closeButton === false;
  closeButton.ariaLabel = t('close');
  handle.ariaLabel = handle.title = t('popup.resize');
  body.style.maxHeight = o.maxHeight && !sheet.value ? `${o.maxHeight}px` : '';
  body.style.minWidth = `${o.minWidth ?? MIN_WIDTH}px`;
}
export function openPopup(xy: XY, content: ComponentChild, o: PopupOptions = {}): void {
  closePopup();
  shown = true;
  owner = o.owner ?? null;
  full.value = false;
  dress(o);
  render(content, body);
  if (sheet.value) openSheet(xy);
  else openOnMap(xy, o.above ?? 0);
}
function openOnMap(xy: XY, above: number): void {
  popup.setOffset([0, -above - 1]);
  popup.setPosition(xy);
  requestAnimationFrame(showWhole);
}
function openSheet(xy: XY): void {
  document.body.append(el);
  requestAnimationFrame(() => showSpot(xy));
}
const BUTTONS = '.layers, .target-hud, .panel-toggle, .ol-zoom, .share-btn';
const shownBoxes = (selector: string): Box[] =>
  [...document.querySelectorAll<HTMLElement>(selector)].filter((e) => !!e.offsetParent).map((e) => e.getBoundingClientRect());
function showWhole(): void {
  const [dx, dy] = panToShow(el.getBoundingClientRect(), viewport.getBoundingClientRect(), shownBoxes(BUTTONS));
  if (dx || dy) panBy([dx, dy], POPUP_PAN_MS);
}
const openPanel = (): Box[] => (panelOpen.value ? [(document.getElementById('panel') as HTMLElement).getBoundingClientRect()] : []);
function showSpot(xy: XY): void {
  const v = viewport.getBoundingClientRect();
  const [x, y] = map.getPixelFromCoordinate(xy) ?? [0, 0];
  const below = { left: v.left, right: v.right, top: v.bottom - el.offsetHeight, bottom: v.bottom };
  const [dx, dy] = panToSpot([v.left + x, v.top + y], v, [...shownBoxes(BUTTONS), ...openPanel(), below]);
  if (dx || dy) panBy([dx, dy], POPUP_PAN_MS);
}
// the same popup with new content, at a new spot (Link's, as he moves)
export function updatePopup(xy: XY, content: ComponentChild): void {
  render(content, body);
  if (!sheet.value) popup.setPosition(xy);
}
sheet.subscribe(() => closePopup());
panelOpen.subscribe((open) => { if (open && sheet.value) closePopup(); });
export function closePopup(): void {
  if (!shown) return;
  shown = false;
  popup.setPosition(undefined);
  onMap.append(el);
  render(null, body);
  owner = null;
  for (const f of onClose) f();
}

// your own markers' titles, under the mouse
const tipEl = document.createElement('div');
tipEl.className = 'map-tip';
const tip = new Overlay({ element: tipEl, positioning: 'bottom-center', stopEvent: false });
map.addOverlay(tip);
export function showTip(it: { text: string; xy: XY; above: number } | null): void {
  if (!it) {
    tip.setPosition(undefined);
    return;
  }
  tipEl.textContent = it.text;
  tip.setOffset([0, -it.above - 4]);
  tip.setPosition(it.xy);
}
