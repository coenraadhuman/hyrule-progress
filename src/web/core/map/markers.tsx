// The collectibles, drawn by the GPU from the sprite sheet (sprites.ts): above the place names, under your own
// markers and the HTML ones (quest steps, outfit sources, Link, the target). A marker's size is its icon's
// (cat.size) times the zoom's scale.
import { effect } from '@preact/signals';
import Feature from 'ol/Feature.js';
import Point from 'ol/geom/Point.js';
import VectorLayer from 'ol/layer/Vector.js';
import WebGLVectorLayer from 'ol/layer/WebGLVector.js';
import VectorSource from 'ol/source/Vector.js';
import { CATS, layerOfPlace, objName, oneOf, placesOf, stackNote, UNK } from '../cats.ts';
import { toXY } from '../coords.ts';
import type { Cat } from '../game.ts';
import { t } from '../i18n.ts';
import { iconSrc } from '../icons.ts';
import { beyondTowers } from '../reveal.ts';
import { data, hidden, layer, mode, mystery, progress } from '../state.ts';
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
  beyond: boolean; // where no opened tower has uncovered the map: not shown
}
const passesMode = (done: boolean) => (mode.value === 'missing' ? !done : mode.value === 'done' ? done : true);
function placesShown(cat: Cat): Shown[] {
  const flags = progress.value?.done[cat.key] ?? [];
  const found = progress.value?.found?.[cat.key] ?? [];
  return placesOf(data.value, cat).map((o, i) => {
    const done = !!flags[i];
    const beyond = beyondTowers(cat.key, i, o);
    return { cat, o, done, beyond, found: !done && !!found[i], secret: mystery.value && !cat.service && !done && !found[i] };
  });
}
interface Off {
  unk: boolean;
  cat: boolean;
}
const visible = (s: Shown, off: Off, finale: boolean) =>
  !s.beyond && !(s.o.last && !finale && !s.done) && !(s.secret ? off.unk : off.cat) && passesMode(s.done) && layerOfPlace(s.o) === layer.value;
function shownOf(cat: Cat): Shown[] {
  const off = { unk: hidden.value.has(UNK), cat: hidden.value.has(cat.key) };
  if (off.cat && (!mystery.value || off.unk)) return [];
  const all = placesShown(cat);
  // a finale (the 13th memory) is the one the others lead to: shown once they're all done, like in the game
  const finale = !!cat.finale && all.every((s) => s.o.last || s.done);
  return all.filter((s) => visible(s, off, finale));
}

const STATUS_DOT = { done: 'yes', found: 'found', plain: 'no' } as const;
const stateOf = ({ done, found }: Shown) => (done ? 'done' : found ? 'found' : 'plain');
const puzzleStart = (o: Place) => o.path?.start ?? o.path?.flowers?.[0].position;
function secretMarker({ o }: Shown): Item {
  return stackable({ xy: toXY(o.position), size: UNK_SIZE, cell: '?', picture: spritePicture('?') }, {
    icon: <b class="unk">?</b>, name: t('mystery.label'), st: '', body: () => <Unknown o={o} />, at: o.position });
}
function placeMarker(s: Shown): Item {
  const { cat, o } = s;
  const cell = `${cat.icon}|${stateOf(s)}`;
  const details = () => <PlaceDetails cat={cat} o={o} done={s.done} found={s.found} />;
  return stackable({ xy: toXY(o.position), size: cat.size ?? ICON_SIZE, cell, picture: spritePicture(cell) }, {
    icon: <img src={iconSrc(cat.icon)} alt="" />, name: objName(cat, o), st: cat.track === false ? '' : STATUS_DOT[stateOf(s)],
    body: details, kind: oneOf(cat), note: stackNote(o), at: o.position, start: puzzleStart(o),
    // a memory's photo needs the wider popup
    pop: o.photo ? () => <div class="pop wide"><h3>{objName(cat, o)}</h3>{details()}</div> : undefined,
  });
}
const markerOf = (s: Shown): Item => (s.secret ? secretMarker(s) : placeMarker(s));
// one place as its marker would be, whatever the legend and filter hide (a place picked in the search)
export function placeItem(cat: Cat, i: number): Item | null {
  const s = placesShown(cat)[i];
  return s ? placeMarker(s) : null;
}

function spriteFeature(m: Item): Feature {
  const [ax, ay] = cellAt(m.cell ?? '?');
  return new Feature({ geometry: new Point(m.xy), ax, ay, k: m.size / SPRITE_ICON });
}

export const drawMarkers = () => effect(() => {
  if (!spritesReady.value) return;
  const shown = CATS.flatMap(shownOf);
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
