// The editor, in a popup where the marker is (or will be): title, note, colour, icon. A new one is only kept on Save.
import type { RefObject } from 'preact';
import { useEffect, useRef, useState } from 'preact/hooks';
import { toXY } from '../coords.ts';
import { t } from '../i18n.ts';
import { MARKER_COLORS, MARKER_ICONS, mine, saveMine } from '../mine.ts';
import type { Mine } from '../types.ts';
import { MineBadge } from '../ui/MineBadge.tsx';
import { closePopup, openPopup } from './popup.ts';

const FOCUS_AFTER_MS = 50; // once the popup is in place
function useFocusSoon(): RefObject<HTMLInputElement | null> {
  const field = useRef<HTMLInputElement>(null);
  useEffect(() => {
    const timer = setTimeout(() => field.current?.focus(), FOCUS_AFTER_MS);
    return () => clearTimeout(timer);
  }, []);
  return field;
}
function MineFields({ draft }: { draft: Mine }) {
  const title = useFocusSoon();
  return (
    <>
      <input ref={title} name="title" maxLength={80} placeholder={t('mine.title')} defaultValue={draft.title} autocomplete="off" />
      <textarea name="note" maxLength={500} rows={3} placeholder={t('mine.note')} defaultValue={draft.note} />
    </>
  );
}

interface Picker {
  draft: Mine;
  setDraft: (mk: Mine) => void;
}
function ColorPicker({ draft, setDraft }: Picker) {
  return (
    <div class="mine-pick colors" role="radiogroup" aria-label={t('mine.color')}>
      {Object.keys(MARKER_COLORS).map((c) => (
        <button key={c} type="button" data-color={c} class={draft.color === c ? 'on' : undefined} title={t(`mine.color.${c}`)} style={{ '--c': MARKER_COLORS[c] }} onClick={() => setDraft({ ...draft, color: c })} />
      ))}
    </div>
  );
}
function IconPicker({ draft, setDraft }: Picker) {
  return (
    <div class="mine-pick icons" role="radiogroup" aria-label={t('mine.icon')}>
      {Object.keys(MARKER_ICONS).map((i) => (
        <button key={i} type="button" data-icon={i} class={draft.icon === i ? 'on' : undefined} title={t(`mine.icon.${i}`)} onClick={() => setDraft({ ...draft, icon: i })}>
          <MineBadge color={draft.color} icon={i} size={24} />
        </button>
      ))}
    </div>
  );
}
function FormButtons() {
  return (
    <div class="acts">
      <button type="submit" class="mine-save">{t('mine.save')}</button>
      <button type="button" class="mine-cancel" onClick={() => closePopup()}>{t('mine.cancel')}</button>
    </div>
  );
}

const fieldOf = (form: HTMLFormElement, name: string) => (form.elements.namedItem(name) as HTMLInputElement).value.trim();
const saveDraft = (draft: Mine, isNew: boolean) => (e: Event) => {
  e.preventDefault();
  const form = e.currentTarget as HTMLFormElement;
  const done = { ...draft, title: fieldOf(form, 'title'), note: fieldOf(form, 'note') };
  closePopup();
  void saveMine(isNew ? [...mine.value, done] : mine.value.map((o) => (o.id === done.id ? done : o)));
};
function MineForm({ mk, isNew }: { mk: Mine; isNew: boolean }) {
  const [draft, setDraft] = useState(mk);
  return (
    <form class="pop mine-form" onSubmit={saveDraft(draft, isNew)}>
      <h3>{t(isNew ? 'mine.add' : 'mine.edit')}</h3>
      <MineFields draft={draft} />
      <ColorPicker draft={draft} setDraft={setDraft} />
      <IconPicker draft={draft} setDraft={setDraft} />
      <FormButtons />
    </form>
  );
}

export function editMine(mk: Mine): void {
  const isNew = !mine.value.some((o) => o.id === mk.id);
  openPopup(toXY(mk), <MineForm mk={mk} isNew={isNew} />, { minWidth: 250, className: 'mine-popup' });
}
