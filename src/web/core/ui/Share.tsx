// The phone button at the bottom right of the map, and its popup: Open on your phone (the same as in Settings).
import { useEffect } from 'preact/hooks';
import { REMOTE } from '../env.ts';
import { t } from '../i18n.ts';
import { lan, lanBusy, loadLan, setLan, sharePop } from '../lan.ts';
import { Html } from './Html.tsx';

function PhoneIcon() {
  return (
    <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">
      <rect x="6" y="2.5" width="12" height="19" rx="2.5" fill="none" stroke="currentColor" stroke-width="2" />
      <path d="M10 18.5h4" stroke="currentColor" stroke-width="2" stroke-linecap="round" />
    </svg>
  );
}

function ShareHead() {
  return (
    <div class="share-head"><b id="share-title">{t('share.title')}</b>
      <button type="button" id="share-close" class="icon-btn" aria-label={t('close')} onClick={() => { sharePop.value = false; }}>×</button></div>
  );
}

function ShareOff() {
  const busy = lanBusy.value;
  return (
    <div id="share-off">
      <p class="muted small">{t('share.what')}</p>
      <button type="button" id="share-on" class="btn primary" disabled={busy} onClick={() => setLan(true)}>{t(busy ? 'share.turningOn' : 'share.on')}</button>
    </div>
  );
}

function ShareFoot() {
  const busy = lanBusy.value;
  return (
    <div class="share-foot"><span class="muted small">{t('share.firewall')}</span>
      <button type="button" id="share-stop" class="btn quiet" disabled={busy} onClick={() => setLan(false)}>{t(busy ? 'share.turningOff' : 'share.stop')}</button></div>
  );
}

function ShareBox() {
  const st = lan.value;
  return (
    <div id="share-box">
      <div class="lan-qr" dangerouslySetInnerHTML={{ __html: st.qr ?? '' }} />
      <div class="muted small">{t('share.scan')}</div>
      <code id="share-url">{st.url ?? ''}</code>
      <ShareFoot />
    </div>
  );
}

function SharePop() {
  const st = lan.value;
  return (
    <div id="share-pop" class="share-pop" role="dialog" aria-labelledby="share-title">
      <ShareHead />
      <Html tag="p" class="share-note" k="share.note" />
      {st.enabled ? <ShareBox /> : <ShareOff />}
      {st.error && <div id="share-msg" class="err">{st.error}</div>}
    </div>
  );
}

function useEscapeClosesSharePop(): void {
  useEffect(() => {
    const esc = (e: KeyboardEvent) => { if (e.key === 'Escape') sharePop.value = false; };
    addEventListener('keydown', esc);
    return () => removeEventListener('keydown', esc);
  }, []);
}

function toggleSharePop(): void {
  const open = sharePop.value;
  sharePop.value = !open;
  if (!open) void loadLan();
}

export function Share() {
  useEffect(() => { if (!REMOTE) void loadLan(); }, []);
  useEscapeClosesSharePop();
  if (REMOTE) return null; // the phone itself doesn't need it
  const open = sharePop.value;
  return (
    <>
      <button type="button" id="share-btn" class={`share-btn${lan.value.enabled ? ' on' : ''}`} title={t('share.title')} aria-label={t('share.title')} aria-expanded={open} onClick={toggleSharePop}><PhoneIcon /></button>
      {open && <SharePop />}
    </>
  );
}
