// An on/off setting of a step, with its words.
import { t } from '../i18n.ts';

export function Switch({ id, on, words, onSwitch }: { id: string; on: boolean; words: string; onSwitch: (on: boolean) => void }) {
  return (
    <label class="switch">
      <input type="checkbox" id={id} checked={on} onChange={(e) => onSwitch(e.currentTarget.checked)} />
      {' '}<span>{t(words)}</span>
    </label>
  );
}
