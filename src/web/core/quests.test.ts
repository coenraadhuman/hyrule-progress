import { beforeEach, describe, expect, test } from 'bun:test';
import { questCounts, questSeen, questsIn, questText, qStatus, secretPoints, startPoints, targetPoints } from './quests.ts';
import { hideQuests, progress, qmode, qsecrets, quests, search } from './state.ts';
import type { Progress, Quest, QuestState } from './types.ts';

const P1: [number, number, number] = [1, 2, 3];
const P2: [number, number, number] = [4, 5, 6];
const QUESTS: Quest[] = [
  { id: 'first', name: 'First Steps', category: 'main', giver: 'Elder', region: 'Hills', steps: [{ name: 's1', text: 'Climb', points: [P1], goal: [P2] }, { name: 's2', text: 'Rest', points: [P2] }] },
  { id: 'second', name: 'Second Wind', category: 'side', giver: 'Elder', after: 'first', start: { points: [P1, P2], exact: true }, steps: [] },
  { id: 'third', name: 'Third Eye', category: 'side', region: 'Lake', start: { points: [P2] }, requires: { quests: ['first', 'third'] }, steps: [] },
  { id: 'fourth', name: 'Fourth Wall', category: 'side', steps: [{ name: 'end', text: 'All done' }] },
];
const saved = (states: Record<string, QuestState>): Progress => ({ slot: 1, mtime: 1, playtime: 0, done: {}, quests: states });

beforeEach(() => {
  quests.value = QUESTS;
  qsecrets.value = false;
  hideQuests.value = false;
  search.value = '';
  qmode.value = 'all';
  progress.value = saved({ first: ['active', 's1', null, 's2'], second: ['available', 'NotReady'], fourth: ['done', 'end'] });
});
const quest = (id: string) => QUESTS.find((q) => q.id === id) as Quest;

describe('qStatus', () => {
  test("is the save's, locked when it says nothing, and queued behind the previous quest of a series", () => {
    expect(qStatus(quest('first'))[0]).toBe('active');
    expect(qStatus(quest('third'))[0]).toBe('locked');
    expect(qStatus(quest('second'))[0]).toBe('queued');
    progress.value = saved({ first: ['done', 's2'], second: ['available', 'x'] });
    expect(qStatus(quest('second'))[0]).toBe('available');
  });
});

test("points go to the next step's places, and the hidden goal only with spoilers on", () => {
  expect(targetPoints(quest('first'))).toEqual([P2]);
  expect(secretPoints(quest('first'))).toEqual([]);
  qsecrets.value = true;
  progress.value = saved({ first: ['active', 's2', null, 's1'] });
  expect(secretPoints(quest('first'))).toEqual([P2]);
  expect(secretPoints(quest('second'))).toEqual([]);
});

test("points of where to start are the giver's, none when unknown", () => {
  expect(startPoints(quest('second'))).toEqual([P1, P2]);
  expect(startPoints(quest('first'))).toEqual([]);
});

test('questText says what a locked quest waits for and where to go', () => {
  const text = questText(quest('third'));

  expect([text.label, text.need, text.goto, text.kind]).toEqual(['qs.locked', 'quest.needs', 'goto.area', 'start']);
});

test('questText says who hands out a queued quest, and how to start an available one', () => {
  expect(questText(quest('second')).need).toBe('quest.queuedBy');
  progress.value = saved({ first: ['done', 's2'], second: ['available', 'x'] });
  expect(questText(quest('second'))).toMatchObject({ label: 'qs.available', need: 'quest.startWho', goto: 'goto.giver' });
  progress.value = saved({ first: ['available', 'x'] });
  expect(questText(quest('first'))).toMatchObject({ label: 'quest.mainNotStarted', hint: '', goto: '' });
});

test("questText gives an active quest's step, its places and its hidden goal", () => {
  qsecrets.value = true;
  progress.value = saved({ first: ['active', 's1', null, 's1'], fourth: ['done', 'end'] });

  expect(questText(quest('first'))).toMatchObject({ label: 'quest.inProgress', text: 'Climb', points: [P1], goal: [P2], gotoGoal: 'goto.goal' });
  expect(questText(quest('fourth'))).toEqual({ label: 'quest.completed', text: 'All done' });
});

test('questText says when nothing is known about what a locked quest needs', () => {
  progress.value = saved({ first: ['done', 's2'] });

  expect(questText(quest('third')).need).toBe('quest.later');
});

test('the list counts the quests by status', () => {
  expect(questCounts()).toEqual({ active: 1, available: 0, queued: 1, done: 1, locked: 1 });
});

test("the list shows a category's quests in the chosen status that match the search", () => {
  expect(questsIn('side').map((q) => q.id)).toEqual(['second', 'third', 'fourth']);
  qmode.value = 'available';
  expect(questsIn('side').map((q) => q.id)).toEqual(['second', 'third']);
  qmode.value = 'done';
  expect(questsIn('side').map((q) => q.id)).toEqual(['fourth']);
  qmode.value = 'active';
  expect(questsIn('main').map((q) => q.id)).toEqual(['first']);
  qmode.value = 'all';
  search.value = 'lake';
  expect(questsIn('side').map((q) => q.id)).toEqual(['third']);
});

test('with quests not started hidden, only the ones the save has started or done are listed or can be found', () => {
  hideQuests.value = true;

  expect([questsIn('main'), questsIn('side')].flat().map((q) => q.id)).toEqual(['first', 'fourth']);
  expect(['active', 'done', 'available', 'queued', 'locked'].map(questSeen)).toEqual([true, true, false, false, false]);
});

test('while they show, every quest is seen', () => {
  expect(['available', 'locked'].map(questSeen)).toEqual([true, true]);
});
