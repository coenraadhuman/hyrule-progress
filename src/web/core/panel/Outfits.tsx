// The Outfits tab: its summary, and the pieces in the chosen filter by set, each set opened or closed as the player
// left it.
import { t } from '../i18n.ts';
import { fairiesRestored, greatFairies, maxLevel, oState, oStatus, outfitCounts, outfitQuest, pieceHidden, piecesIn, questLine } from '../outfits.ts';
import { hideArmor, oopen, openOutfit, outfits, search } from '../state.ts';
import type { OutfitSet, Piece } from '../types.ts';
import { Big } from '../ui/Big.tsx';
import { DlcBadge } from '../ui/DlcBadge.tsx';
import { Html } from '../ui/Html.tsx';
import { keepOpen } from './keepOpen.ts';
import { OutfitImg, SourceRow, Stars, Upgrades } from './OutfitParts.tsx';

export function OutfitSummary() {
  if (!outfits.value) return null;
  const c = outfitCounts();
  return (
    <>
      <Big label={t('osum.have')} n={c.have} of={c.all} />
      <Big label={t('osum.sets')} n={c.sets} of={c.setsAll} />
      <Big label={t('osum.max')} n={c.max} of={c.upgradable} />
      <Big label={t('osum.fairies')} n={fairiesRestored()} of={greatFairies()} />
    </>
  );
}

function carriedNote(p: Piece): string {
  const [ever, now] = oState(p);
  if (now > 0) return t('outfit.carried', { n: now });
  return oStatus(p) === 'stored' && maxLevel(p) > 0 ? t('outfit.everHad', { n: ever }) : '';
}

function OutfitTitle({ p }: { p: Piece }) {
  const st = oStatus(p);
  return <div class="t"><b>{p.name}</b><DlcBadge dlc={p.dlc} /><Stars n={oState(p)[0]} max={maxLevel(p)} /><span class={`chip ${st}`}>{t(`ost.${st}`)}</span></div>;
}

function OutfitRow({ p }: { p: Piece }) {
  const meta = [t(`oslot.${p.slot}`), p.effect, p.bonus ? t('outfit.bonus') : ''].filter(Boolean).join(' · ');
  return (
    <div class="orow">
      <OutfitImg p={p} cls="oimg" />
      <div class="ocol">
        <OutfitTitle p={p} />
        <div class="meta">{meta}</div>
      </div>
    </div>
  );
}

function HowToGet({ p }: { p: Piece }) {
  const quest = outfitQuest(p);
  return (
    <>
      <div class="sec">{t('outfit.howTo')}</div>
      {p.sources.length ? p.sources.map((s, i) => <SourceRow key={i} p={p} s={s} i={i} />) : <div class="src">{t('outfit.unknown')}</div>}
      {quest && <div class="src">{questLine(quest)}</div>}
    </>
  );
}

function OutfitBody({ p }: { p: Piece }) {
  const carried = carriedNote(p);
  return (
    <div class="body">
      {p.icon && <OutfitImg p={p} cls="obig" />}
      {carried && <div class="need">{carried}</div>}
      <HowToGet p={p} />
      <Upgrades p={p} />
    </div>
  );
}

// spoiler-free: a piece not got yet, as a ? that only says where it is worn
function SecretCard({ p }: { p: Piece }) {
  return (
    <div class="quest outfit missing" data-id={p.id}>
      <div class="orow"><span class="oimg noimg" /><div class="ocol"><div class="t"><b>?</b></div><div class="meta">{t(`oslot.${p.slot}`)}</div></div></div>
    </div>
  );
}

function OutfitCard({ p }: { p: Piece }) {
  if (pieceHidden(p)) return <SecretCard p={p} />;
  const open = openOutfit.value === p.id;
  return (
    <div class={`quest outfit ${oStatus(p)}${open ? ' open' : ''}`} data-id={p.id} onClick={() => { openOutfit.value = open ? null : p.id; }}>
      <OutfitRow p={p} />
      <OutfitBody p={p} />
    </div>
  );
}

function SetHave({ set }: { set: OutfitSet }) {
  const got = set.pieces.filter((p) => oState(p)[0] >= 0).length;
  return <span class="n">{t('outfits.groupHave', { have: got, all: set.pieces.length })}</span>;
}

function Set({ set }: { set: OutfitSet }) {
  const list = piecesIn(set);
  if (!list.length) return null;
  return (
    <details class="qgroup" data-set={set.name} open={oopen.value[set.name] !== false} onToggle={keepOpen(oopen, set.name)}>
      <summary>{set.name}<SetHave set={set} /></summary>
      {list.map((p) => <OutfitCard key={p.id} p={p} />)}
    </details>
  );
}

const noneWord = () => (search.value.trim() ? 'outfits.noneSearch' : hideArmor.value ? 'outfits.noneHidden' : 'outfits.none');
export function Outfits() {
  const sets = outfits.value;
  if (!sets) return <Html tag="div" class="empty" k="outfits.noData" />;
  if (!sets.some((s) => piecesIn(s).length)) return <div class="empty">{t(noneWord())}</div>;
  return <>{sets.map((s) => <Set key={s.name} set={s} />)}</>;
}
