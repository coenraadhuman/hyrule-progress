// Live position with Play, and Open on your phone (only in Settings, not at the first setup).
import { t } from '../i18n.ts';
import { chooseGame, gameInfo, gameMsg, gameStarting, liveOn, liveReason, playGame } from '../live.ts';
import { lan, setLan, setLanMarkers } from '../lan.ts';
import { Html } from '../ui/Html.tsx';
import { Switch } from './Switch.tsx';

function gameWords(): string {
  if (gameMsg.value) return gameMsg.value;
  const g = gameInfo.value;
  if (!g) return '';
  return g.exe ? t('game.exe', { path: g.exe }) : t('game.none');
}

function GameButtons() {
  return (
    <div class="game-row">
      <button type="button" id="game-play" class="btn primary" disabled={!gameInfo.value || gameStarting.value} onClick={playGame}>{t('game.play')}</button>
      <button type="button" id="game-choose" class="btn" onClick={chooseGame}>{t('game.choose')}</button>
    </div>
  );
}

export function LiveStep() {
  return (
    <div class="setup-step" id="live-step">
      <h3>{t('live.title')}</h3>
      <Switch id="live-on" on={liveOn.value} words="live.switch" onSwitch={(on) => { liveOn.value = on; }} />
      <Html tag="p" class="muted small" k="live.hint" />
      <GameButtons />
      <div id="game-msg" class="muted small">{gameWords()}</div>
      <div id="live-msg" class="muted small">{t(`live.status.${liveReason.value}`)}</div>
    </div>
  );
}

// the address and its QR code, as in the phone button's popup (ui/Share.tsx)
function LanAddress({ box, scan }: { box: string; scan: string }) {
  return (
    <div class={box}>
      <div class="lan-qr" dangerouslySetInnerHTML={{ __html: lan.value.qr ?? '' }} />
      <div><div class="muted small">{t(scan)}</div><code>{lan.value.url ?? ''}</code></div>
    </div>
  );
}

function LanSwitch() {
  return (
    <>
      <Switch id="lan-on" on={lan.value.enabled} words="lan.switch" onSwitch={setLan} />
      <Html tag="p" class="muted small" k="lan.note" />
    </>
  );
}

function MarkersSwitch() {
  return (
    <>
      <Switch id="lan-markers" on={!!lan.value.markers} words="lan.markers" onSwitch={setLanMarkers} />
      <Html tag="p" class="muted small" k="lan.markersHint" />
    </>
  );
}

export function LanStep() {
  const st = lan.value;
  return (
    <div class="setup-step" id="lan-step">
      <h3>{t('share.title')}</h3>
      <LanSwitch />
      {st.enabled && <LanAddress box="lan-box" scan="lan.scan" />}
      {st.error && <div id="lan-msg" class="err">{st.error}</div>}
      <MarkersSwitch />
    </div>
  );
}
