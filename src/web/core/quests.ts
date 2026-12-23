// The quest list (build_quests.py) against the save: each quest's status, what its card says and where on the map it
// leads.
import { t } from './i18n.ts';
import { hideQuests, progress, qmode, qsecrets, quests, search } from './state.ts';
import type { Pt, Quest, QuestState } from './types.ts';

const STATUSES = ['active', 'available', 'queued', 'locked', 'done'] as const;
const WAITING = ['available', 'queued', 'locked'];
const LOCKED: QuestState = ['locked', 'NotReady'];

const rawStatus = (q: Quest): QuestState => progress.value?.quests?.[q.id] ?? LOCKED;
const byId = (id: string) => (quests.value ?? []).find((q) => q.id === id);
// "queued": unlocked, but its giver hands out the previous quest of the series first
export function qStatus(q: Quest): QuestState {
  const s = rawStatus(q);
  const prev = s[0] === 'available' && q.after ? byId(q.after) : undefined;
  return prev && rawStatus(prev)[0] !== 'done' ? ['queued', s[1]] : s;
}
const qStep = (q: Quest, name?: string) => q.steps.find((s) => s.name === name);
// where to go for an active quest: the places of the step after the one reached (BotW's save says which), else of
// the step it is at (TotK's)
export function targetPoints(q: Quest): Pt[] {
  const r = rawStatus(q);
  return qStep(q, r[3] ?? r[1])?.points ?? [];
}
// Hidden goal of the step to do (build_quests.goal_finder): where the game sets what the step waits for but doesn't
// pin it (a riddle's treasure, a shrine that appears). Spoilers: only with the toggle on.
export function secretPoints(q: Quest): Pt[] {
  if (!qsecrets.value || qStatus(q)[0] !== 'active') return [];
  return qStep(q, rawStatus(q)[3])?.goal ?? [];
}
export const startPoints = (q: Quest): Pt[] => q.start?.points ?? [];

const humanize = (s: string) => s.replace(/_/g, ' ').replace(/([a-z])([A-Z0-9])/g, '$1 $2');
const questName = (id: string) => byId(id)?.name || humanize(id);
// "To start: talk to <giver> in <region>." (either part may be missing)
function startText(q: Quest): string {
  if (q.giver && q.region) return t('quest.startBoth', { who: q.giver, region: q.region });
  if (q.giver) return t('quest.startWho', { who: q.giver });
  return q.region ? t('quest.startWhere', { region: q.region }) : '';
}

export interface QuestText {
  label: string;
  need?: string;
  text?: string;
  hint?: string;
  points?: Pt[];
  goto?: string; // the Show on map button's words
  kind?: 'start' | 'target';
  goal?: Pt[];
  gotoGoal?: string;
}

// the Show on map button of a quest not started yet: to its giver, or only to the area when the start isn't exact
function startGoto(q: Quest, st: string): Pick<QuestText, 'points' | 'goto' | 'kind'> {
  const points = startPoints(q);
  if (!points.length) return { points, goto: '', kind: 'start' };
  const area = st === 'available' ? 'goto.startArea' : 'goto.area';
  return { points, goto: t(q.start && !q.start.exact ? area : 'goto.giver'), kind: 'start' };
}
const queuedText = (q: Quest): QuestText => ({
  label: t('qs.queued'),
  need: t('quest.queuedBy', { who: q.giver || t('quest.theGiver'), quest: questName(q.after ?? '') }),
});
function availableText(q: Quest): QuestText {
  const main = q.category === 'main';
  return { label: main ? t('quest.mainNotStarted') : t('qs.available'), need: startText(q), hint: main ? '' : t('quest.appearHint') };
}
function notDone(id: string): boolean {
  const s = byId(id);
  return !s || qStatus(s)[0] !== 'done';
}
function lockedText(q: Quest): QuestText {
  const needs = (q.requires?.quests ?? []).filter((id) => id !== q.id && notDone(id));
  return { label: t('qs.locked'), need: needs.length ? t('quest.needs', { list: needs.map(questName).join(t('list.sep')) }) : t('quest.later') };
}
const WAITING_TEXT: Record<string, (q: Quest) => QuestText> = { queued: queuedText, available: availableText, locked: lockedText };
const waitingText = (q: Quest, st: string): QuestText => ({ ...startGoto(q, st), ...WAITING_TEXT[st](q) });

export function questText(q: Quest): QuestText {
  const [st, step] = qStatus(q);
  if (WAITING.includes(st)) return waitingText(q, st);
  const text = qStep(q, step)?.text ?? '';
  if (st === 'done') return { label: t('quest.completed'), text };
  const points = targetPoints(q);
  const goal = secretPoints(q);
  return { label: t('quest.inProgress'), text, points, goto: points.length ? t('goto.step') : '', kind: 'target', goal, gotoGoal: goal.length ? t('goto.goal') : '' };
}

export function questCounts(): Record<string, number> {
  const counts: Record<string, number> = Object.fromEntries(STATUSES.map((st) => [st, 0]));
  for (const q of quests.value ?? []) counts[qStatus(q)[0]]++;
  return counts;
}

// Hide Quests Not Started (spoiler-free): a quest shows, in the list and by its start on the map, once the save has it
export const questSeen = (st: string): boolean => !hideQuests.value || st === 'active' || st === 'done';
const SHOWN: Record<string, (st: string) => boolean> = {
  active: (st) => st === 'active',
  available: (st) => WAITING.includes(st),
  done: (st) => st === 'done',
  all: () => true,
};
const found = (x: Quest, q: string) => !q || `${x.name} ${x.giver} ${x.region}`.toLowerCase().includes(q);
// a category's quests in the status chosen (Active, To do, Done, All) that match the search
export function questsIn(cat: string): Quest[] {
  const q = search.value.trim().toLowerCase();
  const shown = SHOWN[qmode.value] ?? SHOWN.all;
  const listed = (st: string) => shown(st) && questSeen(st);
  return (quests.value ?? []).filter((x) => x.category === cat && listed(qStatus(x)[0]) && found(x, q));
}
