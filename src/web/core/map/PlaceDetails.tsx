// A collectible's details in its popup or stacked-list row: what it is, where, whether it's done, and what the game
// files say about it (a chest's contents and how to reach it, a memory's photo, a dragon's drops).
import { ASSETS, type Cat, GAME } from '../game.ts';
import { doneWords, label, layerOfPlace } from '../cats.ts';
import { coords } from '../format.ts';
import { layerName, t } from '../i18n.ts';
import { lootShown } from '../loot.ts';
import { data, hideHints } from '../state.ts';
import type { Place, Spot } from '../types.ts';
import { DlcBadge } from '../ui/DlcBadge.tsx';

// " · Sky": which layer, for a game with more than one
export const layerNote = (y: number): string => onLayer(GAME.layerOf(y));
const onLayer = (l: string): string => (GAME.layers.length > 1 ? ` · ${layerName(l)}` : '');
const placeLayerNote = (o: Place): string => onLayer(layerOfPlace(o));
const Row = ({ children, cls }: { children: preact.ComponentChildren; cls?: string }) => <div class={cls ? `row ${cls}` : 'row'}>{children}</div>;
export const Where = ({ at }: { at: Spot }) => <Row>{coords(at)}</Row>;

export function Unknown({ o }: { o: Place }) {
  return <><Row>{t('mystery.pop')}{placeLayerNote(o)}</Row><Where at={o.position} /></>;
}

function Status({ cat, done, found }: { cat: Cat; done: boolean; found: boolean }) {
  if (cat.service) return null;
  if (cat.track === false) return <Row>{t(cat.note || 'pop.lynel')}</Row>;
  const [yes, no] = doneWords(cat);
  return <Row>{t('pop.status')} <span class={`st ${done ? 'yes' : found ? 'found' : 'no'}`}>{done ? yes : found ? t('pop.found') : no}</span></Row>;
}

// a Captured Memory: its photo from the Sheikah Slate album (copied from the game files at setup)
function Photo({ o }: { o: Place }) {
  if (!o.photo) return null;
  const built = data.value?.meta?.built ?? 0;
  return (
    <>
      <img class="pop-photo" src={`${ASSETS}/memories/${encodeURIComponent(o.photo)}?v=${built}`} alt="" loading="lazy" />
      {o.place && <Row>{t('pop.photo', { place: o.place })}</Row>}
    </>
  );
}

// a dragon: the spring or lake it rises from, the parts it drops, and a tip
function Dragon({ o, done }: { o: Place; done: boolean }) {
  if (!o.drops) return null;
  return (
    <>
      {o.place && <Row>{t('pop.dragonRises', { place: o.place })}</Row>}
      {o.drops.length > 0 && lootShown(done) && <Row>{t('pop.dragonDrops', { items: o.drops.join(', ') })}</Row>}
      {!hideHints.value && <Row cls="hint">{t('hint.dragon')}</Row>}
    </>
  );
}

// how to get at it, from the game files (chesthints.py, shrineseals.py): only while it's still to do
function Hints({ o, done }: { o: Place; done: boolean }) {
  if (done || hideHints.value) return null;
  return (
    <>
      {o.hint && <Row cls="hint">{t(`hint.chest.${o.hint}`)}</Row>}
      {o.seal && <Row cls="hint">{t(`hint.shrine.${o.seal}`, { quest: o.seal_quest ?? '' })}</Row>}
    </>
  );
}

function Extra({ o, done }: { o: Place; done: boolean }) {
  return (
    <>
      {o.drop ? lootShown(done) && <Row>{t('pop.contains', { item: o.display_name || o.drop })}</Row> : o.subtitle && <Row><i>{o.subtitle}</i></Row>}
      <Photo o={o} />
      <Hints o={o} done={done} />
      {o.necklace && lootShown(done) && <Row>{t('pop.necklace', { items: o.necklace.join(', ') })}</Row>}
      <Dragon o={o} done={done} />
    </>
  );
}

export function PlaceDetails({ cat, o, done, found }: { cat: Cat; o: Place; done: boolean; found: boolean }) {
  return (
    <>
      <Row>{label(cat)}{placeLayerNote(o)}<DlcBadge dlc={o.dlc} /></Row>
      <Extra o={o} done={done} />
      <Status cat={cat} done={done} found={found} />
      <Where at={o.position} />
    </>
  );
}
