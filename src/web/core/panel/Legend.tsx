// The map tab's legend: spoiler-free mode, the map as your towers uncovered it, a row per layer under its group (with
// the place names), and your own markers.
import { CATS, groupLabel } from '../cats.ts';
import type { Cat } from '../game.ts';
import { t } from '../i18n.ts';
import { coarse } from '../layout.ts';
import { mine, mineEdit, mineOff, placing } from '../mine.ts';
import { revealable } from '../reveal.ts';
import { mystery, reveal } from '../state.ts';
import { MineBadge } from '../ui/MineBadge.tsx';
import { CatRow, NamesRow, Row, UnknownRow } from './LegendRows.tsx';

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

function Groups() {
  return (
    <>
      {CATS.map((cat, i) => (
        <>
          {startsGroup(i) && <GroupHeading cat={cat} />}
          <CatRow key={cat.key} cat={cat} />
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
  if (placing.value) return 'mine.place';
  if (mine.value.length) return '';
  return coarse.value ? 'mine.addHintTouch' : 'mine.addHint';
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

function MysteryToggle() {
  return (
    <label class="check mystery" title={t('mystery.hint')}>
      <input type="checkbox" id="mystery" checked={mystery.value} onChange={(e) => { mystery.value = e.currentTarget.checked; }} />
      <span>{t('mystery.toggle')}</span>
    </label>
  );
}

function RevealToggle() {
  if (!Object.keys(revealable.value).length) return null;
  return (
    <label class="check mystery" title={t('reveal.hint')}>
      <input type="checkbox" id="reveal" checked={reveal.value} onChange={(e) => { reveal.value = e.currentTarget.checked; }} />
      <span>{t('reveal.toggle')}</span>
    </label>
  );
}

export function Legend() {
  return (
    <>
      <MysteryToggle />
      <RevealToggle />
      {mystery.value && <UnknownRow cats={CATS} />}
      <Groups />
      <MineRows />
    </>
  );
}
