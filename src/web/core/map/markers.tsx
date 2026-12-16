// The collectibles, drawn by the GPU from the sprite sheet (sprites.ts): above the place names, under your own
// markers and the HTML ones (quest steps, outfit sources, Link, the target). A marker's size is its icon's
// (cat.size) times the zoom's scale.
import { effect } from '@preact/signals';
import Feature from 'ol/Feature.js';
import Point from 'ol/geom/Point.js';
import VectorLayer from 'ol/layer/Vector.js';
import WebGLVectorLayer from 'ol/layer/WebGLVector.js';
import VectorSource from 'ol/source/Vector.js';
import type { Cat } from '../game.ts';
import { CATS, objName, oneOf, placesOf, stackNote, UNK } from '../cats.ts';
import { toXY } from '../coords.ts';
import { GAME } from '../game.ts';
import { t } from '../i18n.ts';
import { iconSrc } from '../icons.ts';
import { data, hidden, layer, mode, mystery, progress, search, tab } from '../state.ts';
import type { Place } from '../types.ts';
import { forget } from './highlight.ts';
import { type Item, items, stackable } from './items.ts';
import { pathsOf } from './paths.ts';
import { PlaceDetails, Unknown } from './PlaceDetails.tsx';
import { cellAt, SPRITE, SPRITE_ICON, spritePicture, sprites, spritesReady } from './sprites.ts';
import { iconScale, map } from './view.ts';

const UNK_SIZE = 20; // a ? marker is this size at scale 1
const ICON_SIZE = 24;
const markerSource = new VectorSource();
const pathSource = new VectorSource();
map.addLayer(new VectorLayer({ source: pathSource, zIndex: 4 }));
let markerLayer: WebGLVectorLayer | null = null;
export const scaleMarkers = (s: number): void => markerLayer?.updateStyleVariables({ s });

function makeMarkerLayer(): void {
  if (markerLayer) map.removeLayer(markerLayer);
  const scale = ['*', ['var', 's'], ['get', 'k']];
  markerLayer = new WebGLVectorLayer({
    source: markerSource, zIndex: 6, disableHitDetection: true, variables: { s: iconScale() },
    style: {
      'icon-src': sprites.url, 'icon-width': sprites.canvas.width, 'icon-height': sprites.canvas.height,
      'icon-size': [SPRITE, SPRITE], 'icon-offset': ['array', ['get', 'ax'], ['get', 'ay']], 'icon-scale': ['array', scale, scale],
    },
  });
  map.addLayer(markerLayer);
}

interface Shown {
  cat: Cat;
  o: Place;
  done: boolean;
  found: boolean;
  secret: boolean; // spoiler-free: a plain ?
}
const passesMode = (done: boolean) => (mode.value === 'missing' ? !done : mode.value === 'done' ? done : true);
function shownOf(cat: Cat, q: string): Shown[] {
  const unkOff = hidden.value.has(UNK);
  const catOff = hidden.value.has(cat.key);
  if (catOff && (!mystery.value || unkOff)) return [];
  const list = placesOf(data.value, cat);
  const flags = progress.value?.done[cat.key] ?? [];
  const found = progress.value?.found?.[cat.key] ?? [];
  // a finale (the 13th memory) is the one the others lead to: shown once they're all done, like in the game
  const finale = !!cat.finale && list.every((o, i) => o.last || flags[i]);
  return list.flatMap((o, i) => {
    const done = !!flags[i];
    const s = { cat, o, done, found: !done && !!found[i], secret: mystery.value && !cat.service && !done && !found[i] };
    if ((o.last && !finale && !done) || (s.secret ? unkOff : catOff) || !passesMode(done)) return [];
    if (GAME.layerOf(o.position.y) !== layer.value) return [];
    // a ? never matches a search: typing "Korok" would show which ones are Koroks
    const match = !q || (!s.secret && `${objName(cat, o)} ${o.display_name ?? ''}`.toLowerCase().includes(q));
    return match ? [s] : [];
  });
}

function markerOf({ cat, o, done, found, secret }: Shown): Item {
  const xy = toXY(o.position);
  if (secret) {
    return stackable({ xy, size: UNK_SIZE, cell: '?', picture: spritePicture('?') }, {
      icon: <b class="unk">?</b>, name: t('mystery.label'), st: '', body: () => <Unknown o={o} />, at: o.position });
  }
  const cell = `${cat.icon}|${done ? 'done' : found ? 'found' : 'plain'}`;
  const details = () => <PlaceDetails cat={cat} o={o} done={done} found={found} />;
  return stackable({ xy, size: cat.size ?? ICON_SIZE, cell, picture: spritePicture(cell) }, {
    icon: <img src={iconSrc(cat.icon)} alt="" />, name: objName(cat, o), st: cat.track === false ? '' : done ? 'yes' : found ? 'found' : 'no',
    body: details, kind: oneOf(cat), note: stackNote(o), at: o.position, start: o.path?.start ?? o.path?.flowers?.[0].position,
    // a memory's photo needs the wider popup
    pop: o.photo ? () => <div class="pop wide"><h3>{objName(cat, o)}</h3>{details()}</div> : undefined,
  });
}

function spriteFeature(m: Item): Feature {
  const [ax, ay] = cellAt(m.cell ?? '?');
  return new Feature({ geometry: new Point(m.xy), ax, ay, k: m.size / SPRITE_ICON });
}

export const drawMarkers = () => effect(() => {
  if (!spritesReady.value) return;
  const q = tab.value === 'map' ? search.value.trim().toLowerCase() : '';
  const shown = CATS.flatMap((cat) => shownOf(cat, q));
  // drawn north to south, so a marker further down the map is on top
  items.markers = shown.map(markerOf).sort((a, b) => b.xy[1] - a.xy[1]);
  pathSource.clear();
  pathSource.addFeatures(shown.filter((s) => !s.secret).flatMap((s) => pathsOf(s.cat, s.o, s.done)));
  markerSource.clear();
  markerSource.addFeatures(items.markers.map(spriteFeature));
  forget(items.markers);
});
// the sheet made again (the game's icons came in): a new layer with it
export const remakeMarkers = () => effect(() => {
  if (spritesReady.value) makeMarkerLayer();
});
