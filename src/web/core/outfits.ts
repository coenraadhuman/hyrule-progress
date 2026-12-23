// The outfit list (build_outfits.py): sets of pieces, each with its upgrade levels (one actor and IsGet flag per
// level, the materials and rupees each takes) and where to get it. The save gives, per piece, [best level ever had,
// level carried now] (-1: none) and the material counts in the inventory.
import { GAME } from './game.ts';
import { t } from './i18n.ts';
import { qStatus } from './quests.ts';
import { data, hideArmor, omode, outfits, progress, quests, search } from './state.ts';
import type { OutfitSet, Piece, Quest, Source } from './types.ts';

const NONE: [number, number] = [-1, -1];

const allPieces = (): Piece[] => (outfits.value ?? []).flatMap((s) => s.pieces);
export const pieceById = (id: string): Piece | undefined => allPieces().find((p) => p.id === id);
export const oState = (p: Piece): [number, number] => progress.value?.outfits?.[p.id] ?? NONE;
export const maxLevel = (p: Piece): number => p.levels.length - 1;
export const greatFairies = (): number => ((data.value?.great_fairies as unknown[] | undefined) ?? []).length;
export const fairiesRestored = (): number => (progress.value?.done.great_fairy ?? []).filter(Boolean).length;
const had = (p: Piece) => oState(p)[0] >= 0;

export function oStatus(p: Piece): 'missing' | 'have' | 'stored' | 'max' {
  const [ever, now] = oState(p);
  if (ever < 0) return 'missing';
  if (ever >= maxLevel(p) && maxLevel(p) > 0) return 'max';
  return now < 0 ? 'stored' : 'have';
}

// The Adventure Log quest named after the piece (the DLC's EX treasure quests), if there is one
export const outfitQuest = (p: Piece) =>
  GAME.outfitQuests ? (quests.value ?? []).find((q) => q.name.includes(p.name) && q.category === 'side_quest') : undefined;

export const questLine = (q: Quest) => t('outfit.quest', { quest: q.name, status: t(`qs.${qStatus(q)[0]}`) });
const rewardOf = (s: Source) => {
  const q = (quests.value ?? []).find((x) => x.id === s.quest);
  return q ? questLine(q) : (s.text ?? '');
};
const byWho = (s: Source, key: string) => (s.place ? t(`outfit.${key}`, { who: s.who ?? '', place: s.place }) : t(`outfit.${key}NoPlace`, { who: s.who ?? '' }));

// where a source is: a shop and its keeper, a quest, a gift, a chest, a shrine, an amiibo, or the game's own words
const WHERE = new Map<string, (s: Source) => string>([
  ['shop', (s) => byWho(s, 'shop')],
  ['gift', (s) => byWho(s, 'gift')],
  ['quest', rewardOf],
  ['chest', (s) => t('outfit.chest', { place: s.place ?? '' })],
  ['shrine', (s) => t('outfit.shrine', { place: s.place ?? '' })],
  ['amiibo', () => t('outfit.amiibo')],
]);
export const sourceWhere = (s: Source): string => WHERE.get(s.type)?.(s) ?? (s.place || s.text || '');

const fullSet = (s: OutfitSet) => s.pieces.every(had);
const atBest = (p: Piece) => oStatus(p) === 'max';
export function outfitCounts() {
  const all = allPieces();
  const upgradable = all.filter((p) => maxLevel(p) > 0);
  const sets = outfits.value ?? [];
  return {
    have: all.filter(had).length, all: all.length,
    sets: sets.filter(fullSet).length, setsAll: sets.length,
    max: upgradable.filter(atBest).length, upgradable: upgradable.length,
  };
}

const SHOWN: Record<string, (p: Piece) => boolean> = {
  missing: (p) => oStatus(p) === 'missing',
  have: (p) => oStatus(p) !== 'missing',
  upgrade: (p) => ['have', 'stored'].includes(oStatus(p)) && maxLevel(p) > 0,
  all: () => true,
};
const haystack = (set: OutfitSet, p: Piece) =>
  [p.name, set.name, p.effect, ...p.sources.map((s) => `${s.who || ''} ${s.place || ''} ${s.text || ''}`)].join(' ').toLowerCase();
// Hide Armor You Don't Have (spoiler-free): a piece not got yet is a ?, found by no search; a set with none got, unlisted
export const pieceHidden = (p: Piece): boolean => hideArmor.value && oStatus(p) === 'missing';
const matches = (set: OutfitSet, p: Piece, q: string) => !q || (!pieceHidden(p) && haystack(set, p).includes(q));
// a set's pieces in the filter chosen (Missing, Have, Upgrade, All) that match the search
export function piecesIn(set: OutfitSet): Piece[] {
  const q = search.value.trim().toLowerCase();
  const shown = SHOWN[omode.value] ?? SHOWN.all;
  if (set.pieces.every(pieceHidden)) return [];
  return set.pieces.filter((p) => shown(p) && matches(set, p, q));
}
