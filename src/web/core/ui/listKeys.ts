// A list picked from by keyboard while the focus stays on the box or button above it: the arrow keys move the choice,
// Enter picks it (the first when none is chosen), Escape shuts the list.
import { useEffect, useState } from 'preact/hooks';

export interface ListActions<T> {
  pick: (item: T) => void;
  close: () => void;
  idOf: (item: T) => string; // the choice starts again when the first item changes
}
type Keys = Record<string, () => void>;

const listKeys = <T>(items: T[], sel: number, act: ListActions<T> & { step: (by: number) => void }): Keys => ({
  ArrowDown: () => act.step(1), ArrowUp: () => act.step(-1), Escape: act.close,
  Enter: () => { if (items.length) act.pick(items[Math.max(sel, 0)]); },
});

const onlyThese = (keys: Keys) => (e: KeyboardEvent) => {
  const run = keys[e.key];
  if (!run) return;
  e.preventDefault();
  run();
};

export function useListKeys<T>(items: T[], act: ListActions<T>) {
  const [sel, setSel] = useState(-1);
  const first = items.length ? act.idOf(items[0]) : '';
  useEffect(() => setSel(-1), [items.length, first]);
  const step = (by: number) => setSel((k) => Math.max(0, Math.min(items.length - 1, k + by)));
  return { sel, onKeyDown: onlyThese(listKeys(items, sel, { ...act, step })) };
}
