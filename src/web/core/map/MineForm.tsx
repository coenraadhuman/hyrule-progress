// The editor, in a popup where the marker is (or will be): title, note, colour, icon. A new one is only kept on Save.
import { useEffect, useRef, useState } from 'preact/hooks';
import { toXY } from '../coords.ts';
import { t } from '../i18n.ts';
import { MARKER_COLORS, MARKER_ICONS, mine, saveMine } from '../mine.ts';
import type { Mine } from '../types.ts';
import { MineBadge } from '../ui/MineBadge.tsx';
import { closePopup, openPopup } from './popup.ts';

const FOCUS_AFTER_MS = 50; // once the popup is in place
function MineForm({ mk, isNew }: { mk: Mine; isNew: boolean }) {
  const [draft, setDraft] = useState(mk);
  const title = useRef<HTMLInputElement>(null);
  useEffect(() => {
    const timer = setTimeout(() => title.current?.focus(), FOCUS_AFTER_MS);
    return () => clearTimeout(timer);
  }, []);
  const save = (e: Event) => {
    e.preventDefault();
    const field = (name: string) => ((e.currentTarget as HTMLFormElement).elements.namedItem(name) as HTMLInputElement).value.trim();
    const done = { ...draft, title: field('title'), note: field('note') };
    closePopup();
    void saveMine(isNew ? [...mine.value, done] : mine.value.map((o) => (o.id === done.id ? done : o)));
  };
  return (
    <form class="pop mine-form" onSubmit={save}>
      <h3>{t(isNew ? 'mine.add' : 'mine.edit')}</h3>
      <input ref={title} name="title" maxLength={80} placeholder={t('mine.title')} defaultValue={draft.title} autocomplete="off" />
      <textarea name="note" maxLength={500} rows={3} placeholder={t('mine.note')} defaultValue={draft.note} />
      <div class="mine-pick colors" role="radiogroup" aria-label={t('mine.color')}>
        {Object.keys(MARKER_COLORS).map((c) => (
          <button key={c} type="button" data-color={c} class={draft.color === c ? 'on' : undefined} title={t(`mine.color.${c}`)} style={{ '--c': MARKER_COLORS[c] }} onClick={() => setDraft({ ...draft, color: c })} />
        ))}
      </div>
      <div class="mine-pick icons" role="radiogroup" aria-label={t('mine.icon')}>
        {Object.keys(MARKER_ICONS).map((i) => (
          <button key={i} type="button" data-icon={i} class={draft.icon === i ? 'on' : undefined} title={t(`mine.icon.${i}`)} onClick={() => setDraft({ ...draft, icon: i })}>
            <MineBadge color={draft.color} icon={i} size={24} />
          </button>
        ))}
      </div>
      <div class="acts">
        <button type="submit" class="mine-save">{t('mine.save')}</button>
        <button type="button" class="mine-cancel" onClick={() => closePopup()}>{t('mine.cancel')}</button>
      </div>
    </form>
  );
}

export function editMine(mk: Mine): void {
  const isNew = !mine.value.some((o) => o.id === mk.id);
  openPopup(toXY(mk), <MineForm mk={mk} isNew={isNew} />, { minWidth: 250, className: 'mine-popup' });
}
