// Several markers on one spot: one list, a row per marker that opens to its details; hovering or opening a row lights
// its marker up on the map.
import { useState } from 'preact/hooks';
import { t } from '../i18n.ts';
import { lightMarker } from './highlight.ts';
import type { Item, Stackable } from './items.ts';
import { PlaceActions } from './PlaceActions.tsx';
import { WithPicture } from './WithPicture.tsx';

// Rows that would read the same (two chests, two Koroks of one puzzle type) get a word after the name: the kind when
// the look-alikes are different kinds of thing, else the note (a chest's contents, a Korok's height), else a number.
function stackQualifiers(ms: Stackable[]): string[] {
  const out = ms.map(() => '');
  for (const g of lookAlikes(ms)) {
    nameApart(ms, g, out);
    numberRepeats(g, out);
  }
  return out;
}
// the rows (their indexes) sharing a name with another row
function lookAlikes(ms: Stackable[]): number[][] {
  const groups = new Map<string, number[]>();
  ms.forEach((m, i) => groups.set(m.name, [...(groups.get(m.name) ?? []), i]));
  return [...groups.values()].filter((g) => g.length >= 2);
}
function nameApart(ms: Stackable[], g: number[], out: string[]): void {
  const kinds = new Set(g.map((i) => ms[i].kind ?? ''));
  for (const i of g) out[i] = (kinds.size > 1 ? ms[i].kind : ms[i].note) ?? '';
}
function numberRepeats(g: number[], out: string[]): void {
  const seen = new Map<string, number>();
  for (const i of g) seen.set(out[i], (seen.get(out[i]) ?? 0) + 1);
  const n = new Map<string, number>();
  for (const i of g.filter((i) => (seen.get(out[i]) ?? 0) > 1)) {
    n.set(out[i], (n.get(out[i]) ?? 0) + 1);
    out[i] = `${out[i]} #${n.get(out[i])}`.trim();
  }
}

// one row open at a time; closing it lets go of its marker
function useOpenRow(ms: Item[]): [number, (i: number) => (e: Event) => void] {
  const [open, setOpen] = useState(-1);
  const toggle = (i: number) => (e: Event) => {
    const now = (e.currentTarget as HTMLDetailsElement).open;
    if (now) setOpen(i);
    else if (open === i) setOpen(-1);
    lightMarker(now ? ms[i] : open === i || open < 0 ? null : ms[open]);
  };
  return [open, toggle];
}

interface RowProps {
  m: Item;
  st: Stackable;
  qual: string;
  open: boolean;
  onToggle: (e: Event) => void;
}
function StackRow({ m, st, qual, open, onToggle }: RowProps) {
  return (
    <details open={open} onToggle={onToggle}>
      <summary onMouseEnter={() => lightMarker(m)}>
        <span class="si">{st.icon}</span>
        <span class="nm">{st.name}{qual && <> <span class="nq">· {qual}</span></>}</span>
        {st.st && <i class={`sd ${st.st}`} />}
      </summary>
      <div class="sb">{open && <WithPicture src={st.image}>{st.body()}<PlaceActions st={st} /></WithPicture>}</div>
    </details>
  );
}

export function StackList({ ms }: { ms: Item[] }) {
  const [open, toggle] = useOpenRow(ms);
  const sts = ms.map((m) => m.st as Stackable);
  const qual = stackQualifiers(sts);
  return (
    <div class="pop stack" onMouseLeave={() => lightMarker(open >= 0 ? ms[open] : null)}>
      <h3>{t('stack.title', { n: ms.length })}</h3>
      {sts.map((st, i) => <StackRow key={i} m={ms[i]} st={st} qual={qual[i]} open={open === i} onToggle={toggle(i)} />)}
    </div>
  );
}
