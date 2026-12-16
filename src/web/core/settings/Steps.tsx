// The game shown, the language and the update check.
import { useState } from 'preact/hooks';
import { getJSON, post } from '../api.ts';
import { lang as shownLang, t, tMsg } from '../i18n.ts';
import { page } from '../page.ts';
import { Html } from '../ui/Html.tsx';
import { setChecking, update } from '../update.ts';
import { info, type SetupState, watchJob } from './setup.ts';

// a select that asks the app to change something, and says why it couldn't
function useChange(change: (value: string) => Promise<void>) {
  const [msg, setMsg] = useState('');
  const onChange = async (e: Event) => {
    setMsg('');
    try {
      await change((e.currentTarget as HTMLSelectElement).value);
    } catch (err) {
      setMsg(tMsg((err as Error).message));
    }
  };
  return [msg, onChange] as const;
}

// Each game keeps its own map, markers and settings, so the page reloads with the other.
export function GameStep() {
  const games = info.value?.games ?? [];
  const [msg, onChange] = useChange(async (id) => {
    await post('/api/games/show', { id });
    page.reload();
  });
  if (games.length < 2) return null;
  return (
    <div class="setup-step" id="game-step">
      <h3>{t('games.title')}</h3>
      <select id="game-sel" class="lang-sel" aria-label={t('games.title')} value={(games.find((g) => g.shown) ?? games[0]).id} onChange={onChange}>
        {games.map((g) => <option key={g.id} value={g.id}>{g.set_up ? g.name : t('games.notSetUp', { name: g.name })}</option>)}
      </select>
      <p class="muted small">{t('games.hint')}</p>
      {msg && <div id="games-msg" class="err">{msg}</div>}
    </div>
  );
}

// The language of the game text (names, quests): built from the game files in that language.
export function LangStep() {
  const l = info.value?.lang;
  const [msg, onChange] = useChange(async (code) => {
    await post('/api/lang', { lang: code });
    const st = await getJSON<SetupState>('/api/setup');
    if (st.job.running) watchJob(); // rebuilding names and quests in the new language, then reloads
    else if (st.lang && st.lang.effective !== shownLang()) page.reload(); // nothing to rebuild (e.g. not set up yet)
  });
  const name = (code: string) => (l?.options.find((o) => o[0] === code) ?? [code, code])[1];
  return (
    <div class="setup-step" id="lang-step">
      <h3>{t('lang.title')}</h3>
      {l && (
        <select id="lang-sel" class="lang-sel" aria-label={t('lang.title')} value={l.setting} onChange={onChange}>
          <option value="auto">{t('lang.auto', { name: name(l.game) })}</option>
          {l.options.map(([code, label]) => <option key={code} value={code}>{label}</option>)}
        </select>
      )}
      <Html tag="p" class="muted small" k="lang.hint" />
      {msg && <div id="lang-msg" class="err">{msg}</div>}
    </div>
  );
}

function updateWords(): string {
  const u = update.value;
  const v = u?.latest?.version;
  if (!u?.enabled) return '';
  if (u.newer) return `${t('update.available', { v: v ?? '' })} ${t('update.current', { v: u.current ?? '' })}`;
  if (v) return t('update.latest', { v: u.current ?? '' });
  return t(u.error ? 'update.failed' : 'update.checking');
}

export function UpdateStep() {
  return (
    <div class="setup-step" id="update-step">
      <h3>{t('update.title')}</h3>
      <label class="switch">
        <input type="checkbox" id="update-on" checked={!!update.value?.enabled} onChange={(e) => setChecking(e.currentTarget.checked)} />
        {' '}<span>{t('update.switch')}</span>
      </label>
      <p class="muted small">{t('update.hint')}</p>
      <div id="update-msg" class="muted small">{updateWords()}</div>
    </div>
  );
}
