// Text on the map, like the game's own map: the big places from mid zoom, the rest as you zoom in (tier n shows from
// LABEL_ZOOM[n - 1] on): which places and at what tier, the game's own (game.ts labelCats). The canvas layers here
// (names, paths and your own markers) are drawn again when a drag or zoom ends; meanwhile their last picture moves
// with the map. Drawing them at every frame, deciding again which of ~700 names fit, was slower on a slow processor.
import { computed, effect } from '@preact/signals';
import Feature, { type FeatureLike } from 'ol/Feature.js';
import Point from 'ol/geom/Point.js';
import VectorLayer from 'ol/layer/Vector.js';
import VectorSource from 'ol/source/Vector.js';
import Fill from 'ol/style/Fill.js';
import Stroke from 'ol/style/Stroke.js';
import Style from 'ol/style/Style.js';
import Text from 'ol/style/Text.js';
import { CATS, layerOfPlace, NAMES, placesOf } from '../cats.ts';
import { scaleAt, toXY, zoomOf } from '../coords.ts';
import { type Cat, GAME } from '../game.ts';
import { tData } from '../i18n.ts';
import { beyondTowers, inBlueprint } from '../reveal.ts';
import { data, hidden, layer, mystery, progress } from '../state.ts';
import type { Region } from '../types.ts';
import { FONT, map } from './view.ts';

const LABEL_ZOOM = [-0.75, 0.5, 1.5, 2.5];
// The game map's names for regions, lakes, mountains and forests (mapplaces.region_names), by the game's ShowLevel:
// [from, below] this map's zoom. The 8 regions only on the zoomed-out map, like the game; they win over other names
// there (rank 0), the rest give way to the place names (rank 5).
const REGION_ZOOM: Record<number, [number, number]> = { 1: [-Infinity, 0.5], 2: [-0.75, 1.5], 4: [0.5, Infinity], 8: [1.5, Infinity] };
// How each kind of name looks: [weight, size in px at scale 1 (size + grow * scale), colour].
const LABEL_LOOK: Record<string, [number, number, number, string]> = {
  t1: [700, 11, 3, '#fff6dd'], t2: [600, 10, 2, '#f6efdc'], t3: [600, 9, 2, '#f6efdc'], t4: [500, 9, 2, '#e2dccb'],
  r1: [700, 17, 0, '#f3dfa8'], r2: [600, 11, 2, '#f3dfa8'], region: [500, 9, 2, '#ece3c8'],
};
const KIND_COLOR: Record<string, string> = { water: '#a9d4f5', lava: '#ffb38a' };
const LABEL_HALO = new Stroke({ color: 'rgba(0, 0, 0, 0.85)', width: 3 });
interface Label {
  text: string;
  tier: number;
  look: string;
  kind?: string;
  zoom?: [number, number];
  styles?: Record<number, Style>;
}

function makeStyle(lb: Label, s: number): Style {
  const [weight, size, grow, color] = LABEL_LOOK[lb.look];
  const italic = lb.kind === 'water' || lb.kind === 'lava';
  return new Style({ zIndex: 10 - lb.tier, text: new Text({
    text: lb.look === 'r1' ? lb.text.toUpperCase() : lb.text, fill: new Fill({ color: KIND_COLOR[lb.kind ?? ''] ?? color }), stroke: LABEL_HALO,
    font: `${italic ? 'italic ' : ''}${weight} ${size + grow * s}px ${FONT}`,
    // a place's name just under its marker (which grows with the zoom); a region's centred on its spot
    textBaseline: lb.zoom ? 'middle' : 'top', offsetY: lb.zoom ? 0 : 11 * s + 1,
  }) });
}
// Places close together would print their names on top of each other: OpenLayers leaves out a name that overlaps
// one of a bigger tier (a higher zIndex), or an earlier one of its own.
function labelStyle(f: FeatureLike, resolution: number): Style | undefined {
  const lb = f.get('label') as Label;
  const z = zoomOf(resolution);
  if (lb.zoom ? !(z >= lb.zoom[0] && z < lb.zoom[1]) : z < LABEL_ZOOM[lb.tier - 1]) return undefined;
  const s = scaleAt(z);
  lb.styles ??= {};
  lb.styles[s] ??= makeStyle(lb, s);
  return lb.styles[s];
}
const labelSource = new VectorSource();
map.addLayer(new VectorLayer({ source: labelSource, declutter: true, zIndex: 5, style: labelStyle }));

const feature = (position: { x: number; z: number }, label: Label) => new Feature({ geometry: new Point(toXY(position)), label });
// spoiler-free: a place not visited or found yet keeps its name to itself
const isSecret = (cat: Cat, i: number) => mystery.value && !progress.value?.done[cat.key]?.[i] && !progress.value?.found?.[cat.key]?.[i];
function catLabels(cat: Cat): Feature[] {
  const tier = GAME.labelCats[cat.key];
  if (!tier) return [];
  return placesOf(data.value, cat).flatMap((o, i) => {
    const n = typeof tier === 'function' ? tier(o) : tier;
    // only on its own layer, like the markers
    const hiddenHere = layerOfPlace(o) !== layer.value || isSecret(cat, i) || beyondTowers(cat.key, i, o);
    if (!n || !o.display_name || hiddenHere) return [];
    return [feature(o.position, { text: tData(o.display_name), tier: n, look: `t${n}` })];
  });
}
const placeLabels = (): Feature[] => CATS.flatMap(catLabels);
const regionLabel = (r: Region) => feature(r.position, {
  text: r.name, kind: r.kind, zoom: REGION_ZOOM[r.level] ?? REGION_ZOOM[4], tier: r.level === 1 ? 0 : 5,
  look: r.level === 1 ? 'r1' : r.level === 2 ? 'r2' : 'region',
});

const namesOff = computed(() => hidden.value.has(NAMES)); // (not drawn again for any other layer switched)
export const drawLabels = () => effect(() => {
  labelSource.clear();
  if (!data.value || namesOff.value) return;
  const regions = (data.value.region_names ?? []).filter((r) => !inBlueprint(r));
  labelSource.addFeatures([...placeLabels(), ...regions.map(regionLabel)]);
});
