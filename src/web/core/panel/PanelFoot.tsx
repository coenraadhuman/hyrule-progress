// The bottom of the panel, per tab: Show all / Hide all on the map, the quests' map switches, the outfits' hint.
import type { Signal } from '@preact/signals';
import { t } from '../i18n.ts';
import { forFinger } from '../layout.ts';
import { everyLayer } from '../legend.ts';
import { hidden, qstarts, qtargets } from '../state.ts';

function Check({ id, value, dot, words }: { id: string; value: Signal<boolean>; dot: string; words: string }) {
  return (
    <label class="check">
      <input type="checkbox" id={id} checked={value.value} onChange={(e) => { value.value = e.currentTarget.checked; }} />
      {' '}<i class={`dot ${dot}`} />{' '}<span>{t(words)}</span>
    </label>
  );
}

function MapFoot() {
  return (
    <footer class="panel-foot view-map">
      <button type="button" id="all-on" class="btn small" onClick={() => { hidden.value = new Set(); }}>{t('legend.showAll')}</button>
      <button type="button" id="all-off" class="btn small" onClick={() => { hidden.value = new Set(everyLayer()); }}>{t('legend.hideAll')}</button>
      <span class="hint">{t(forFinger('legend.hint'))}</span>
    </footer>
  );
}

function QuestsFoot() {
  return (
    <footer class="panel-foot view-quests">
      <Check id="qtargets" value={qtargets} dot="gold" words="quests.targets" />
      <Check id="qstarts" value={qstarts} dot="blue" words="quests.starts" />
    </footer>
  );
}

export function PanelFoot() {
  return (
    <>
      <MapFoot />
      <QuestsFoot />
      <footer class="panel-foot view-outfits">
        <span class="hint">{t('outfits.hint')}</span>
      </footer>
    </>
  );
}
