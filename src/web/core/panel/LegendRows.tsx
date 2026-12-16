// The legend's rows: a button per layer that shows or hides it.
import type { ComponentChildren } from 'preact';
import type { Cat } from '../game.ts';
import { label, NAMES, placesOf, UNK } from '../cats.ts';
import { t } from '../i18n.ts';
import { iconSrc } from '../icons.ts';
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

export function CatRow({ cat }: { cat: Cat }) {
  const total = placesOf(data.value, cat).length;
  const n = (progress.value?.done[cat.key] ?? []).filter(Boolean).length;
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

function leftToFind(cats: Cat[]): number {
  const done = progress.value?.done ?? {};
  const found = progress.value?.found ?? {};
  return cats
    .filter((c) => !c.service)
    .reduce((sum, c) => sum + placesOf(data.value, c).filter((_, i) => !done[c.key]?.[i] && !found[c.key]?.[i]).length, 0);
}

// spoiler-free mode: everything not found yet in one row, as one kind of ?
export function UnknownRow({ cats }: { cats: Cat[] }) {
  return (
    <>
      <Row off={hidden.value.has(UNK)} onClick={() => toggleHidden(UNK)}>
        <span class="unk-ico">?</span>
        <span>{t('mystery.label')}</span>
        <span class="n">{leftToFind(cats)}</span>
      </Row>
      <p class="mystery-note">{t('mystery.note')}</p>
    </>
  );
}
