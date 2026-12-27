// Kept apart from the page (no DOM, no signals), so the mask worker (maskworker.ts) can lay the masks off its thread.
import { type Ball, litAlpha, MASK } from '../depthsmask.ts';

const MASK_WIDTH = 1800; // px across the laid masks: soft edges at any zoom, and quick to lay
const PNG_SIZE = [16, 24]; // where a PNG gives its width and height (IHDR)
const RGBA = 4;

type Canvas = OffscreenCanvas | HTMLCanvasElement;
type Context = OffscreenCanvasRenderingContext2D | CanvasRenderingContext2D;

export interface Laid {
  image: CanvasImageSource | null; // the masks in one, see-through where none uncovers the map (null: nowhere)
  width: number;
  height: number;
  alpha?: Uint8ClampedArray; // what they let through, a value a pixel, row by row (none: the browser couldn't paint)
}
const nothing = (): Laid => ({ image: null, width: 1, height: 1, alpha: new Uint8ClampedArray(1) });

// a mask's white turned into its alpha, which also comes back on its own
function toAlpha(px: Uint8ClampedArray): Uint8ClampedArray {
  const alpha = new Uint8ClampedArray(px.length / RGBA);
  for (let i = 0; i < alpha.length; i++) {
    const at = i * RGBA;
    alpha[i] = px[at + 3] = px[at];
    px[at] = px[at + 1] = px[at + 2] = 255;
  }
  return alpha;
}

// a mask no wider than the laid ones, decoded and shrunk in one go: shrinking it again once decoded took seconds
async function sizeFor(png: Blob): Promise<ImageBitmapOptions> {
  const head = new DataView(await png.slice(...PNG_SIZE).arrayBuffer());
  const [width, height] = [head.getUint32(0), head.getUint32(4)];
  const scale = Math.min(1, MASK_WIDTH / width);
  return { resizeWidth: Math.round(width * scale), resizeHeight: Math.round(height * scale), resizeQuality: 'low' };
}

async function loadMask(url: string): Promise<ImageBitmap | null> {
  const answer = await fetch(url);
  if (!answer.ok) return null;
  const png = await answer.blob();
  return createImageBitmap(png, await sizeFor(png));
}

function paint(ctx: Context, masks: ImageBitmap[]): Uint8ClampedArray {
  const { width, height } = ctx.canvas;
  ctx.globalCompositeOperation = 'lighter';
  for (const img of masks) ctx.drawImage(img, 0, 0, width, height);
  const px = ctx.getImageData(0, 0, width, height);
  const alpha = toAlpha(px.data);
  ctx.putImageData(px, 0, 0);
  return alpha;
}

function paintLight(ctx: Context, alpha: Uint8ClampedArray): void {
  const px = ctx.createImageData(MASK.width, MASK.height);
  px.data.fill(255);
  for (let i = 0; i < alpha.length; i++) px.data[i * RGBA + 3] = alpha[i];
  ctx.putImageData(px, 0, 0);
}

export class MaskPainter {
  private images = new Map<string, Promise<ImageBitmap | null>>();

  constructor(
    private canvasOf: (width: number, height: number) => Canvas,
    private load: (url: string) => Promise<ImageBitmap | null> = loadMask,
  ) {}

  private image(url: string): Promise<ImageBitmap | null> {
    if (!this.images.has(url)) this.images.set(url, this.load(url).catch(() => null));
    return this.images.get(url) as Promise<ImageBitmap | null>;
  }

  async lay(urls: string[]): Promise<Laid> {
    const masks = (await Promise.all(urls.map((url) => this.image(url)))).filter((m) => m !== null);
    if (!masks.length) return nothing();
    const { width, height } = masks[0];
    const canvas = this.canvasOf(width, height);
    const ctx = canvas.getContext('2d', { willReadFrequently: true }) as Context | null;
    if (!ctx) return { image: null, width, height };
    return { image: canvas, width, height, alpha: paint(ctx, masks) };
  }

  async light(balls: Ball[]): Promise<Laid> {
    const alpha = litAlpha(balls);
    const canvas = this.canvasOf(MASK.width, MASK.height);
    const ctx = canvas.getContext('2d') as Context | null;
    if (ctx) paintLight(ctx, alpha);
    return { image: ctx && canvas, width: MASK.width, height: MASK.height, alpha };
  }
}
