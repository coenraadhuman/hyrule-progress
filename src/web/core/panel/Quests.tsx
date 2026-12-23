// The Quests tab: its summary, and the quests in the chosen status by category, each group opened or closed as the
// player left it.
import { GAME } from '../game.ts';
import { t } from '../i18n.ts';
import { questCounts, questsIn, qStatus } from '../quests.ts';
import { hideQuests, qopen, quests, search } from '../state.ts';
import { Big } from '../ui/Big.tsx';
import { Html } from '../ui/Html.tsx';
import { keepOpen } from './keepOpen.ts';
import { QuestCard } from './QuestCard.tsx';

export function QuestSummary() {
  const c = questCounts();
  return (
    <>
      <Big label={t('qs.active')} n={c.active} />
      <Big label={t('qs.done')} n={c.done} of={quests.value?.length ?? 0} />
      <Big label={t('qsum.ready')} n={c.available} />
      <Big label={t('qsum.waiting')} n={c.queued + c.locked} />
    </>
  );
}

function GroupDone({ cat }: { cat: string }) {
  const all = (quests.value ?? []).filter((x) => x.category === cat);
  const done = all.filter((x) => qStatus(x)[0] === 'done').length;
  return <span class="n">{t('quests.groupDone', { done, all: all.length })}</span>;
}

function Group({ cat }: { cat: string }) {
  const list = questsIn(cat);
  if (!list.length) return null;
  return (
    <details class="qgroup" data-cat={cat} open={qopen.value[cat] !== false} onToggle={keepOpen(qopen, cat)}>
      <summary>{t(`qcat.${cat}`)}<GroupDone cat={cat} /></summary>
      {list.map((q) => <QuestCard key={q.id} q={q} />)}
    </details>
  );
}

const noneWord = () => (search.value.trim() ? 'quests.noneSearch' : hideQuests.value ? 'quests.noneHidden' : 'quests.none');

export function Quests() {
  if (!quests.value) return <Html tag="div" class="empty" k="quests.noData" />;
  const shown = GAME.qcats.some((cat) => questsIn(cat).length);
  if (!shown) return <div class="empty">{t(noneWord())}</div>;
  return <>{GAME.qcats.map((cat) => <Group key={cat} cat={cat} />)}</>;
}
