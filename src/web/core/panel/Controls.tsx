// Under the tabs: the save slot, each tab's filter and the search.
import { locale, t } from '../i18n.ts';
import { fmtTime } from '../format.ts';
import { mode, omode, qmode, slot } from '../state.ts';
import { type Slots, slots } from '../sync.ts';
import { Seg } from '../ui/Seg.tsx';
import { Search } from './Search.tsx';

function SlotOption({ save }: { save: Slots['slots'][number] }) {
  const info = save.error ? t('slot.unreadable') : fmtTime(save.playtime);
  const date = new Date(save.mtime * 1000).toLocaleString(locale());
  return <option value={String(save.slot)} disabled={!!save.error}>{t('slot.item', { n: save.slot, info, date })}</option>;
}

function SlotSelect() {
  const s = slots.value;
  return (
    <label class="field">
      <span>{t('slot.label')}</span>
      <select id="slot" value={slot.value} onChange={(e) => { slot.value = e.currentTarget.value; }}>
        <option value="latest">{t('slot.latest', { n: s.latest ?? '–' })}</option>
        {s.slots.map((x) => <SlotOption key={x.slot} save={x} />)}
      </select>
    </label>
  );
}

export function Controls() {
  return (
    <section class="controls">
      <SlotSelect />
      <Seg id="mode" class="view-map" aria="mode.aria" value={mode} options={[['missing', 'mode.missing'], ['done', 'mode.done'], ['all', 'mode.all']]} />
      <Seg id="qmode" class="seg4 view-quests" aria="qmode.aria" value={qmode} options={[['active', 'qmode.active'], ['available', 'qmode.available'], ['done', 'qmode.done'], ['all', 'qmode.all']]} />
      <Seg id="omode" class="seg4 view-outfits" aria="omode.aria" value={omode} options={[['missing', 'omode.missing'], ['have', 'omode.have'], ['upgrade', 'omode.upgrade'], ['all', 'omode.all']]} />
      <Search />
    </section>
  );
}
