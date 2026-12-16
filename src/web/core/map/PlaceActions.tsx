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

interface TeleportReply {
  ok?: boolean;
  error?: string;
}
const refusal = (r: TeleportReply) => (r.error === 'not_running' ? t('tp.notLive') : t('tp.failed', { error: r.error ?? '' }));
function onTeleport(r: TeleportReply): void {
  if (!r.ok) {
    toast(refusal(r));
    return;
  }
  closePopup();
  toast(t('tp.going'));
  follow.value = true;
}
async function teleport(at: Pos): Promise<void> {
  if (!live.value) {
    toast(t('tp.notLive'));
    return;
  }
  try {
    onTeleport(await post<TeleportReply>('/api/teleport', { x: at.x, y: at.y, z: at.z }));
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

const goTo = (to: Pos) => (e: Event) => {
  e.stopPropagation();
  void teleport(to);
};
function TeleportButtons({ st }: { st: Stackable }) {
  const at = st.at;
  if (at.y === null || at.y === undefined || REMOTE) return null;
  return (
    <>
      <button type="button" class="tp" title={t('tp.warn')} onClick={goTo({ ...at, y: at.y })}>{t('tp.here')}</button>
      {st.start && <button type="button" class="tp" title={t('tp.warn')} onClick={goTo(st.start)}>{t('tp.start')}</button>}
    </>
  );
}
export function PlaceActions({ st }: { st: Stackable }) {
  return (
    <div class="acts">
      <button type="button" class="tgt-btn" onClick={() => setTarget({ ...st.at, name: st.name })}><TargetIcon />{t('target.set')}</button>
      <TeleportButtons st={st} />
    </div>
  );
}
