import { expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

const CSS = readFileSync(join(import.meta.dir, 'style.css'), 'utf-8');
const HOVER_ONLY = /^@media \(hover: hover\) \{.*\}\s*$/;

test('hover styles apply only where there is a mouse, so a tapped row or marker does not stay lit on a touch screen', () => {
  const unguarded = CSS.split('\n').filter((line) => line.includes(':hover') && !HOVER_ONLY.test(line));

  expect(unguarded).toEqual([]);
});

test('on a touch screen the controls are finger-sized and text fields do not make iOS zoom in', () => {
  const touch = CSS.slice(CSS.indexOf('@media (pointer: coarse)'));

  expect([touch.includes('min-height: 44px'), touch.includes('font-size: 16px')]).toEqual([true, true]);
});

test('Link keeps a line between it and the button before it, and none when it stands alone (the phone has no Play)', () => {
  const divider = CSS.split('\n').filter((line) => line.includes('.find-link') && line.includes('border-left'));

  expect(divider).toEqual([expect.stringContaining('* + .find-link')]);
});

test("every tick box is in the app's colour, not the browser's blue", () => {
  expect(CSS).toContain('input[type="checkbox"] { accent-color: var(--accent); }');
});

test("the button to the other game is always on its own line under the game's name, DLC label or not", () => {
  const line = CSS.split('\n').find((l) => l.startsWith('.game-line {'));

  expect(line).toContain('flex-direction: column');
  expect(line).toContain('align-items: flex-start');
});
