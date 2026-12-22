// The opened towers' masks laid over a layer's uncovered tiles (reveal.ts): drawn with destination-in after the tiles,
// they keep the map only where a tower has uncovered it, and the blueprint layer under it shows everywhere else. Each
// layer's laid masks also go to reveal.ts, which keeps the places there off the map.
import { computed, effect } from '@preact/signals';
import type TileLayer from 'ol/layer/Tile.js';
import { getRenderPixel } from 'ol/render.js';
import type RenderEvent from 'ol/render/Event.js';
import { openedTowers, revealing, uncovered } from '../reveal.ts';
import type { Laid } from './maskpaint.ts';
import type { MaskComposer } from './workercomposer.ts';
import { map } from './view.ts';

interface Masks {
  layer: string;
  area: number[]; // the map units the masks cover: [left, bottom, right, top]
  url: (tower: string) => string;
}

function seeThrough(): HTMLCanvasElement {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 1;
  return canvas;
}

class TowerMask {
  private cover: CanvasImageSource | null = null; // null: the whole map shows
  private asked = 0;

  constructor(
    private masks: Masks,
    private composer: MaskComposer,
  ) {}

  async show(towers: string[] | null): Promise<boolean> {
    const ask = ++this.asked;
    if (!towers) {
      this.lay(null);
      return true;
    }
    this.cover ??= seeThrough();
    const laid = await this.composer.lay(towers.map(this.masks.url));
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

const TOWER_SEP = '\n';
// the opened towers as one string, which a computed sees is the same: every save read is a new list
const towersOf = (layer: string) => computed(() => (revealing(layer) ? openedTowers().join(TOWER_SEP) : null));

export function clipToTowers(tiles: TileLayer, masks: Masks, composer: MaskComposer): void {
  const mask = new TowerMask(masks, composer);
  const towers = towersOf(masks.layer);
  tiles.on('postrender', (e) => mask.clip(e));
  effect(() => {
    const names = towers.value;
    void mask.show(names === null ? null : names.split(TOWER_SEP).filter(Boolean)).then((current) => current && tiles.changed());
  });
}
