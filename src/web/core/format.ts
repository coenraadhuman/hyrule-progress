// How numbers, dates and times read on the page.
import { clock, t } from './i18n.ts';

const HOUR_S = 3600;
const KM = 1000;

export function fmtTime(s: number): string {
  const h = Math.floor(s / HOUR_S);
  const m = Math.floor((s % HOUR_S) / 60);
  return h ? t('time.hm', { h, m }) : t('time.m', { m });
}
export const savedAt = (s: number, style?: Intl.DateTimeFormatOptions): string => new Date(s * 1000).toLocaleString(clock(), style);
export const savedTime = (s: number): string => new Date(s * 1000).toLocaleTimeString(clock());
export const fmtDist = (d: number): string => (d >= KM ? `${(d / KM).toFixed(1)} km` : `${Math.round(d)} m`);

export function withAlpha(hex: string, a: number): string {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  return `rgba(${r}, ${g}, ${b}, ${a})`;
}

// "x 12 · y 30 · z -40": where something is in the game
export const coords = (p: { x: number; y: number | null; z: number }): string =>
  [`x ${Math.round(p.x)}`, p.y === null || p.y === undefined ? '' : `y ${Math.round(p.y)}`, `z ${Math.round(p.z)}`].filter(Boolean).join(' · ');

// for the few words of our own that hold markup (ui/Html.tsx) and have something filled in
export const esc = (s: string): string =>
  s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c] ?? c);
