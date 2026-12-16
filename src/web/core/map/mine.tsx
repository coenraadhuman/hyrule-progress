// Your own markers on the map: a badge drawn once per colour and icon on a canvas, in their own canvas layer above
// the collectibles; their popup edits or deletes them (MineForm.tsx).
import { effect } from '@preact/signals';
import Feature, { type FeatureLike } from 'ol/Feature.js';
import Point from 'ol/geom/Point.js';
import VectorLayer from 'ol/layer/Vector.js';
import VectorSource from 'ol/source/Vector.js';
import Icon from 'ol/style/Icon.js';
import Style from 'ol/style/Style.js';
import { toXY } from '../coords.ts';
import { t } from '../i18n.ts';
import { fillOf, inkOf, MARKER_ICONS, mine, mineEdit, mineName, mineOff, saveMine } from '../mine.ts';
import { search, tab } from '../state.ts';
import type { Mine } from '../types.ts';
import { MineBadge } from '../ui/MineBadge.tsx';
import { forget } from './highlight.ts';
import { type Item, items, stackable } from './items.ts';
import { editMine } from './MineForm.tsx';
import { Where } from './PlaceDetails.tsx';
import { closePopup } from './popup.ts';
import { iconScale, map } from './view.ts';

const MINE_SIZE = 24;
const MINE_PX = 48;
const GLYPH_BOX = 32;
const GLYPH_SCALE = 0.7;
const canvases: Record<string, HTMLCanvasElement> = {};
const glyphs: Record<string, Path2D> = {};

function drawPathGlyph(ctx: CanvasRenderingContext2D, glyph: Path2D, r: number) {
  ctx.translate(r * (1 - GLYPH_SCALE), r * (1 - GLYPH_SCALE));
  ctx.scale((MINE_PX * GLYPH_SCALE) / GLYPH_BOX, (MINE_PX * GLYPH_SCALE) / GLYPH_BOX);
  ctx.fill(glyph);
}
function drawUnknownGlyph(ctx: CanvasRenderingContext2D, r: number) {
  ctx.font = `800 ${Math.round(MINE_PX * 0.6)}px system-ui, sans-serif`;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText('?', r, r + 1);
}
function glyphOf(icon: string): Path2D | null {
  const path = MARKER_ICONS[icon];
  return path ? (glyphs[icon] ??= new Path2D(path)) : null;
}
function drawGlyph(ctx: CanvasRenderingContext2D, icon: string, r: number) {
  const glyph = glyphOf(icon);
  if (glyph) drawPathGlyph(ctx, glyph, r);
  else drawUnknownGlyph(ctx, r);
}
function blankCanvas(): CanvasRenderingContext2D {
  const cv = document.createElement('canvas');
  cv.width = cv.height = MINE_PX;
  return cv.getContext('2d') as CanvasRenderingContext2D;
}
function drawDisc(ctx: CanvasRenderingContext2D, r: number, color: string) {
  ctx.beginPath();
  ctx.arc(r, r, r - 2, 0, 2 * Math.PI);
  ctx.fillStyle = fillOf(color);
  ctx.fill();
  ctx.lineWidth = (1.5 * MINE_PX) / MINE_SIZE;
  ctx.strokeStyle = '#141414';
  ctx.stroke();
}
function drawBadge(color: string, icon: string): HTMLCanvasElement {
  const ctx = blankCanvas();
  const r = MINE_PX / 2;
  drawDisc(ctx, r, color);
  ctx.fillStyle = inkOf(color);
  drawGlyph(ctx, icon, r);
  return ctx.canvas;
}
const mineCanvas = (color: string, icon: string): HTMLCanvasElement => (canvases[`${color}|${icon}`] ??= drawBadge(color, icon));
const minePicture = (mk: Mine) => (px: number) => new Icon({ img: mineCanvas(mk.color, mk.icon), scale: px / MINE_PX });
const mineSource = new VectorSource();
const style = (f: FeatureLike) => new Style({ image: (f.get('item') as Item).picture?.(MINE_SIZE * iconScale()) });
export const mineLayer = new VectorLayer({ source: mineSource, zIndex: 7, style });
map.addLayer(mineLayer);

function remove(mk: Mine) {
  if (!confirm(t('mine.deleteConfirm', { name: mineName(mk) }))) return;
  closePopup();
  void saveMine(mine.value.filter((o) => o !== mk));
}
function MineActions({ mk }: { mk: Mine }) {
  return (
    <div class="acts mine-acts">
      <button type="button" class="mine-edit" onClick={() => editMine(mk)}>{t('mine.edit')}</button>
      <button type="button" class="mine-del" onClick={() => remove(mk)}>{t('mine.delete')}</button>
    </div>
  );
}
function MineDetails({ mk }: { mk: Mine }) {
  return (
    <>
      {mk.note && <div class="row mine-note">{mk.note}</div>}
      <Where at={mk} />
      {mineEdit.value && <MineActions mk={mk} />}
    </>
  );
}

const itemOf = (mk: Mine): Item => stackable({ xy: toXY(mk), size: MINE_SIZE, picture: minePicture(mk), tip: mk.title, mine: true }, {
  icon: <MineBadge color={mk.color} icon={mk.icon} />, name: mineName(mk), st: '', kind: t('mine.kind'), at: { x: mk.x, y: mk.y, z: mk.z },
  body: () => <MineDetails mk={mk} />,
});
export const drawMine = () => effect(() => {
  const q = tab.value === 'map' ? search.value.trim().toLowerCase() : '';
  const shown = mineOff.value ? [] : mine.value.filter((mk) => !q || `${mk.title} ${mk.note}`.toLowerCase().includes(q));
  items.mine = shown.map(itemOf);
  mineSource.clear();
  mineSource.addFeatures(items.mine.map((m) => new Feature({ geometry: new Point(m.xy), item: m })));
  forget(items.mine);
});
