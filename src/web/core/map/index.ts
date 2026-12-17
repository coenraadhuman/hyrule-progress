// The map: started once the page knows it is set up (main.tsx). Each part draws itself again from the state it reads
// (an effect), and fills in what the panel asks the map to do (commands.ts).
import { commands } from '../commands.ts';
import { scaleAt } from '../coords.ts';
import { loadIcons } from '../icons.ts';
import { follow } from '../live.ts';
import { loadPictures } from '../pictures.ts';
import { watchClicks } from './clicks.tsx';
import { lightMarker, renderHighlight, watchHover } from './highlight.ts';
import { drawLabels } from './labels.ts';
import { drawMarkers, remakeMarkers, scaleMarkers } from './markers.tsx';
import { drawMine, mineLayer } from './mine.tsx';
import { setMini, watchMini } from './mini.ts';
import { drawOutfitPins, drawQuestPins, showOutfitSource, showQuest } from './pins.tsx';
import { showPlace } from './place.ts';
import { drawPlayer, focusLink, unfollowWhenNotLive } from './player.tsx';
import { closePopup, whenClosed } from './popup.ts';
import { buildSprites } from './sprites.ts';
import { drawTarget } from './target.ts';
import { setupTiles, showLayer } from './tiles.ts';
import { mapEl, onDragStart, onZoomEnd } from './view.ts';

// Every marker's size follows the zoom's scale, set when a zoom ends: the GPU's through a style variable (nothing to
// upload again), your own markers' and the highlight's by drawing them again, the HTML ones' through --s.
function rescale(z: number): void {
  const s = scaleAt(z);
  mapEl.style.setProperty('--s', String(s));
  scaleMarkers(s);
  mineLayer.changed();
  renderHighlight();
}

// what the panel asks of the map, and what the map watches for
function wireUp(): void {
  Object.assign(commands, { showQuest, showOutfitSource, showPlace, focusLink, closePopup, setMini });
  whenClosed(() => lightMarker(null));
  onZoomEnd.push(rescale);
  onDragStart.push(() => { follow.value = false; });
  watchHover();
  watchClicks();
  watchMini();
  unfollowWhenNotLive();
}
const DRAWS = [remakeMarkers, drawMarkers, drawLabels, drawMine, drawPlayer, drawTarget, drawQuestPins, drawOutfitPins];

export async function startMap(): Promise<void> {
  wireUp();
  await setupTiles();
  showLayer();
  await Promise.all([loadIcons(), loadPictures()]);
  await buildSprites();
  for (const draw of DRAWS) draw();
}
