// The top of the panel: a sheet's handle, the title with Settings and close (a drawer) or hide (beside the map), the game
// shown, the status line, a new version's banner and the tabs.
import { REMOTE } from '../env.ts';
import { t } from '../i18n.ts';
import { closePanel, drawer, pullable, settleSheet, sheet } from '../layout.ts';
import { openSetup } from '../settings/setup.ts';
import { search, status, tab } from '../state.ts';
import { skipped, skipUpdate, update } from '../update.ts';
import { GameLine } from './GameLine.tsx';

const TABS = ['map', 'quests', 'outfits'];
function setTab(name: string): void {
  tab.value = name;
  search.value = '';
}

function UpdateBanner() {
  const u = update.value;
  const v = u?.latest?.version;
  if (!u?.newer || !v || skipped.value === v) return null;
  return (
    <div id="update" class="update">
      <span id="update-text">{t('update.available', { v })}</span>
      <a id="update-link" href={u.latest?.url} target="_blank" rel="noopener">{t('update.get')}</a>
      <button type="button" id="update-skip" class="icon-btn" title={t('update.skip')} aria-label={t('update.skip')} onClick={skipUpdate}>×</button>
    </div>
  );
}

const pullPanel = (handle: HTMLButtonElement | null) => { if (handle) pullable(handle, settleSheet); };

export function SheetHandle() {
  if (!sheet.value) return null;
  const words = t('panel.resize');
  return <button type="button" class="sheet-handle" title={words} aria-label={words} ref={pullPanel} />;
}

function PanelClose() {
  const words = t(drawer.value ? 'panel.close' : 'panel.hide');
  return <button type="button" id="panel-close" class="icon-btn panel-close" title={words} aria-label={words} onClick={closePanel}>{drawer.value ? '×' : '«'}</button>;
}

function TitleRow() {
  return (
    <div class="title-row">
      <h1>Hyrule Progress</h1>
      {!REMOTE && <button type="button" id="open-settings" class="icon-btn" title={t('settings')} aria-label={t('settings')} onClick={() => openSetup(false)}>⚙</button>}
      <PanelClose />
    </div>
  );
}

function Tabs() {
  return (
    <div class="tabs" id="tabs" role="tablist">
      {TABS.map((name) => (
        <button key={name} type="button" data-tab={name} role="tab" class={tab.value === name ? 'on' : undefined} onClick={() => setTab(name)}>{t(`tab.${name}`)}</button>
      ))}
    </div>
  );
}

export function Header() {
  return (
    <header class="panel-head">
      <TitleRow />
      <GameLine />
      <div id="status" class={`status${status.value.cls ? ` ${status.value.cls}` : ''}`}>{status.value.text || t('loading')}</div>
      <UpdateBanner />
      <Tabs />
    </header>
  );
}
