// Step 1: the game folder, from those found on this PC or one picked with Browse…, with what was found in it.
import { useState } from 'preact/hooks';
import { post } from '../api.ts';
import { GAME } from '../game.ts';
import { t, tMsg, tn } from '../i18n.ts';
import { Html } from '../ui/Html.tsx';
import { info, type Install, scanError, selected } from './setup.ts';

function Badges({ c }: { c: Install }) {
  const badge = (ok: unknown, yes: string, no: string) => <span class={`badge ${ok ? 'ok' : 'warn'}`}>{ok ? yes : no}</span>;
  return (
    <div class="badges">
      {badge(c.exe || c.game, c.game_name || GAME.port, t('badge.saveOnly'))}
      {badge(c.slots, tn('badge.slots', c.slots ?? 0), t('badge.noSaves'))}
      {badge(c.game, t('badge.quests'), t('badge.noQuests'))}
    </div>
  );
}

function Candidates() {
  if (scanError.value) return <div class="err">{scanError.value}</div>;
  if (!info.value) return <div class="muted">{t('setup.looking')}</div>;
  const sel = selected.value;
  const list = [...(info.value.candidates ?? [])];
  if (sel && !list.some((c) => c.path.toLowerCase() === sel.path.toLowerCase())) list.unshift(sel);
  if (!list.length) return <Html tag="div" class="muted" k="setup.noneFound" />;
  return (
    <>
      {list.map((c) => (
        <button key={c.path} type="button" class={`cand${sel?.path === c.path ? ' sel' : ''}`} onClick={() => { selected.value = c; }}>
          <span class="radio" />
          <span><div class="p">{c.path}</div><Badges c={c} /></span>
        </button>
      ))}
    </>
  );
}

export function FolderStep() {
  const [note, setNote] = useState('');
  const notes = selected.value?.notes ?? [];
  const browse = async () => {
    setNote(t('setup.browseNote'));
    try {
      const r = await post<{ info?: Install }>('/api/setup/browse', { initial: selected.value?.path });
      if (r.info) selected.value = r.info;
      setNote('');
    } catch (e) {
      setNote(tMsg((e as Error).message));
    }
  };
  return (
    <div class="setup-step">
      <h3>{t('setup.step1')}</h3>
      <div id="cands" class="cands"><Candidates /></div>
      <div class="row-btns">
        <button type="button" id="browse" class="btn" onClick={browse}>{t('setup.browse')}</button>
        <span id="browse-note" class="muted">{note}</span>
      </div>
      {notes.length > 0 && <div id="choice" class="choice">{notes.map((n) => <div key={n} class="note">{tMsg(n)}</div>)}</div>}
    </div>
  );
}
