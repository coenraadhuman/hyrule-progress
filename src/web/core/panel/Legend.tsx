// The map tab's legend: the spoiler settings, a row per layer under its group (with the place names), and your own
// markers.
import { CATS, groupLabel } from '../cats.ts';
import type { Cat } from '../game.ts';
import { t } from '../i18n.ts';
import { rowOf } from '../loot.ts';
import { forFinger } from '../layout.ts';
import { mine, mineEdit, mineOff, placing } from '../mine.ts';
import { mystery } from '../state.ts';
import { MineBadge } from '../ui/MineBadge.tsx';
import { CatRow, NamesRow, Row, UnknownRow } from './LegendRows.tsx';
import { MapSpoilers } from './Spoilers.tsx';

function startsGroup(i: number): boolean {
  return i === 0 || CATS[i - 1].group !== CATS[i].group;
}

function GroupHeading({ cat }: { cat: Cat }) {
  return (
    <>
      <h2>{groupLabel(cat)}</h2>
      {cat.group === 'places' && <NamesRow />}
    </>
  );
}

function CatRowOf({ cat }: { cat: Cat }) {
  const cats = rowOf(cat);
  return cats.length ? <CatRow cat={cat} cats={cats} /> : null;
}

function Groups() {
  return (
    <>
      {CATS.map((cat, i) => (
        <>
          {startsGroup(i) && <GroupHeading cat={cat} />}
          <CatRowOf key={cat.key} cat={cat} />
        </>
      ))}
    </>
  );
}

function MineSwitch() {
  return (
    <Row off={mineOff.value} onClick={() => { mineOff.value = !mineOff.value; }}>
      <MineBadge color="red" icon="star" size={24} />
      <span>{t('mine.legend')}</span>
      <span class="n">{mine.value.length}</span>
    </Row>
  );
}

function mineHint(): string {
  if (placing.value) return forFinger('mine.place');
  return mine.value.length ? '' : forFinger('mine.addHint');
}

function MinePlace() {
  const hint = mineHint();
  return (
    <>
      <button type="button" class={`btn mine-place${placing.value ? ' on' : ''}`} aria-pressed={placing.value} onClick={() => { placing.value = !placing.value; }}>
        <MineBadge color="red" icon="star" size={14} />
        {t('mine.add')}
      </button>
      {hint && <p class="mystery-note">{t(hint)}</p>}
    </>
  );
}

function MineRows() {
  return (
    <>
      <h2>{t('mine.group')}</h2>
      <MineSwitch />
      {mineEdit.value && <MinePlace />}
    </>
  );
}

export function Legend() {
  return (
    <>
      <MapSpoilers />
      {mystery.value && <UnknownRow cats={CATS} />}
      <Groups />
      <MineRows />
    </>
  );
}
