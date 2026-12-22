// The marker under the mouse and the one lit up from a stacked-marker list, drawn again bigger on top (the lit one
// with a white ring): a small canvas layer, so the GPU's marker layer never has to change for a hover.
import Feature from 'ol/Feature.js';
import Point from 'ol/geom/Point.js';
import VectorLayer from 'ol/layer/Vector.js';
import VectorSource from 'ol/source/Vector.js';
import CircleStyle from 'ol/style/Circle.js';
import Stroke from 'ol/style/Stroke.js';
import Style from 'ol/style/Style.js';
import { type Item, itemAt, itemRadius } from './items.ts';
import { showTip } from './popup.ts';
import { iconScale, map, mapEl, viewport } from './view.ts';

const HOVER = 1.35; // the size markers grow to
const LIT_Z = 20000;
const hiSource = new VectorSource();
map.addLayer(new VectorLayer({ source: hiSource, zIndex: 8 }));
export const marks: { hovered: Item | null; lit: Item | null } = { hovered: null, lit: null };

const ringOf = (r: number) => new Style({ image: new CircleStyle({ radius: r + 3, stroke: new Stroke({ color: '#fff', width: 2 }) }) });
export function renderHighlight(): void {
  hiSource.clear();
  for (const it of new Set([marks.hovered, marks.lit])) {
    if (!it?.picture) continue;
    const px = it.size * iconScale() * HOVER;
    const f = new Feature(new Point(it.xy));
    const styles = [new Style({ image: it.picture(px) })];
    if (it === marks.lit) styles.unshift(ringOf(px / 2));
    f.setStyle(styles);
    hiSource.addFeature(f);
  }
}
// an HTML marker lit up: ringed, and on top of the others
function markLit(m: Item | null, on: boolean): void {
  if (!m?.el?.parentElement) return;
  m.el.classList.toggle('stack-hl', on);
  m.el.parentElement.style.zIndex = String(on ? LIT_Z : m.z);
}
// Hover a row (or open it) and its marker lights up on the map, so it's clear which icon the row is.
export function lightMarker(m: Item | null): void {
  if (marks.lit === m) return;
  markLit(marks.lit, false);
  marks.lit = m;
  markLit(m, true);
  renderHighlight();
}
// drawn again: the old items are gone (an HTML one stays lit)
export function forget(list: Item[]): void {
  if (marks.hovered && !marks.hovered.el) marks.hovered = null;
  if (marks.lit && !marks.lit.el && !list.includes(marks.lit)) marks.lit = null;
  renderHighlight();
}

function setHovered(it: Item | null) {
  mapEl.classList.toggle('over-marker', !!it);
  if (it === marks.hovered) return;
  marks.hovered = it;
  renderHighlight();
  showTip(it?.tip ? { text: it.tip, xy: it.xy, above: itemRadius(it) } : null);
}
// The mouse over a drawn marker (not a finger, which has no hover and would leave it lit): it grows, shows its title if
// it has one, and the pointer says it can be clicked. Looked up once a frame at most.
let frame = 0;
let hoverPx: number[] = [];
export function watchHover(): void {
  map.on('pointermove', (e) => {
    if (e.dragging || (e.originalEvent as PointerEvent).pointerType === 'touch') return;
    hoverPx = e.pixel;
    if (frame) return;
    frame = requestAnimationFrame(() => {
      frame = 0;
      setHovered(itemAt(hoverPx));
    });
  });
  viewport.addEventListener('pointerleave', () => setHovered(null));
}
