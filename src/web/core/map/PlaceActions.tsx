// The buttons under a place's details: Set as target, and with the game live on this PC, Teleport here (and to the
// start, for a Korok race or flower trail), which asks the app to send Savage Wind's `goto` (from ali-ee's fork). The
// Teleport buttons show only while the game answers live (body.game-live) and never on other devices.
import { post } from '../api.ts';
import { REMOTE } from '../env.ts';
import { t } from '../i18n.ts';
import { follow, live } from '../live.ts';
import { target } from '../state.ts';
import { toast } from '../toast.ts';
import type { Pos } from '../types.ts';
import type { Stackable } from './items.ts';
import { closePopup } from './popup.ts';

export function setTarget(tg: typeof target.value): void {
  target.value = tg;
  closePopup();
}

async function teleport(at: Pos): Promise<void> {
  if (!live.value) {
    toast(t('tp.notLive'));
    return;
  }
  try {
    const r = await post<{ ok?: boolean; error?: string }>('/api/teleport', { x: at.x, y: at.y, z: at.z });
    if (!r.ok) {
      toast(r.error === 'not_running' ? t('tp.notLive') : t('tp.failed', { error: r.error ?? '' }));
      return;
    }
    closePopup();
    toast(t('tp.going'));
    follow.value = true;
  } catch {
    toast(t('tp.notLive'));
  }
}

export function TargetIcon() {
  return (
    <svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true">
      <circle cx="8" cy="8" r="5" fill="none" stroke="currentColor" stroke-width="1.6" />
      <path d="M8 0v4M8 12v4M0 8h4M12 8h4" stroke="currentColor" stroke-width="1.6" />
    </svg>
  );
}

export function PlaceActions({ st }: { st: Stackable }) {
  const at = st.at;
  const tp = at.y != null && !REMOTE;
  const go = (to: Pos) => (e: Event) => {
    e.stopPropagation();
    void teleport(to);
  };
  return (
    <div class="acts">
      <button type="button" class="tgt-btn" onClick={() => setTarget({ ...at, name: st.name })}><TargetIcon />{t('target.set')}</button>
      {tp && <button type="button" class="tp" title={t('tp.warn')} onClick={go({ ...at, y: at.y ?? 0 })}>{t('tp.here')}</button>}
      {tp && st.start && <button type="button" class="tp" title={t('tp.warn')} onClick={go(st.start)}>{t('tp.start')}</button>}
    </div>
  );
}
