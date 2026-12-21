// The opened towers' masks laid over a layer's uncovered tiles (reveal.ts): drawn with destination-in after the tiles,
// they keep the map only where a tower has uncovered it, and the blueprint layer under it shows everywhere else.
import { effect } from '@preact/signals';
import type TileLayer from 'ol/layer/Tile.js';
import { getRenderPixel } from 'ol/render.js';
import type RenderEvent from 'ol/render/Event.js';
import { openedTowers, revealing, toAlpha } from '../reveal.ts';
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

function paint(ctx: CanvasRenderingContext2D, masks: HTMLImageElement[]): void {
  const { width, height } = ctx.canvas;
  ctx.globalCompositeOperation = 'lighter';
  for (const img of masks) ctx.drawImage(img, 0, 0, width, height);
  const px = ctx.getImageData(0, 0, width, height);
  toAlpha(px.data);
  ctx.putImageData(px, 0, 0);
}

// all the masks in one, see-through where none of them uncovers the map (all of it, for none)
function compose(masks: HTMLImageElement[]): HTMLCanvasElement {
  const canvas = sizedLike(masks[0]);
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  if (ctx && masks.length) paint(ctx, masks);
  return canvas;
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
      this.canvas = null;
      return true;
    }
    this.canvas ??= compose([]); // the blueprint only, while the masks load
    const images = (await Promise.all(towers.map((t) => this.image(t)))).filter((i) => i !== null);
    if (ask !== this.asked) return false;
    this.canvas = compose(images);
    return true;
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

export function clipToTowers(tiles: TileLayer, masks: Masks): void {
  const mask = new TowerMask(masks);
  tiles.on('postrender', (e) => mask.clip(e));
  effect(() => {
    const towers = revealing(masks.layer) ? openedTowers() : null;
    void mask.show(towers).then((current) => current && tiles.changed());
  });
}
