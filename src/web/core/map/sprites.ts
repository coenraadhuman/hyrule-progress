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

// where to draw on the sheet: a cell's centre, or a spot near it
interface Pen {
  ctx: CanvasRenderingContext2D;
  cx: number;
  cy: number;
}
function disc({ ctx, cx, cy }: Pen, r: number, color: string) {
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, 2 * Math.PI);
  ctx.fillStyle = color;
  ctx.fill();
}
function write({ ctx, cx, cy }: Pen, text: string, font: string) {
  ctx.font = font;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(text, cx, cy);
}
function drawBadge(pen: Pen, done: boolean) {
  const k = SPRITE_ICON / BADGE_PX;
  const at = { ...pen, cx: pen.cx + SPRITE_ICON / 2 - 2 * k, cy: pen.cy + SPRITE_ICON / 2 - 2 * k };
  disc(at, 6 * k, done ? DONE_COLOR : FOUND_COLOR);
  pen.ctx.fillStyle = '#0b1a0b';
  write({ ...at, cy: done ? at.cy + 0.5 * k : at.cy - 2 * k }, done ? '✓' : '…', `700 ${(done ? 9 : 10) * k}px system-ui, sans-serif`);
}
function drawIcon(pen: Pen, im: HTMLImageElement | null, kind: string) {
  const { ctx, cx, cy } = pen;
  const s = SPRITE_ICON;
  if (im) {
    ctx.globalAlpha = kind === 'done' ? DONE_FADE : 1;
    ctx.drawImage(im, cx - s / 2, cy - s / 2, s, s);
    ctx.globalAlpha = 1;
  }
  if (kind !== 'plain') drawBadge(pen, kind === 'done');
}
function drawUnk(pen: Pen, r: number) {
  const { ctx } = pen;
  disc(pen, r - 2, '#3a3f46');
  ctx.lineWidth = (1.5 * r) / 10;
  ctx.strokeStyle = '#c9c2ae';
  ctx.stroke();
  ctx.fillStyle = '#f1ead6';
  write({ ...pen, cy: pen.cy + r / 10 }, '?', `800 ${Math.round(r * 1.25)}px system-ui, sans-serif`);
}

const cellsOf = (icons: string[]) => [...icons.flatMap((i) => KINDS.map((k) => `${i}|${k}`)), '?'];
function blankSheet(cells: number): CanvasRenderingContext2D {
  const cv = document.createElement('canvas');
  cv.width = SPRITE * SPRITE_COLS;
  cv.height = SPRITE * Math.ceil(cells / SPRITE_COLS);
  return cv.getContext('2d') as CanvasRenderingContext2D;
}
// the n-th cell's spot on the sheet, kept for the markers
function placeCell(ctx: CanvasRenderingContext2D, cell: string, n: number): Pen {
  const x = (n % SPRITE_COLS) * SPRITE;
  const y = Math.floor(n / SPRITE_COLS) * SPRITE;
  sprites.at[cell] = [x, y];
  return { ctx, cx: x + SPRITE / 2, cy: y + SPRITE / 2 };
}
function drawCell(pen: Pen, cell: string, imageOf: (icon: string) => HTMLImageElement | null) {
  const [icon, kind] = cell.split('|');
  if (cell === '?') drawUnk(pen, SPRITE_ICON / 2);
  else drawIcon(pen, imageOf(icon), kind);
}

export async function buildSprites(): Promise<void> {
  const icons = [...new Set(CATS.map((c) => c.icon))];
  const images = await Promise.all(icons.map((i) => loadImage(iconSrc(i))));
  const cells = cellsOf(icons);
  const ctx = blankSheet(cells.length);
  cells.forEach((cell, n) => drawCell(placeCell(ctx, cell, n), cell, (icon) => images[icons.indexOf(icon)]));
  sprites.canvas = ctx.canvas;
  sprites.url = ctx.canvas.toDataURL();
  spritesReady.value++;
}
export const cellAt = (cell: string): [number, number] => sprites.at[cell] ?? sprites.at['?'];
// a picture from the sprite sheet at `px` pixels across
export const spritePicture = (cell: string) => (px: number) =>
  new Icon({ img: sprites.canvas, size: [SPRITE, SPRITE], offset: cellAt(cell), scale: px / SPRITE_ICON });
