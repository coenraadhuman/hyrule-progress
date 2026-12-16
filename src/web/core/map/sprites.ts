// All collectible markers (icons and ? alike) are drawn by the GPU (a WebGL layer, markers.ts), each a picture from
// one sprite sheet made here from the icons: every icon as it is, faded with a ✓ badge when done, and with a …
// badge when found, plus the ? of spoiler-free mode.
import { signal } from '@preact/signals';
import Icon from 'ol/style/Icon.js';
import { CATS } from '../cats.ts';
import { iconSrc } from '../icons.ts';

export const SPRITE = 64; // a picture's cell
export const SPRITE_ICON = 48; // the icon in it
const SPRITE_COLS = 16;
const KINDS = ['plain', 'done', 'found'];
const BADGE_PX = 24; // the badge was drawn for a 24 px icon
const DONE_FADE = 0.5;
export const sprites = { canvas: document.createElement('canvas'), at: {} as Record<string, [number, number]>, url: '' };
export const spritesReady = signal(0); // how many times the sheet was made: the marker layer is made again with it
const DONE_COLOR = getComputedStyle(document.documentElement).getPropertyValue('--done').trim() || '#7ccf7a';
const FOUND_COLOR = '#6fd3c2';

const loadImage = (src: string) => new Promise<HTMLImageElement | null>((ok) => {
  const im = new Image();
  im.onload = () => ok(im);
  im.onerror = () => ok(null);
  im.src = src;
});

function drawBadge(ctx: CanvasRenderingContext2D, cx: number, cy: number, done: boolean) {
  const k = SPRITE_ICON / BADGE_PX;
  const bx = cx + SPRITE_ICON / 2 - 2 * k;
  const by = cy + SPRITE_ICON / 2 - 2 * k;
  ctx.beginPath();
  ctx.arc(bx, by, 6 * k, 0, 2 * Math.PI);
  ctx.fillStyle = done ? DONE_COLOR : FOUND_COLOR;
  ctx.fill();
  ctx.fillStyle = '#0b1a0b';
  ctx.font = `700 ${(done ? 9 : 10) * k}px system-ui, sans-serif`;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(done ? '✓' : '…', bx, done ? by + 0.5 * k : by - 2 * k);
}
function drawIcon(ctx: CanvasRenderingContext2D, im: HTMLImageElement | null, cx: number, cy: number, kind: string) {
  const s = SPRITE_ICON;
  if (im) {
    ctx.globalAlpha = kind === 'done' ? DONE_FADE : 1;
    ctx.drawImage(im, cx - s / 2, cy - s / 2, s, s);
    ctx.globalAlpha = 1;
  }
  if (kind !== 'plain') drawBadge(ctx, cx, cy, kind === 'done');
}
function drawUnk(ctx: CanvasRenderingContext2D, cx: number, cy: number, r: number) {
  ctx.beginPath();
  ctx.arc(cx, cy, r - 2, 0, 2 * Math.PI);
  ctx.fillStyle = '#3a3f46';
  ctx.fill();
  ctx.lineWidth = (1.5 * r) / 10;
  ctx.strokeStyle = '#c9c2ae';
  ctx.stroke();
  ctx.fillStyle = '#f1ead6';
  ctx.font = `800 ${Math.round(r * 1.25)}px system-ui, sans-serif`;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText('?', cx, cy + r / 10);
}

export async function buildSprites(): Promise<void> {
  const icons = [...new Set(CATS.map((c) => c.icon))];
  const images = await Promise.all(icons.map((i) => loadImage(iconSrc(i))));
  const cells = [...icons.flatMap((i) => KINDS.map((k) => `${i}|${k}`)), '?'];
  const cv = document.createElement('canvas');
  cv.width = SPRITE * SPRITE_COLS;
  cv.height = SPRITE * Math.ceil(cells.length / SPRITE_COLS);
  const ctx = cv.getContext('2d') as CanvasRenderingContext2D;
  cells.forEach((cell, n) => {
    const x = (n % SPRITE_COLS) * SPRITE;
    const y = Math.floor(n / SPRITE_COLS) * SPRITE;
    sprites.at[cell] = [x, y];
    const [icon, kind] = cell.split('|');
    if (cell === '?') drawUnk(ctx, x + SPRITE / 2, y + SPRITE / 2, SPRITE_ICON / 2);
    else drawIcon(ctx, images[icons.indexOf(icon)], x + SPRITE / 2, y + SPRITE / 2, kind);
  });
  sprites.canvas = cv;
  sprites.url = cv.toDataURL();
  spritesReady.value++;
}
export const cellAt = (cell: string): [number, number] => sprites.at[cell] ?? sprites.at['?'];
// a picture from the sprite sheet at `px` pixels across
export const spritePicture = (cell: string) => (px: number) =>
  new Icon({ img: sprites.canvas, size: [SPRITE, SPRITE], offset: cellAt(cell), scale: px / SPRITE_ICON });
