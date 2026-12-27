// The towers' masks or the light laid with destination-in after a layer's tiles: the map shows only where uncovered, the
// blueprint (or the dark) elsewhere. The laid mask also goes to reveal.ts, which keeps the places there off the map.
import { computed, effect, type ReadonlySignal, untracked } from '@preact/signals';
import type TileLayer from 'ol/layer/Tile.js';
import { getRenderPixel } from 'ol/render.js';
import type RenderEvent from 'ol/render/Event.js';
import { toXY } from '../coords.ts';
import { MASK } from '../depthsmask.ts';
import { lightBalls, lightKey, openedTowers, revealing, uncovered } from '../reveal.ts';
import { progress } from '../state.ts';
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

  hide(): void {
    this.cover ??= seeThrough();
  }

  async show(keys: string[] | null): Promise<boolean> {
    const ask = ++this.asked;
    if (!keys) {
      this.lay(null);
      return true;
    }
    this.hide();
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
// one string a computed sees is the same; null: the whole map shows; undefined: no save yet, all of it hidden
type Keys = ReadonlySignal<string | null | undefined>;
const keysOf = (layer: string, key: () => string): Keys =>
  computed(() => (!revealing(layer) ? null : progress.value ? key() : undefined));

function clipTo(tiles: TileLayer, masks: Masks, keys: Keys): void {
  const mask = new LaidMask(masks);
  tiles.on('postrender', (e) => mask.clip(e));
  effect(() => {
    const names = keys.value;
    if (names === undefined) return mask.hide();
    // untracked: laying reads the save, and only `keys` says when to lay again
    const shown = untracked(() => mask.show(names === null ? null : names.split(KEY_SEP).filter(Boolean)));
    void shown.then((current) => current && tiles.changed());
  });
}

export function clipToTowers(tiles: TileLayer, { url, ...masks }: TowerMasks, composer: MaskComposer): void {
  clipTo(tiles, { ...masks, lay: (towers) => composer.lay(towers.map(url)) }, keysOf(masks.layer, () => openedTowers().join(KEY_SEP)));
}

const [left, top] = toXY({ x: MASK.left, z: MASK.top });
const [right, bottom] = toXY({ x: MASK.left + MASK.width * MASK.metres, z: MASK.top + MASK.height * MASK.metres });
export function clipToLight(tiles: TileLayer, layer: string, composer: MaskComposer): void {
  clipTo(tiles, { layer, area: [left, bottom, right, top], lay: () => composer.light(lightBalls()) }, keysOf(layer, lightKey));
}
