// The opened towers' masks laid over a layer's uncovered tiles (reveal.ts): drawn with destination-in after the tiles,
// they keep the map only where a tower has uncovered it, and the blueprint layer under it shows everywhere else. Each
// layer's laid masks also go to reveal.ts, which keeps the places there off the map.
import { computed, effect } from '@preact/signals';
import type TileLayer from 'ol/layer/Tile.js';
import { getRenderPixel } from 'ol/render.js';
import type RenderEvent from 'ol/render/Event.js';
import { openedTowers, revealing, toAlpha, uncovered } from '../reveal.ts';
import { map } from './view.ts';

const MASK_WIDTH = 1800; // px across the composed mask: soft edges at any zoom, and quick to compose

interface Masks {
  layer: string;
  area: number[]; // the map units the masks cover: [left, bottom, right, top]
  url: (tower: string) => string;
}

function loadImage(url: string): Promise<HTMLImageElement | null> {
  const img = new Image();
  img.src = url;
  return img.decode().then(() => img, () => null);
}

function sizedLike(mask: HTMLImageElement | undefined): HTMLCanvasElement {
  const canvas = document.createElement('canvas');
  const scale = mask ? Math.min(1, MASK_WIDTH / mask.naturalWidth) : 1;
  canvas.width = mask ? Math.round(mask.naturalWidth * scale) : 1;
  canvas.height = mask ? Math.round(mask.naturalHeight * scale) : 1;
  return canvas;
}

// the alpha of each pixel painted
function paint(ctx: CanvasRenderingContext2D, masks: HTMLImageElement[]): Uint8ClampedArray {
  const { width, height } = ctx.canvas;
  ctx.globalCompositeOperation = 'lighter';
  for (const img of masks) ctx.drawImage(img, 0, 0, width, height);
  const px = ctx.getImageData(0, 0, width, height);
  toAlpha(px.data);
  ctx.putImageData(px, 0, 0);
  return px.data.filter((_, i) => i % 4 === 3);
}

interface Laid {
  canvas: HTMLCanvasElement;
  alpha?: Uint8ClampedArray; // none: the browser couldn't paint it
}
// all the masks in one, see-through where none of them uncovers the map (all of it, for none)
function compose(masks: HTMLImageElement[]): Laid {
  const canvas = sizedLike(masks[0]);
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  if (!masks.length) return { canvas, alpha: new Uint8ClampedArray(1) };
  return { canvas, alpha: ctx ? paint(ctx, masks) : undefined };
}

class TowerMask {
  private images = new Map<string, Promise<HTMLImageElement | null>>();
  private canvas: HTMLCanvasElement | null = null; // null: the whole map shows
  private asked = 0;

  constructor(private masks: Masks) {}

  private image(tower: string): Promise<HTMLImageElement | null> {
    if (!this.images.has(tower)) this.images.set(tower, loadImage(this.masks.url(tower)));
    return this.images.get(tower) as Promise<HTMLImageElement | null>;
  }

  async show(towers: string[] | null): Promise<boolean> {
    const ask = ++this.asked;
    if (!towers) {
      this.lay(null);
      return true;
    }
    this.canvas ??= compose([]).canvas; // the blueprint only, while the masks load
    const images = (await Promise.all(towers.map((t) => this.image(t)))).filter((i) => i !== null);
    if (ask !== this.asked) return false;
    this.lay(compose(images));
    return true;
  }

  private lay(laid: Laid | null): void {
    this.canvas = laid?.canvas ?? null;
    const { [this.masks.layer]: _, ...others } = uncovered.peek();
    const area = laid?.alpha && { alpha: laid.alpha, width: laid.canvas.width, height: laid.canvas.height, extent: this.masks.area };
    uncovered.value = area ? { ...others, [this.masks.layer]: area } : others;
  }

  clip(e: RenderEvent): void {
    const ctx = e.context as CanvasRenderingContext2D | undefined;
    if (!this.canvas || !ctx) return;
    const [left, bottom, right, top] = this.masks.area;
    const [x0, y0] = getRenderPixel(e, map.getPixelFromCoordinate([left, top]));
    const [x1, y1] = getRenderPixel(e, map.getPixelFromCoordinate([right, bottom]));
    ctx.save();
    ctx.globalCompositeOperation = 'destination-in';
    ctx.drawImage(this.canvas, x0, y0, x1 - x0, y1 - y0);
    ctx.restore();
  }
}

const TOWER_SEP = '\n';
// the opened towers as one string, which a computed sees is the same: every save read is a new list
const towersOf = (layer: string) => computed(() => (revealing(layer) ? openedTowers().join(TOWER_SEP) : null));

export function clipToTowers(tiles: TileLayer, masks: Masks): void {
  const mask = new TowerMask(masks);
  const towers = towersOf(masks.layer);
  tiles.on('postrender', (e) => mask.clip(e));
  effect(() => {
    const names = towers.value;
    void mask.show(names === null ? null : names.split(TOWER_SEP).filter(Boolean)).then((current) => current && tiles.changed());
  });
}
