// The map tab's legend: spoiler-free mode, a row per layer under its group (with the place names), and your own
// markers.
import { CATS, groupLabel } from '../cats.ts';
import { t } from '../i18n.ts';
import { mine, mineEdit, mineOff, placing } from '../mine.ts';
import { mystery } from '../state.ts';
import { MineBadge } from '../ui/MineBadge.tsx';
import { CatRow, NamesRow, Row, UnknownRow } from './LegendRows.tsx';

function Groups() {
  return (
    <>
      {CATS.map((cat, i) => {
        const starts = i === 0 || CATS[i - 1].group !== cat.group;
        return (
          <>
            {starts && <h2>{groupLabel(cat)}</h2>}
            {starts && cat.group === 'places' && <NamesRow />}
            <CatRow key={cat.key} cat={cat} />
          </>
        );
      })}
    </>
  );
}

function MineRows() {
  const hint = placing.value ? 'mine.place' : mine.value.length ? '' : 'mine.addHint';
  return (
    <>
      <h2>{t('mine.group')}</h2>
      <Row off={mineOff.value} onClick={() => { mineOff.value = !mineOff.value; }}>
        <MineBadge color="red" icon="star" size={24} />
        <span>{t('mine.legend')}</span>
        <span class="n">{mine.value.length}</span>
      </Row>
      {mineEdit.value && (
        <>
          <button type="button" class={`btn mine-place${placing.value ? ' on' : ''}`} aria-pressed={placing.value} onClick={() => { placing.value = !placing.value; }}>
            <MineBadge color="red" icon="star" size={14} />
            {t('mine.add')}
          </button>
          {hint && <p class="mystery-note">{t(hint)}</p>}
        </>
      )}
    </>
  );
}

export function Legend() {
  return (
    <>
      <label class="check mystery" title={t('mystery.hint')}>
        <input type="checkbox" id="mystery" checked={mystery.value} onChange={(e) => { mystery.value = e.currentTarget.checked; }} />
        <span>{t('mystery.toggle')}</span>
      </label>
      {mystery.value && <UnknownRow cats={CATS} />}
      <Groups />
      <MineRows />
    </>
  );
}
