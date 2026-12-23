// The OpenLayers map in #map, and its view: made again once the tiles say how far in it can zoom (tiles.ts).
import OlMap from 'ol/Map.js';
import View from 'ol/View.js';
import { defaults as defaultControls } from 'ol/control/defaults.js';
import { buffer } from 'ol/extent.js';
import { defaults as defaultInteractions } from 'ol/interaction/defaults.js';
import Projection from 'ol/proj/Projection.js';
import { firstResolution, resOf, scaleAt, SIZE, type XY, zoomOf } from '../coords.ts';

const ZOOM_MIN = -1.5;
const BOUNDS = [0, -SIZE, SIZE, 0];
const ROOM_AROUND = 0.2; // how far past the map's edge it can be dragged, of its size
export const PROJ = new Projection({ code: 'hyrule', units: 'pixels', extent: BOUNDS });

export const makeView = (maxZoom: number, center: XY = [SIZE / 2, -SIZE / 2], resolution = resOf(ZOOM_MIN)): View => new View({
  projection: PROJ, center, resolution, maxResolution: resOf(ZOOM_MIN), minResolution: resOf(maxZoom),
  constrainResolution: false, enableRotation: false, extent: buffer(BOUNDS, SIZE * ROOM_AROUND), showFullExtent: true,
});
// Every tile on screen asked for at once, as the app serves them itself and quickly (OpenLayers' default is 16 at a
// time, more between frames: the map took a second longer to fill).
const MAX_TILES_LOADING = 128;
export const map = new OlMap({
  target: 'map', view: makeView(3), maxTilesLoading: MAX_TILES_LOADING,
  controls: defaultControls({ attribution: false, rotate: false }),
  interactions: defaultInteractions({ altShiftDragRotate: false, pinchRotate: false }),
});
map.getView().setResolution(firstResolution(map.getSize()?.[1] ?? SIZE));
export const mapEl = map.getTargetElement() as HTMLElement;
export const viewport = map.getViewport() as HTMLElement; // (made with the map: always there)
export const view = (): View => map.getView();
export const getZoom = (): number => zoomOf(view().getResolution() ?? 1);
export const iconScale = (): number => scaleAt(getZoom());
export const pixelOf = (xy: number[]): number[] => map.getPixelFromCoordinate(xy);
export const flyTo = (xy: XY, z: number, seconds: number): void =>
  view().animate({ center: xy, resolution: resOf(z), duration: seconds * 1000 });
export function panBy([dx, dy]: number[], ms: number): void {
  const res = view().getResolution() ?? 1;
  const [x, y] = view().getCenter() ?? [0, 0];
  view().animate({ center: [x - dx * res, y + dy * res], duration: ms });
}

// What Leaflet called zoomend and dragstart / dragend: OpenLayers says moveend after every move and pointerdrag at
// every step of a drag.
export const onZoomEnd: ((z: number) => void)[] = [];
export const onDragStart: (() => void)[] = [];
export const onDragEnd: (() => void)[] = [];
let endZoom: number | null = null;
let dragging = false;
map.on('moveend', () => {
  if (dragging) {
    dragging = false;
    for (const f of onDragEnd) f();
  }
  const z = getZoom();
  if (z === endZoom) return;
  endZoom = z;
  for (const f of onZoomEnd) f(z);
});
map.on('pointerdrag', () => {
  if (dragging) return;
  dragging = true;
  for (const f of onDragStart) f();
});
// (style.css: the live arrow's glide is off while the map moves, so it doesn't trail behind during a fly or zoom)
map.on('movestart', () => mapEl.classList.add('map-moving'));
map.on('moveend', () => mapEl.classList.remove('map-moving'));
export const FONT = getComputedStyle(document.body).fontFamily;
