// Several markers on one spot: one list, a row per marker that opens to its details; hovering or opening a row lights
// its marker up on the map.
import { useState } from 'preact/hooks';
import { t } from '../i18n.ts';
import { lightMarker } from './highlight.ts';
import type { Item, Stackable } from './items.ts';
import { PlaceActions } from './PlaceActions.tsx';

// Rows that would read the same (two chests, two Koroks of one puzzle type) get a word after the name: the kind when
// the look-alikes are different kinds of thing, else the note (a chest's contents, a Korok's height), else a number.
export function stackQualifiers(ms: Stackable[]): string[] {
  const out = ms.map(() => '');
  const groups = new Map<string, number[]>();
  ms.forEach((m, i) => groups.set(m.name, [...(groups.get(m.name) ?? []), i]));
  for (const g of groups.values()) {
    if (g.length < 2) continue;
    const kinds = new Set(g.map((i) => ms[i].kind ?? ''));
    for (const i of g) out[i] = (kinds.size > 1 ? ms[i].kind : ms[i].note) ?? '';
    const seen = new Map<string, number>();
    for (const i of g) seen.set(out[i], (seen.get(out[i]) ?? 0) + 1);
    const n = new Map<string, number>();
    for (const i of g.filter((i) => (seen.get(out[i]) ?? 0) > 1)) {
      n.set(out[i], (n.get(out[i]) ?? 0) + 1);
      out[i] = `${out[i]} #${n.get(out[i])}`.trim();
    }
  }
  return out;
}

export function StackList({ ms }: { ms: Item[] }) {
  const [open, setOpen] = useState(-1);
  const sts = ms.map((m) => m.st as Stackable);
  const qual = stackQualifiers(sts);
  const toggle = (i: number) => (e: Event) => {
    const now = (e.currentTarget as HTMLDetailsElement).open;
    if (now) setOpen(i);
    else if (open === i) setOpen(-1);
    lightMarker(now ? ms[i] : open === i || open < 0 ? null : ms[open]);
  };
  return (
    <div class="pop stack" onMouseLeave={() => lightMarker(open >= 0 ? ms[open] : null)}>
      <h3>{t('stack.title', { n: ms.length })}</h3>
      {sts.map((st, i) => (
        <details key={i} open={open === i} onToggle={toggle(i)}>
          <summary onMouseEnter={() => lightMarker(ms[i])}>
            <span class="si">{st.icon}</span>
            <span class="nm">{st.name}{qual[i] && <> <span class="nq">· {qual[i]}</span></>}</span>
            {st.st && <i class={`sd ${st.st}`} />}
          </summary>
          <div class="sb">{open === i && <>{st.body()}<PlaceActions st={st} /></>}</div>
        </details>
      ))}
    </div>
  );
}
