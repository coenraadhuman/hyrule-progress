import { beforeEach, expect, test } from 'bun:test';
import { fireEvent, render, screen } from '@testing-library/preact';
import { slot } from '../state.ts';
import { slots } from '../sync.ts';
import { SlotPicker } from './SlotPicker.tsx';

beforeEach(() => {
  slots.value = {
    latest: 1,
    slots: [
      { slot: 0, playtime: 600, mtime: 1 },
      { slot: 1, playtime: 7200, mtime: 2 },
      { slot: 2, playtime: 0, mtime: 3, error: 'broken' },
    ],
  };
  slot.value = 'latest';
});

const picker = () => screen.getByRole('button', { name: /slot\.label/ });
const options = () => screen.queryAllByRole('option');

test('the button says which save is shown, and the list stays shut until it is clicked', () => {
  render(<SlotPicker />);

  expect(picker().textContent).toContain('slot.latest');
  expect(options()).toHaveLength(0);
});

test('a click lists the latest save and every slot, an unreadable one greyed out, the one shown marked', () => {
  render(<SlotPicker />);

  fireEvent.click(picker());

  expect(options()).toHaveLength(4);
  expect(options()[0].getAttribute('aria-selected')).toBe('true');
  expect((options()[3] as HTMLButtonElement).disabled).toBe(true);
  expect(options()[3].textContent).toContain('slot.unreadable');
});

test('a click on a slot shows that save and shuts the list', () => {
  render(<SlotPicker />);
  fireEvent.click(picker());

  fireEvent.click(options()[1]);

  expect(slot.value).toBe('0');
  expect(options()).toHaveLength(0);
  expect(picker().textContent).toContain('slot.slot');
});

test('the arrow keys move along the list and Enter picks', () => {
  render(<SlotPicker />);
  fireEvent.click(picker());

  for (let k = 0; k < 3; k++) fireEvent.keyDown(picker(), { key: 'ArrowDown' });
  fireEvent.keyDown(picker(), { key: 'Enter' });

  expect(slot.value).toBe('1');
  expect(options()).toHaveLength(0);
});

test('Escape shuts the list and leaves the save as it was', () => {
  render(<SlotPicker />);
  fireEvent.click(picker());

  fireEvent.keyDown(picker(), { key: 'Escape' });

  expect(options()).toHaveLength(0);
  expect(slot.value).toBe('latest');
});
