// Under the tabs: the save slot, each tab's filter and the search.
import { mode, omode, qmode } from '../state.ts';
import { Seg } from '../ui/Seg.tsx';
import { Search } from './Search.tsx';
import { SlotPicker } from './SlotPicker.tsx';

export function Controls() {
  return (
    <section class="controls">
      <SlotPicker />
      <Seg id="mode" class="view-map" aria="mode.aria" value={mode} options={[['missing', 'mode.missing'], ['done', 'mode.done'], ['all', 'mode.all']]} />
      <Seg id="qmode" class="seg4 view-quests" aria="qmode.aria" value={qmode} options={[['active', 'qmode.active'], ['available', 'qmode.available'], ['done', 'qmode.done'], ['all', 'qmode.all']]} />
      <Seg id="omode" class="seg4 view-outfits" aria="omode.aria" value={omode} options={[['missing', 'omode.missing'], ['have', 'omode.have'], ['upgrade', 'omode.upgrade'], ['all', 'omode.all']]} />
      <Search />
    </section>
  );
}
