// Each tab's Spoiler-Free section, under its counts: each setting ticked keeps something back. The map's: unfound places
// as ?, the map only as the towers uncovered it, hints and loot. The Quests tab's: the hidden goals (where the quests
// have any) and quests not started. The Armor tab's: armor not got yet. Each says what it does under it on a touch screen.
import type { Signal } from '@preact/signals';
import { t } from '../i18n.ts';
import { onFinger } from '../layout.ts';
import { revealable } from '../reveal.ts';
import { hideArmor, hideHints, hideLoot, hideQuests, mystery, outfits, qsecrets, quests, reveal } from '../state.ts';

interface Setting {
  id: string;
  ticked: boolean;
  tick: (on: boolean) => void;
  words: string;
  hint: string;
}

// a touch screen shows no tooltip: the hint is written out under the setting there
function SpoilerSwitch({ id, ticked, tick, words, hint }: Setting) {
  return (
    <>
      <label class="check spoiler" title={t(hint)}>
        <input type="checkbox" id={id} checked={ticked} onChange={(e) => tick(e.currentTarget.checked)} />
        <span>{t(words)}</span>
      </label>
      {onFinger() && <p class="mystery-note setting-hint">{t(hint)}</p>}
    </>
  );
}

const switched = (value: Signal<boolean>) => ({ ticked: value.value, tick: (on: boolean) => { value.value = on; } });
const plain = (id: string, value: Signal<boolean>, words: string): Setting =>
  ({ id, ...switched(value), words: `${words}.toggle`, hint: `${words}.hint` });
// kept as whether the goals show, as it always was: ticked hides them
const goalsHidden = (): Setting =>
  ({ id: 'qsecrets', ticked: !qsecrets.value, tick: (on: boolean) => { qsecrets.value = !on; }, words: 'quests.secrets', hint: 'quests.secretsHint' });
const hasGoals = (): boolean => (quests.value ?? []).some((q) => q.steps.some((s) => s.goal));
const when = (shown: unknown, setting: () => Setting): Setting[] => (shown ? [setting()] : []);

const mapSettings = (): Setting[] => [
  plain('mystery', mystery, 'mystery'),
  ...when(Object.keys(revealable.value).length, () => plain('reveal', reveal, 'reveal')),
  plain('hide-hints', hideHints, 'hints'),
  plain('hide-loot', hideLoot, 'loot'),
];
const questSettings = (): Setting[] => [
  ...when(hasGoals(), goalsHidden),
  ...when(quests.value, () => plain('hide-quests', hideQuests, 'notStarted')),
];
const armorSettings = (): Setting[] => when(outfits.value, () => plain('hide-armor', hideArmor, 'armor'));

function SpoilerSection({ settings }: { settings: Setting[] }) {
  if (!settings.length) return null;
  return (
    <section class="spoilers">
      <h2>{t('legend.spoilers')}</h2>
      {settings.map((s) => <SpoilerSwitch key={s.id} {...s} />)}
    </section>
  );
}

export const MapSpoilers = () => <SpoilerSection settings={mapSettings()} />;
export const QuestSpoilers = () => <SpoilerSection settings={questSettings()} />;
export const ArmorSpoilers = () => <SpoilerSection settings={armorSettings()} />;
