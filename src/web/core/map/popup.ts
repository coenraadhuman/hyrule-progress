// One popup at a time, in an OpenLayers overlay (style.css: .popup), its content a Preact tree. It closes with its ×,
// a click on the map or another popup, and then lets go of the marker a stacked-marker list lit up.
import { type ComponentChild, render } from 'preact';
import Overlay from 'ol/Overlay.js';
import type { XY } from '../coords.ts';
import { t } from '../i18n.ts';
import { sheet } from '../layout.ts';
import { panelOpen } from '../state.ts';
import { type Box, panToShow } from './popupfit.ts';
import { map, panBy, viewport } from './view.ts';

const POPUP_PAN_MS = 250;
const el = document.createElement('div');
el.innerHTML = '<button type="button" class="popup-close">×</button><div class="popup-body"></div><div class="popup-tip"></div>';
const body = el.querySelector('.popup-body') as HTMLElement;
const closeButton = el.querySelector('.popup-close') as HTMLButtonElement;
const popup = new Overlay({ element: el, positioning: 'bottom-center', stopEvent: true });
map.addOverlay(popup);
closeButton.onclick = () => closePopup();
const onClose: (() => void)[] = [];
export const whenClosed = (f: () => void): void => {
  onClose.push(f);
};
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
  el.className = `popup ${o.className ?? ''}`;
  closeButton.hidden = o.closeButton === false;
  closeButton.ariaLabel = t('close');
  body.style.maxHeight = o.maxHeight ? `${o.maxHeight}px` : '';
  body.style.minWidth = `${o.minWidth ?? MIN_WIDTH}px`;
}
export function openPopup(xy: XY, content: ComponentChild, o: PopupOptions = {}): void {
  closePopup();
  owner = o.owner ?? null;
  dress(o);
  render(content, body);
  popup.setOffset([0, -(o.above ?? 0) - 1]);
  popup.setPosition(xy);
  requestAnimationFrame(showWhole);
}
const BUTTONS = '.layers, .target-hud, .panel-toggle, .ol-zoom, .share-btn';
const shownBoxesOf = (selector: string, shown = (_e: HTMLElement) => true): Box[] =>
  [...document.querySelectorAll<HTMLElement>(selector)].filter(shown).map((e) => e.getBoundingClientRect());
const shownBoxes = (selector: string): Box[] => shownBoxesOf(selector, (e) => !!e.offsetParent);
const openSheet = (): Box[] => (sheet.value && panelOpen.value ? shownBoxesOf('#panel') : []);
function showWhole(): void {
  const [dx, dy] = panToShow(el.getBoundingClientRect(), viewport.getBoundingClientRect(), [...shownBoxes(BUTTONS), ...openSheet()]);
  if (dx || dy) panBy([dx, dy], POPUP_PAN_MS);
}
// the same popup with new content, at a new spot (Link's, as he moves)
export function updatePopup(xy: XY, content: ComponentChild): void {
  render(content, body);
  popup.setPosition(xy);
}
export function closePopup(): void {
  if (!popup.getPosition()) return;
  popup.setPosition(undefined);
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
