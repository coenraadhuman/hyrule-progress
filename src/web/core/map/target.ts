// The target on the map: its pin, and a dashed line from Link while he's on the layer shown.
import { effect } from '@preact/signals';
import Overlay from 'ol/Overlay.js';
import VectorLayer from 'ol/layer/Vector.js';
import VectorSource from 'ol/source/Vector.js';
import { toXY } from '../coords.ts';
import { GAME } from '../game.ts';
import { playerPos } from '../live.ts';
import { layer, target } from '../state.ts';
import { line } from './paths.ts';
import { map } from './view.ts';

const LINE = { color: '#ffd23f', width: 3, opacity: 0.9, dash: [8, 7] };
const el = document.createElement('div');
el.className = 'tgt';
el.innerHTML = '<i></i>';
const pin = new Overlay({ element: el, positioning: 'center-center', stopEvent: false });
map.addOverlay(pin);
const lineSource = new VectorSource();
map.addLayer(new VectorLayer({ source: lineSource, zIndex: 4 }));

export const drawTarget = () => effect(() => {
  const tg = target.value;
  const p = playerPos.value;
  lineSource.clear();
  pin.setPosition(tg ? toXY(tg) : undefined);
  if (tg && p && GAME.layerOf(p.y) === layer.value) lineSource.addFeature(line([toXY(p), toXY(tg)], LINE.color, LINE.width, LINE.opacity, LINE.dash));
});
