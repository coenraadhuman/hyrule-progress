// A place picked in the search (panel/Search.tsx): its layer shown, the map flown to it and its popup opened there.
import { CATS } from '../cats.ts';
import { resOf } from '../coords.ts';
import { GAME } from '../game.ts';
import { layer } from '../state.ts';
import { placeItem } from './markers.tsx';
import { closeDrawer } from '../layout.ts';
import { openItem } from './stack.ts';
import { getZoom, view } from './view.ts';

const PLACE_ZOOM = 3; // close enough to see what is around it
const FLY_MS = 700;

export function showPlace(catKey: string, i: number): void {
  const cat = CATS.find((c) => c.key === catKey);
  const m = cat && placeItem(cat, i);
  if (!m?.st) return;
  layer.value = GAME.layerOf(m.st.at.y ?? 0);
  closeDrawer();
  // the popup once there: opened on the way, it would pull the map aside to fit
  view().animate({ center: m.xy, resolution: resOf(Math.max(getZoom(), PLACE_ZOOM)), duration: FLY_MS }, (done) => {
    if (done) openItem(m);
  });
}
