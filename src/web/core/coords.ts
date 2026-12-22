// The map is a SIZE x SIZE square of map units: the game's x and z divided by 8 around its middle, north up
// (OpenLayers' y grows up, so a point's y is minus its row). Zooms are powers of two of screen pixels per map unit
// (0: a pixel a unit, 3: 8 pixels a unit), the view's resolution being map units per pixel: zoom = -log2(resolution).
import type { Pt } from './types.ts';

export const SIZE = 1500;
export const MAP_AREA = [0, -1375, SIZE, -125];
const UNITS_PER_MAP_UNIT = 8;
export type XY = [number, number];

export const toXY = (p: { x: number; z: number }): XY => [SIZE / 2 + p.x / UNITS_PER_MAP_UNIT, -(SIZE / 2 + p.z / UNITS_PER_MAP_UNIT)];
export const fromXY = (c: number[]): { x: number; z: number } => ({ x: (c[0] - SIZE / 2) * UNITS_PER_MAP_UNIT, z: (-c[1] - SIZE / 2) * UNITS_PER_MAP_UNIT });
export const ptXY = (p: Pt): XY => toXY({ x: p[0], z: p[2] });
export const ptPos = (p: Pt) => ({ x: p[0], y: p[1], z: p[2] });
export const resOf = (z: number): number => 2 ** -z;
export const zoomOf = (resolution: number): number => -Math.log2(resolution);
// the first view: the map picture's height fills the screen's (all of it on a PC, no empty bands on an upright phone)
export const firstResolution = (screenHeight: number): number => (MAP_AREA[3] - MAP_AREA[1]) / screenHeight;
export const distance = (a: number[], b: number[]): number => Math.hypot(a[0] - b[0], a[1] - b[1]);
// the markers' size at this zoom: -1.5 (whole map) .. 5 (3 with tiles from an older version)
export const scaleAt = (z: number): number => (z <= -1 ? 0.5 : z <= 0 ? 0.65 : z <= 1 ? 0.85 : z <= 2 ? 1 : 1.15);
