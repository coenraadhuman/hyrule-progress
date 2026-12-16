// The map tab's summary: the game's own totals (game.ts summary) and the play time.
import { fmtTime } from '../format.ts';
import { GAME } from '../game.ts';
import { t } from '../i18n.ts';
import { data, progress } from '../state.ts';
import { Big } from '../ui/Big.tsx';

export function Summary() {
  const p = progress.value;
  const done = (key: string) => (p?.done[key] ?? []).filter(Boolean).length;
  const all = (list: string) => ((data.value?.[list] as unknown[] | undefined) ?? []).length;
  return (
    <>
      {GAME.summary(done, all).map(([key, n, of]) => <Big key={key} label={t(key)} n={n} of={of} />)}
      <Big label={t('sum.playtime')} n={p ? fmtTime(p.playtime) : '–'} />
    </>
  );
}
