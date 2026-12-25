// The legend's rows: a button per layer that shows or hides it.
import type { ComponentChildren } from 'preact';
import type { Cat } from '../game.ts';
import { finaleWaits, label, NAMES, placesOf, UNK } from '../cats.ts';
import { t } from '../i18n.ts';
import { iconSrc } from '../icons.ts';
import { inBlueprint } from '../reveal.ts';
import { data, hidden, progress, toggleHidden } from '../state.ts';

interface RowProps {
  off: boolean;
  onClick: () => void;
  class?: string;
  children: ComponentChildren;
}
export function Row({ off, onClick, class: cls = '', children }: RowProps) {
  return (
    <button type="button" class={`cat${off ? ' off' : ''}${cls}`} title={t(off ? 'legend.show' : 'legend.hide')} onClick={onClick}>
      {children}
    </button>
  );
}

function CatCount({ n, total }: { n: number; total: number }) {
  return (
    <>
      <span class="n">{n} / {total}</span>
      <span class="bar"><i style={{ width: `${total ? ((100 * n) / total).toFixed(1) : 0}%` }} /></span>
    </>
  );
}

const totalOf = (cats: Cat[]): number => cats.reduce((sum, c) => sum + placesOf(data.value, c).length, 0);
const doneOf = (cats: Cat[]): number => cats.reduce((sum, c) => sum + (progress.value?.done[c.key] ?? []).filter(Boolean).length, 0);

export function CatRow({ cat, cats }: { cat: Cat; cats: Cat[] }) {
  const total = totalOf(cats);
  const n = doneOf(cats);
  const tracked = cat.track !== false;
  return (
    <Row off={hidden.value.has(cat.key)} class={tracked && total > 0 && n === total ? ' complete' : ''} onClick={() => toggleHidden(cat.key)}>
      <img src={iconSrc(cat.icon)} alt="" />
      <span>{label(cat)}</span>
      {tracked ? <CatCount n={n} total={total} /> : <span class="n">{total}</span>}
    </Row>
  );
}

export function NamesRow() {
  return (
    <Row off={hidden.value.has(NAMES)} onClick={() => toggleHidden(NAMES)}>
      <span class="names-ico">Aa</span>
      <span>{t('legend.names')}</span>
    </Row>
  );
}

// as many as the map can show as ?: none where the towers haven't uncovered it, nor a finale still kept back
function leftOf(c: Cat): number {
  const places = placesOf(data.value, c);
  const done = progress.value?.done[c.key] ?? [];
  const found = progress.value?.found?.[c.key] ?? [];
  const waits = finaleWaits(c, places, done);
  return places.filter((o, i) => !done[i] && !found[i] && !inBlueprint(o) && !(waits && o.last)).length;
}
const leftToFind = (cats: Cat[]): number => cats.filter((c) => !c.service).reduce((sum, c) => sum + leftOf(c), 0);

// spoiler-free mode: everything not found yet in one row, as one kind of ?
export function UnknownRow({ cats }: { cats: Cat[] }) {
  return (
    <Row off={hidden.value.has(UNK)} onClick={() => toggleHidden(UNK)}>
      <span class="unk-ico">?</span>
      <span>{t('mystery.label')}</span>
      <span class="n">{leftToFind(cats)}</span>
    </Row>
  );
}
