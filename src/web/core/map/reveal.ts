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

type Mask = ImageBitmap;

const PNG_SIZE = [16, 24]; // where a PNG gives its width and height (IHDR)

// a mask no wider than the composed one, decoded and shrunk in one go: shrinking it again once decoded took seconds
async function sizeFor(png: Blob): Promise<ImageBitmapOptions> {
  const head = new DataView(await png.slice(...PNG_SIZE).arrayBuffer());
  const [width, height] = [head.getUint32(0), head.getUint32(4)];
  const scale = Math.min(1, MASK_WIDTH / width);
  return { resizeWidth: Math.round(width * scale), resizeHeight: Math.round(height * scale), resizeQuality: 'low' };
}

async function loadMask(url: string): Promise<Mask | null> {
  const answer = await fetch(url);
  if (!answer.ok) return null;
  const png = await answer.blob();
  return createImageBitmap(png, await sizeFor(png));
}

function sizedLike(mask: Mask | undefined): HTMLCanvasElement {
  const canvas = document.createElement('canvas');
  canvas.width = mask?.width ?? 1;
  canvas.height = mask?.height ?? 1;
  return canvas;
}

// the alpha of each pixel painted
function paint(ctx: CanvasRenderingContext2D, masks: Mask[]): Uint8ClampedArray {
  const { width, height } = ctx.canvas;
  ctx.globalCompositeOperation = 'lighter';
  for (const img of masks) ctx.drawImage(img, 0, 0, width, height);
  const px = ctx.getImageData(0, 0, width, height);
  const alpha = toAlpha(px.data);
  ctx.putImageData(px, 0, 0);
  return alpha;
}

interface Laid {
  canvas: HTMLCanvasElement;
  alpha?: Uint8ClampedArray; // none: the browser couldn't paint it
}
// all the masks in one, see-through where none of them uncovers the map (all of it, for none)
function compose(masks: Mask[]): Laid {
  const canvas = sizedLike(masks[0]);
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  if (!masks.length) return { canvas, alpha: new Uint8ClampedArray(1) };
  return { canvas, alpha: ctx ? paint(ctx, masks) : undefined };
}

class TowerMask {
  private images = new Map<string, Promise<Mask | null>>();
  private canvas: HTMLCanvasElement | null = null; // null: the whole map shows
  private asked = 0;

  constructor(private masks: Masks) {}

  private image(tower: string): Promise<Mask | null> {
    if (!this.images.has(tower)) this.images.set(tower, loadMask(this.masks.url(tower)).catch(() => null));
    return this.images.get(tower) as Promise<Mask | null>;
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
