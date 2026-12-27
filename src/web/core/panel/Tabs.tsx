// Only the open tab is built: the other lists are thousands of elements nobody looks at while the page opens.
import { tab } from '../state.ts';
import { Legend } from './Legend.tsx';
import { OutfitSummary, Outfits } from './Outfits.tsx';
import { QuestSummary, Quests } from './Quests.tsx';
import { ArmorSpoilers, QuestSpoilers } from './Spoilers.tsx';
import { Summary } from './Summary.tsx';

function MapTab() {
  return (
    <>
      <section id="summary" class="summary view-map"><Summary /></section>
      <section id="legend" class="legend view-map"><Legend /></section>
    </>
  );
}

function QuestsTab() {
  return (
    <>
      <section id="qsummary" class="summary view-quests"><QuestSummary /></section>
      <section id="quests" class="quests view-quests"><QuestSpoilers /><Quests /></section>
    </>
  );
}

function OutfitsTab() {
  return (
    <>
      <section id="osummary" class="summary view-outfits"><OutfitSummary /></section>
      <section id="outfits" class="quests outfits view-outfits"><ArmorSpoilers /><Outfits /></section>
    </>
  );
}

const TABS = { map: MapTab, quests: QuestsTab, outfits: OutfitsTab };

export function TabSections() {
  const Shown = TABS[tab.value as keyof typeof TABS] ?? MapTab;
  return <Shown />;
}
