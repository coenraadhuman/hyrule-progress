// The save the map and the lists show: the latest one or one slot. A button saying which (with its play time and
// when it was saved), and under it a list of them all to pick from.
import { useState } from 'preact/hooks';
import { fmtTime } from '../format.ts';
import { locale, t } from '../i18n.ts';
import { slot } from '../state.ts';
import { type Slots, slots } from '../sync.ts';
import { useListKeys } from '../ui/listKeys.ts';

const SHORT: Intl.DateTimeFormatOptions = { dateStyle: 'short', timeStyle: 'short' };

interface Choice { value: string; title: string; when: string; off: boolean; }

const whenOf = (x: Slots['slots'][number]): string => (x.error
  ? t('slot.unreadable')
  : t('slot.when', { info: fmtTime(x.playtime), date: new Date(x.mtime * 1000).toLocaleString(locale(), SHORT) }));

function choicesOf(s: Slots): Choice[] {
  const latest = s.slots.find((x) => x.slot === s.latest);
  return [
    { value: 'latest', title: t('slot.latest', { n: s.latest ?? '–' }), when: latest ? whenOf(latest) : '', off: false },
    ...s.slots.map((x) => ({ value: String(x.slot), title: t('slot.slot', { n: x.slot }), when: whenOf(x), off: !!x.error })),
  ];
}

const Lines = ({ c }: { c: Choice }) => <><span class="name">{c.title}</span><span class="kind">{c.when}</span></>;

function Option({ c, sel, pick }: { c: Choice; sel: boolean; pick: (c: Choice) => void }) {
  return (
    <li>
      <button type="button" role="option" aria-selected={c.value === slot.value} class={sel ? 'opt on' : 'opt'} disabled={c.off}
        onMouseDown={(e) => e.preventDefault()} onClick={() => pick(c)}><Lines c={c} /></button>
    </li>
  );
}

function useSlotPicker() {
  const [open, setOpen] = useState(false);
  const choices = choicesOf(slots.value);
  const close = () => setOpen(false);
  const pick = (c: Choice) => { if (c.off) return; slot.value = c.value; close(); };
  const keys = useListKeys(open ? choices : [], { pick, close, idOf: (c) => c.value });
  const now = choices.find((c) => c.value === slot.value) ?? choices[0];
  return { open, choices, now, pick, close, toggle: () => setOpen((o) => !o), ...keys };
}

export function SlotPicker() {
  const p = useSlotPicker();
  return (
    <div class="pick-box">
      <button id="slot" type="button" class="pick" aria-label={`${t('slot.label')}: ${p.now.title}`} aria-haspopup="listbox"
        aria-expanded={p.open} onClick={p.toggle} onBlur={p.close} onKeyDown={p.open ? p.onKeyDown : undefined}><Lines c={p.now} /></button>
      {p.open && <ul class="drop-list" role="listbox" aria-label={t('slot.label')}>
        {p.choices.map((c, k) => <Option key={c.value} c={c} sel={k === p.sel} pick={p.pick} />)}
      </ul>}
    </div>
  );
}
