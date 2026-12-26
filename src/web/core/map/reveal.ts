// The towers' masks or the light laid with destination-in after a layer's tiles: the map shows only where uncovered, the
// blueprint (or the dark) elsewhere. The laid mask also goes to reveal.ts, which keeps the places there off the map.
import { computed, effect, type ReadonlySignal, untracked } from '@preact/signals';
import type TileLayer from 'ol/layer/Tile.js';
import { getRenderPixel } from 'ol/render.js';
import type RenderEvent from 'ol/render/Event.js';
import { toXY } from '../coords.ts';
import { litAlpha, MASK } from '../depthsmask.ts';
import { lightBalls, lightKey, openedTowers, revealing, uncovered } from '../reveal.ts';
import type { Laid } from './maskpaint.ts';
import type { MaskComposer } from './workercomposer.ts';
import { map } from './view.ts';

interface Masks {
  layer: string;
  area: number[]; // the map units the masks cover: [left, bottom, right, top]
  lay: (keys: string[]) => Promise<Laid>;
}
interface TowerMasks extends Omit<Masks, 'lay'> {
  url: (tower: string) => string;
}

function seeThrough(): HTMLCanvasElement {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 1;
  return canvas;
}

class LaidMask {
  private cover: CanvasImageSource | null = null; // null: the whole map shows
  private asked = 0;

  constructor(private masks: Masks) {}

  async show(keys: string[] | null): Promise<boolean> {
    const ask = ++this.asked;
    if (!keys) {
      this.lay(null);
      return true;
    }
    this.cover ??= seeThrough();
    const laid = await this.masks.lay(keys);
    if (ask !== this.asked) return false;
    this.lay(laid);
    return true;
  }

  private lay(laid: Laid | null): void {
    this.cover = laid && (laid.image ?? seeThrough());
    const { [this.masks.layer]: _, ...others } = uncovered.peek();
    const area = laid?.alpha && { alpha: laid.alpha, width: laid.width, height: laid.height, extent: this.masks.area };
    uncovered.value = area ? { ...others, [this.masks.layer]: area } : others;
  }

  clip(e: RenderEvent): void {
    const ctx = e.context as CanvasRenderingContext2D | undefined;
    if (!this.cover || !ctx) return;
    const [left, bottom, right, top] = this.masks.area;
    const [x0, y0] = getRenderPixel(e, map.getPixelFromCoordinate([left, top]));
    const [x1, y1] = getRenderPixel(e, map.getPixelFromCoordinate([right, bottom]));
    ctx.save();
    ctx.globalCompositeOperation = 'destination-in';
    ctx.drawImage(this.cover, x0, y0, x1 - x0, y1 - y0);
    ctx.restore();
  }
}

const KEY_SEP = '\n';
// the opened towers as one string, which a computed sees is the same: every save read is a new list
const towersOf = (layer: string) => computed(() => (revealing(layer) ? openedTowers().join(KEY_SEP) : null));

function clipTo(tiles: TileLayer, masks: Masks, keys: ReadonlySignal<string | null>): void {
  const mask = new LaidMask(masks);
  tiles.on('postrender', (e) => mask.clip(e));
  effect(() => {
    const names = keys.value;
    // untracked: laying reads the save, and only `keys` says when to lay again
    const shown = untracked(() => mask.show(names === null ? null : names.split(KEY_SEP).filter(Boolean)));
    void shown.then((current) => current && tiles.changed());
  });
}

export function clipToTowers(tiles: TileLayer, { url, ...masks }: TowerMasks, composer: MaskComposer): void {
  clipTo(tiles, { ...masks, lay: (towers) => composer.lay(towers.map(url)) }, towersOf(masks.layer));
}

function paintLight(alpha: Uint8ClampedArray): HTMLCanvasElement | null {
  const canvas = Object.assign(document.createElement('canvas'), { width: MASK.width, height: MASK.height });
  const ctx = canvas.getContext('2d');
  if (!ctx) return null;
  const px = ctx.createImageData(MASK.width, MASK.height);
  px.data.fill(255);
  alpha.forEach((a, i) => (px.data[i * 4 + 3] = a));
  ctx.putImageData(px, 0, 0);
  return canvas;
}

const [left, top] = toXY({ x: MASK.left, z: MASK.top });
const [right, bottom] = toXY({ x: MASK.left + MASK.width * MASK.metres, z: MASK.top + MASK.height * MASK.metres });
async function laidLight(): Promise<Laid> {
  const alpha = litAlpha(lightBalls());
  return { image: paintLight(alpha), width: MASK.width, height: MASK.height, alpha };
}

export function clipToLight(tiles: TileLayer, layer: string): void {
  const key = computed(() => (revealing(layer) ? lightKey() : null));
  clipTo(tiles, { layer, area: [left, bottom, right, top], lay: laidLight }, key);
}
