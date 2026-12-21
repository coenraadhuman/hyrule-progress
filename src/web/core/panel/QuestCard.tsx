// One quest in the Quests tab: its name, status, giver and region; open, what to do next and Show on map.
import { commands } from '../commands.ts';
import { t } from '../i18n.ts';
import { type QuestText, questText, qStatus } from '../quests.ts';
import { openQuest } from '../state.ts';
import type { Quest } from '../types.ts';
import { DlcBadge } from '../ui/DlcBadge.tsx';

function Goto({ q, words, goal }: { q: Quest; words?: string; goal: boolean }) {
  if (!words) return null;
  const show = (e: Event) => {
    e.stopPropagation();
    commands.showQuest(q.id, goal);
  };
  return <button type="button" class={goal ? 'goto goal' : 'goto'} onClick={show}>{words}</button>;
}

function StepNotes({ x }: { x: QuestText }) {
  return (
    <>
      {x.need && <div class="need">{x.need}</div>}
      {x.text && <div class="txt">{x.text}</div>}
      {x.hint && <div class="hint">{x.hint}</div>}
    </>
  );
}

function QuestBody({ q }: { q: Quest }) {
  const x = questText(q);
  return (
    <div class="body">
      <div class="step">{x.label}</div>
      <StepNotes x={x} />
      <Goto q={q} words={x.goto} goal={false} />
      <Goto q={q} words={x.gotoGoal} goal />
    </div>
  );
}

export function QuestCard({ q }: { q: Quest }) {
  const [st] = qStatus(q);
  const open = openQuest.value === q.id;
  return (
    <div class={`quest${open ? ' open' : ''}`} data-id={q.id} onClick={() => { openQuest.value = open ? null : q.id; }}>
      <div class="t"><b>{q.name}</b><DlcBadge dlc={q.dlc} /><span class={`chip ${st}`}>{t(`qs.${st}`)}</span></div>
      <div class="meta">{[q.giver, q.region].filter(Boolean).join(' · ')}</div>
      <QuestBody q={q} />
    </div>
  );
}
