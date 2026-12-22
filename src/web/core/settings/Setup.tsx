// The setup dialog (first run, until a game folder is set up) and Settings (⚙): its steps and buttons.
import { post } from '../api.ts';
import { IN_APP } from '../env.ts';
import { GAME } from '../game.ts';
import { t } from '../i18n.ts';
import { bye } from '../state.ts';
import { Html } from '../ui/Html.tsx';
import { closeSettings, useEscapeClosesSettings, useOutsideClickCloses } from './closing.ts';
import { DataStep } from './DataStep.tsx';
import { FolderStep } from './FolderStep.tsx';
import { LanStep, LiveStep } from './LiveLan.tsx';
import { OldAppStep } from './OldApp.tsx';
import { apply, current, firstRun, info, job, selected, setupError, setupOpen } from './setup.ts';
import { GameStep, LangStep, UpdateStep } from './Steps.tsx';

const quit = async () => {
  await post('/api/quit').catch(() => {});
  bye.value = true;
};

// in the app's window the page can also open in the browser; in a browser, the app can be stopped
function AppButton() {
  if (IN_APP) return <button type="button" id="open-browser" class="btn quiet" title={t('openBrowser.title')} onClick={() => post('/api/open-browser').catch(() => {})}>{t('openBrowser')}</button>;
  return <button type="button" id="quit" class="btn quiet" title={t('quit.title')} onClick={quit}>{t('quit')}</button>;
}

// the folder's button: setting up, again after an error, or (in Settings, where all else applies at once) another one
function goWords(): string | null {
  if (setupError.value) return 'setup.retry';
  if (firstRun.value) return 'setup.go';
  return selected.value?.path === current() ? null : 'setup.useFolder';
}

function Actions() {
  const first = firstRun.value;
  const words = goWords();
  return (
    <div class="setup-actions">
      {words && <button type="button" id="setup-go" class="btn primary" disabled={!selected.value?.ok || !!job.value?.running} onClick={apply}>{t(words)}</button>}
      {!first && <button type="button" id="setup-close" class="btn" onClick={closeSettings}>{t('close')}</button>}
      <span class="spacer" />
      <AppButton />
    </div>
  );
}

function Foot() {
  const st = info.value;
  if (!st) return <div class="setup-foot muted" id="setup-foot" />;
  return <div class="setup-foot muted" id="setup-foot">{t('setup.version', { v: st.version }) + (st.install ? t('setup.folder', { path: st.install.path }) : '')}</div>;
}

function MapSteps({ first }: { first: boolean }) {
  return (
    <>
      <GameStep />
      <FolderStep />
      {first && <OldAppStep first />}
      <DataStep />
    </>
  );
}

function OtherSteps({ first }: { first: boolean }) {
  return (
    <>
      <LangStep />
      <UpdateStep />
      {!first && GAME.live && <LiveStep />}
      {!first && <LanStep />}
      {!first && <OldAppStep />}
    </>
  );
}

function Head({ first }: { first: boolean }) {
  return (
    <div class="setup-head">
      <h2 id="setup-title">{t(first ? 'setup.title' : 'settings')}</h2>
      {!first && <button type="button" id="setup-x" class="icon-btn" title={t('close')} aria-label={t('close')} onClick={closeSettings}>×</button>}
    </div>
  );
}

function SetupCard({ first }: { first: boolean }) {
  return (
    <div class="setup-card" role="dialog" aria-labelledby="setup-title">
      <Head first={first} />
      <Html tag="p" class="lead" k="setup.lead" />
      <MapSteps first={first} />
      <OtherSteps first={first} />
      <Actions />
      <Foot />
    </div>
  );
}

export function Setup() {
  useEscapeClosesSettings();
  const outside = useOutsideClickCloses();
  if (!setupOpen.value) return null;
  return <div id="setup" class="setup" {...outside}><SetupCard first={firstRun.value} /></div>;
}

export function Bye() {
  if (!bye.value) return null;
  return <div class="bye"><div><h2>{t('bye.title')}</h2><p>{t('bye.text')}</p></div></div>;
}
