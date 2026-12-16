// A click on the map: placing a marker, else a marker's popup (stack.ts), else closing the popup. A right-click: a
// small menu there, to set a target or add a marker (a phone that can't add markers sets the target at once).
import { effect } from '@preact/signals';
import { fromXY } from '../coords.ts';
import { t } from '../i18n.ts';
import { mineEdit, newMine, placing } from '../mine.ts';
import { MineBadge } from '../ui/MineBadge.tsx';
import { itemAt } from './items.ts';
import { editMine } from './MineForm.tsx';
import { setTarget, TargetIcon } from './PlaceActions.tsx';
import { closePopup, openPopup } from './popup.ts';
import { stackClick } from './stack.ts';
import { map, mapEl, viewport } from './view.ts';

function ContextMenu({ x, z }: { x: number; z: number }) {
  return (
    <div class="pop acts ctx">
      <button type="button" class="tgt-btn" onClick={() => setTarget({ x, y: null, z, name: t('target.spot') })}><TargetIcon />{t('target.set')}</button>
      <button type="button" class="mine-new" onClick={() => editMine(newMine(x, z))}><MineBadge color="red" icon="star" size={14} />{t('mine.add')}</button>
    </div>
  );
}

function clickAt(coordinate: number[], pixel: number[]): void {
  if (placing.value) {
    placing.value = false;
    const g = fromXY(coordinate);
    editMine(newMine(g.x, g.z));
    return;
  }
  const it = itemAt(pixel);
  if (it) stackClick(it);
  else closePopup();
}
function openContextMenu(e: MouseEvent): void {
  e.preventDefault();
  const xy = map.getEventCoordinate(e);
  const g = fromXY(xy);
  if (mineEdit.value) openPopup([xy[0], xy[1]], <ContextMenu x={g.x} z={g.z} />, { className: 'ctx-popup', closeButton: false });
  else setTarget({ x: g.x, y: null, z: g.z, name: t('target.spot') });
}
function stopPlacingOnEscape(e: KeyboardEvent): void {
  if (e.key === 'Escape' && placing.value) placing.value = false;
}

export function watchClicks(): void {
  map.on('click', (e) => clickAt(e.coordinate, e.pixel));
  viewport.addEventListener('contextmenu', openContextMenu);
  document.addEventListener('keydown', stopPlacingOnEscape);
  effect(() => {
    mapEl.classList.toggle('placing', placing.value);
  });
}
