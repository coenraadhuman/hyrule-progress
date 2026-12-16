// An outfit piece's details: its picture, where to get it and what each upgrade takes.
import { ASSETS } from '../game.ts';
import { locale, t, tn } from '../i18n.ts';
import { commands } from '../commands.ts';
import { fairiesRestored, maxLevel, oState, sourceWhere } from '../outfits.ts';
import { outfitStamp, progress } from '../state.ts';
import type { Piece, Source } from '../types.ts';

// the piece's inventory picture from the game files (build_outfits.write_icons); ?v= changes after a rebuild
export function OutfitImg({ p, cls }: { p: Piece; cls: string }) {
  if (!p.icon) return <span class={`${cls} noimg`} />;
  return <img class={cls} src={`${ASSETS}/outfiticons/${encodeURIComponent(p.id)}.webp?v=${outfitStamp.value}`} alt="" loading="lazy" />;
}

export function Stars({ n, max }: { n: number; max: number }) {
  if (max <= 0) return null;
  const had = Math.max(n, 0);
  return <span class="stars">{'★'.repeat(had)}<i>{'★'.repeat(max - had)}</i></span>;
}

function shopNotes(s: Source): string[] {
  const sub: string[] = [];
  // the same goods in many places (TotK's Bargainer Statues): how many
  if ((s.points?.length ?? 0) > 1 && !s.place) sub.push(tn('outfit.spots', s.points?.length ?? 0));
  if (s.price) sub.push(t(s.currency === 'poe' ? 'outfit.poes' : 'outfit.price', { n: s.price.toLocaleString(locale()) }));
  if (s.rebuy) sub.push(t('outfit.rebuy'));
  if (s.later) sub.push(t('outfit.later'));
  return sub;
}

export function SourceRow({ p, s, i }: { p: Piece; s: Source; i: number }) {
  const sub = s.type === 'shop' ? shopNotes(s) : [];
  const show = (e: Event) => {
    e.stopPropagation();
    commands.showOutfitSource(p.id, i);
  };
  return (
    <div class="src">
      <span>{sourceWhere(s)}{sub.length > 0 && <><br /><span class="sub">{sub.join(' · ')}</span></>}</span>
      {(s.points?.length ?? 0) > 0 && <button type="button" class="goto" onClick={show}>{t('goto.outfit')}</button>}
    </div>
  );
}

function Mats({ p, level, done }: { p: Piece; level: number; done: boolean }) {
  const have = progress.value?.materials ?? {};
  const lv = p.levels[level];
  const mats = lv.mats.map(([id, name, n]) =>
    done ? <span>{name} ×{n}</span> : <span class={(have[id] ?? 0) >= n ? 'ok' : 'short'}>{name} {have[id] ?? 0}/{n}</span>);
  if (lv.rupees) mats.push(<span>{t('outfit.price', { n: lv.rupees.toLocaleString(locale()) })}</span>);
  return <>{mats.flatMap((m, i) => (i ? [', ', m] : [m]))}</>;
}

export function Upgrades({ p }: { p: Piece }) {
  if (maxLevel(p) < 1) return null;
  const [ever] = oState(p);
  return (
    <>
      <div class="sec">{t('outfit.upgrades')}</div>
      {p.levels.slice(1).map((_, k) => {
        const level = k + 1;
        const done = ever >= level;
        return (
          <div key={level} class={`lv${done ? ' done' : ''}`}>
            <b>{t('outfit.level', { n: level })}</b>
            {done && `${t('outfit.levelDone')} · `}
            <Mats p={p} level={level} done={done} />
            {!done && <span class="fairy">{tn('outfit.fairiesNeeded', level, { have: fairiesRestored() })}</span>}
          </div>
        );
      })}
    </>
  );
}
