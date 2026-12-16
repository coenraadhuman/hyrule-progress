// The game shown, the language and the update check.
import { useState } from 'preact/hooks';
import { getJSON, post } from '../api.ts';
import { lang as shownLang, t, tMsg } from '../i18n.ts';
import { page } from '../page.ts';
import { Html } from '../ui/Html.tsx';
import { setChecking, update, type UpdateInfo } from '../update.ts';
import { type GameChoice, info, type Lang, type SetupState, watchJob } from './setup.ts';
import { Switch } from './Switch.tsx';

type OnChange = (e: Event) => Promise<void>;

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
async function showGame(id: string): Promise<void> {
  await post('/api/games/show', { id });
  page.reload();
}
const shownGame = (games: GameChoice[]): string => (games.find((g) => g.shown) ?? games[0]).id;
const gameLabel = (g: GameChoice): string => (g.set_up ? g.name : t('games.notSetUp', { name: g.name }));

function GameSelect({ games, onChange }: { games: GameChoice[]; onChange: OnChange }) {
  return (
    <select id="game-sel" class="lang-sel" aria-label={t('games.title')} value={shownGame(games)} onChange={onChange}>
      {games.map((g) => <option key={g.id} value={g.id}>{gameLabel(g)}</option>)}
    </select>
  );
}

function GameSwitch({ games }: { games: GameChoice[] }) {
  const [msg, onChange] = useChange(showGame);
  return (
    <div class="setup-step" id="game-step">
      <h3>{t('games.title')}</h3>
      <GameSelect games={games} onChange={onChange} />
      <p class="muted small">{t('games.hint')}</p>
      {msg && <div id="games-msg" class="err">{msg}</div>}
    </div>
  );
}

export function GameStep() {
  const games = info.value?.games ?? [];
  return games.length < 2 ? null : <GameSwitch games={games} />;
}

// The language of the game text (names, quests): built from the game files in that language.
async function changeLang(code: string): Promise<void> {
  await post('/api/lang', { lang: code });
  const st = await getJSON<SetupState>('/api/setup');
  if (st.job.running) watchJob(); // rebuilding names and quests in the new language, then reloads
  else if (st.lang && st.lang.effective !== shownLang()) page.reload(); // nothing to rebuild (e.g. not set up yet)
}
const langName = (l: Lang, code: string): string => (l.options.find((o) => o[0] === code) ?? [code, code])[1];

function LangSelect({ l, onChange }: { l: Lang; onChange: OnChange }) {
  return (
    <select id="lang-sel" class="lang-sel" aria-label={t('lang.title')} value={l.setting} onChange={onChange}>
      <option value="auto">{t('lang.auto', { name: langName(l, l.game) })}</option>
      {l.options.map(([code, label]) => <option key={code} value={code}>{label}</option>)}
    </select>
  );
}

export function LangStep() {
  const l = info.value?.lang;
  const [msg, onChange] = useChange(changeLang);
  return (
    <div class="setup-step" id="lang-step">
      <h3>{t('lang.title')}</h3>
      {l && <LangSelect l={l} onChange={onChange} />}
      <Html tag="p" class="muted small" k="lang.hint" />
      {msg && <div id="lang-msg" class="err">{msg}</div>}
    </div>
  );
}

const newerWords = (u: UpdateInfo): string =>
  `${t('update.available', { v: u.latest?.version ?? '' })} ${t('update.current', { v: u.current ?? '' })}`;

function checkedWords(u: UpdateInfo): string {
  if (u.latest?.version) return t('update.latest', { v: u.current ?? '' });
  return t(u.error ? 'update.failed' : 'update.checking');
}

function updateWords(): string {
  const u = update.value;
  if (!u?.enabled) return '';
  return u.newer ? newerWords(u) : checkedWords(u);
}

export function UpdateStep() {
  return (
    <div class="setup-step" id="update-step">
      <h3>{t('update.title')}</h3>
      <Switch id="update-on" on={!!update.value?.enabled} words="update.switch" onSwitch={setChecking} />
      <p class="muted small">{t('update.hint')}</p>
      <div id="update-msg" class="muted small">{updateWords()}</div>
    </div>
  );
}
