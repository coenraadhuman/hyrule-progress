// A row of buttons of which one is on (Missing / Done / All): one of `options`, kept in `value`.
import type { Signal } from '@preact/signals';
import { t } from '../i18n.ts';

interface Props {
  id: string;
  class: string;
  aria: string; // its words' key
  options: [string, string][]; // [value, words' key]
  value: Signal<string>;
}
export function Seg({ id, class: cls, aria, options, value }: Props) {
  return (
    <div class={`seg ${cls}`} id={id} role="radiogroup" aria-label={t(aria)}>
      {options.map(([v, key]) => (
        <button key={v} type="button" class={value.value === v ? 'on' : undefined} data-value={v} onClick={() => { value.value = v; }}>
          {t(key)}
        </button>
      ))}
    </div>
  );
}
