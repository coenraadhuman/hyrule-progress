// What sits over the map (index.html #chrome): the phone and mini-map buttons, the layer buttons, the toast, the
// target's arrow, and on a small screen the ☰ button and the shade beside the open panel.
import { IN_APP, REMOTE } from '../env.ts';
import { t } from '../i18n.ts';
import { commands } from '../commands.ts';
import { togglePanel } from '../layout.ts';
import { mini, panelOpen, target, toastText } from '../state.ts';
import { targetView } from '../target.ts';
import { MapButtons } from './MapButtons.tsx';
import { Share } from './Share.tsx';

function TargetArrow({ turn }: { turn: number | null }) {
  return (
    <svg id="target-arrow" viewBox="0 0 24 24" width="30" height="30" aria-hidden="true" style={{ transform: turn === null ? '' : `rotate(${turn}deg)` }}>
      <path d="M12 2l7 18-7-4-7 4z" fill="#ffd23f" stroke="#2a2100" stroke-width="1.2" stroke-linejoin="round" />
    </svg>
  );
}

function TargetHud() {
  const v = targetView.value;
  if (!v) return null;
  return (
    <div id="target-hud" class="target-hud" title={t(v.live ? 'target.hudLive' : 'target.hudMap')}>
      <TargetArrow turn={v.turn} />
      <div class="tt"><b id="target-dist">{v.dist}</b> <span id="target-dy">{v.dy}</span><div id="target-name">{v.name}</div></div>
      <button type="button" id="target-clear" title={t('target.clear')} aria-label={t('target.clear')} onClick={() => { target.value = null; }}>×</button>
    </div>
  );
}

function MiniButton() {
  if (!IN_APP || REMOTE) return null;
  return (
    <button type="button" id="mini-btn" class="share-btn mini-btn" title={t('mini.title')} aria-label={t('mini.button')} onClick={() => commands.setMini(true)}>
      <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><rect x="2.5" y="4" width="19" height="16" rx="2.5" fill="none" stroke="currentColor" stroke-width="2" /><rect x="12" y="11.5" width="7" height="6" rx="1" fill="currentColor" /></svg>
    </button>
  );
}

function MiniBack() {
  if (!mini.value) return null;
  return (
    <button type="button" id="mini-back" class="mini-back" title={t('mini.backTitle')} aria-label={t('mini.back')} onClick={() => commands.setMini(false)}>
      <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M14 4h6v6M10 20H4v-6M20 4l-7 7M4 20l7-7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" /></svg>
    </button>
  );
}

function MiniButtons() {
  return (
    <>
      <MiniButton />
      <MiniBack />
    </>
  );
}

function Toast() {
  if (!toastText.value) return null;
  return <div id="toast" class="toast" role="status">{toastText.value}</div>;
}

function PanelToggle() {
  return (
    <>
      <button type="button" id="panel-toggle" class="panel-toggle" aria-label={t('panel.toggle')} onClick={togglePanel}>☰</button>
      <div id="panel-scrim" class="panel-scrim" onClick={() => { panelOpen.value = false; }} />
    </>
  );
}

export function MapChrome() {
  return (
    <>
      <Share />
      <MiniButtons />
      <MapButtons />
      <Toast />
      <TargetHud />
      <PanelToggle />
    </>
  );
}
